#!/usr/bin/env python3
"""
Collecte automatique des racines TSA dans test/certs/.

Usage (depuis src/) :
    python -m test.tsa.fetch_tsa_roots

Pour chaque TSA de l'annuaire tsa_utils.TSAS :
    1. Envoie une requête TSR bidon (hash fictif) pour récupérer la chaîne
       de certificats embarquée dans la réponse CMS SignedData.
    2. Part du cert signataire, suit l'AIA `caIssuers` de chaque cert pour
       fetcher les intermédiaires, jusqu'à tomber sur un cert auto-signé
       (le root) ou une impasse.
    3. Sauvegarde le root trouvé dans certs/<alias>_root.pem.

Les TSA qui ne publient pas leur root via AIA (cas fréquent — les roots sont
des trust anchors distribués hors-bande) ne seront pas téléchargeables ici.
Pour celles-là, télécharger manuellement depuis le site du TSP et déposer
le fichier dans certs/ (nom libre, extension .pem/.crt/.cer).
"""
import asyncio
import hashlib
import sys
from pathlib import Path

import requests
from asn1crypto import cms, pem, x509
from pyhanko.sign.timestamps import HTTPTimeStamper

from .tsa_utils import TSAS, TRUST_ROOTS_DIR, make_http_timestamper


def extract_certs(cms_response) -> list:
    """Extrait tous les certificats embarqués dans la réponse TSA (CMS)."""
    signed_data = cms_response["content"]
    certs = []
    for choice in signed_data["certificates"]:
        if choice.name == "certificate":
            certs.append(choice.chosen)
    return certs


def _iter_aia_ca_issuer_urls(cert: x509.Certificate):
    """Yield les URLs http(s) des access descriptions AIA caIssuers du cert."""
    for ext in cert["tbs_certificate"]["extensions"]:
        if ext["extn_id"].native != "authority_information_access":
            continue
        for entry in ext["extn_value"].parsed:
            if entry["access_method"].native != "ca_issuers":
                continue
            url = entry["access_location"].native
            if isinstance(url, str) and url.startswith("http"):
                yield url


def _parse_cert_candidates(data: bytes) -> list:
    """Parse un blob AIA (PEM, DER X.509 brut ou PKCS#7) → liste de certs candidats."""
    if pem.detect(data):
        _, _, data = pem.unarmor(data)
    candidates = []
    try:
        candidates.append(x509.Certificate.load(data))
    except Exception:
        pass
    try:
        ci = cms.ContentInfo.load(data)
        if ci["content_type"].native == "signed_data":
            for choice in ci["content"]["certificates"]:
                if choice.name == "certificate":
                    candidates.append(choice.chosen)
    except Exception:
        pass
    return candidates


def _pick_issuer(candidates: list, cert: x509.Certificate):
    """Renvoie le premier candidat parsable dont le subject == cert.issuer."""
    for cand in candidates:
        try:
            _ = cand["tbs_certificate"]["signature"]  # force lazy parse
            if cand.subject == cert.issuer:
                return cand
        except Exception:
            continue
    return None


def fetch_issuer_via_aia(cert: x509.Certificate, timeout: int = 15):
    """Si le cert expose une URL AIA caIssuers, fetch et parse le cert émetteur."""
    for url in _iter_aia_ca_issuer_urls(cert):
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
        except Exception as e:
            print(f"      AIA fetch failed ({url}): {e}", file=sys.stderr)
            return None
        issuer = _pick_issuer(_parse_cert_candidates(resp.content), cert)
        if issuer is not None:
            return issuer
    return None


def walk_to_root(cert: x509.Certificate, max_hops: int = 8) -> list:
    """Suit la chaîne AIA jusqu'à un cert auto-signé ou une impasse."""
    chain = [cert]
    for _ in range(max_hops):
        current = chain[-1]
        if current.issuer == current.subject:
            return chain  # self-signed → root atteint
        parent = fetch_issuer_via_aia(current)
        if parent is None:
            return chain  # AIA indisponible ou cassé
        chain.append(parent)
    return chain


def save_root_pem(cert: x509.Certificate, alias: str) -> Path:
    """Écrit le cert racine au format PEM dans certs/<alias>_root.pem et retourne le chemin."""
    path = TRUST_ROOTS_DIR / f"{alias}_root.pem"
    path.write_bytes(pem.armor("CERTIFICATE", cert.dump()))
    return path


async def fetch_tsa_chain(url: str):
    """Envoie une requête TSR dummy et retourne la liste des certs embarqués."""
    ts: HTTPTimeStamper = make_http_timestamper(url, timeout=20)
    # Message digest bidon : SHA-256 de 32 zéros suffit pour que la TSA réponde.
    digest = hashlib.sha256(b"\x00" * 32).digest()
    resp = await ts.async_timestamp(digest, "sha256")
    return extract_certs(resp)


async def main() -> int:
    """Itère sur TSAS : récupère la chaîne, remonte l'AIA et sauvegarde le root trouvé."""
    TRUST_ROOTS_DIR.mkdir(exist_ok=True)
    ok, partial, fail = [], [], []

    for alias, url in TSAS.items():
        print(f"=== {alias:10s} {url}")
        # Skip Apple — TSA propriétaire qui rejette les requêtes anonymes
        if alias == "apple":
            print("    → skip (requiert authentification)")
            fail.append(alias)
            continue
        try:
            certs = await fetch_tsa_chain(url)
        except Exception as e:
            print(f"    ✗ requête TSA échouée : {type(e).__name__}: {e}")
            fail.append(alias)
            continue
        if not certs:
            print("    ✗ aucun cert dans la réponse")
            fail.append(alias)
            continue
        signer = certs[0]
        print(f"    signataire : {signer.subject.human_friendly[:80]}")
        try:
            chain = walk_to_root(signer)
        except Exception as e:
            print(f"    ✗ chaîne AIA cassée : {type(e).__name__}: {e}")
            partial.append(alias)
            continue
        leaf = chain[-1]
        if leaf.issuer == leaf.subject:
            path = save_root_pem(leaf, alias)
            print(f"    ✓ root sauvegardé → {path.name}")
            ok.append(alias)
        else:
            print(
                f"    ⚠ chaîne s'arrête avant le root ({len(chain)} cert(s)) — "
                "root non publié via AIA, à récupérer manuellement"
            )
            partial.append(alias)

    print()
    print(f"Récap : {len(ok)} ok · {len(partial)} partiel · {len(fail)} échec")
    if ok:
        print(f"  ok      : {', '.join(ok)}")
    if partial:
        print(f"  partiel : {', '.join(partial)}")
    if fail:
        print(f"  échec   : {', '.join(fail)}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
