"""
Lookup d'un certificat TSU dans l'EUTL — répond à "est-ce que ce TSU est listé
comme QTSA qualifié actif dans une Trusted List eIDAS ?".

Use case VATSeal :
    Après avoir horodaté un PDF via `test/tsa/` avec un TSU Sectigo (ou autre),
    on veut **prouver programmatiquement** (sans Adobe Reader) que ce TSU
    est effectivement qualifié au sens de Regulation (EU) 910/2014 article 42.

    Aujourd'hui le `check` de tsa_prototype affiche juste "cert TSU
    (qualification à vérifier via EUTL)" parce qu'il n'a pas l'info. Avec
    ce module, il peut dire "✓ qualifié EUTL — Sectigo Europe SL (ES),
    granted since 2023-11-21".

Algorithme V0 :
    1. Download + parse LOTL → liste des 27 pointeurs MS TL.
    2. Pour chaque MS (optionnellement filtré sur un territoire connu) :
       - Download + parse sa TL.
       - Pour chaque QTSAService, compare les TSU certs listés au cert cible
         (bytes DER identiques, match exact).
    3. Retourner la première verification trouvée, ou None.

Match par bytes DER : c'est le critère strict exigé par la clause 5.5.3 —
le service digital identity est **le** cert exact listé, pas "un cert
équivalent". Pas de fuzzy matching par subject+serial (le subject peut
différer en encoding), le DER est la vérité.

Perf : le LOTL fait ~1 MB, chaque MS TL ~500 KB-3 MB. Cache .sha2 évite
les retélchargements. En cas de cold run (cache vide), comptez ~30-60 s.
En hot run (cache à jour), < 2 s.
"""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from pathlib import Path

from .fetch import LOTL_URL, fetch_tl, load_cached
from .parse import (
    GRANTED_STATUS,
    MSTLPointer,
    iter_qtsa_services,
    parse_lotl,
)
from .verify import TLSignatureError, verify_lotl, verify_ms_tl


log = logging.getLogger(__name__)


@dataclass
class EUTLVerification:
    """Preuve de qualification EUTL trouvée pour un TSU cert.

    Sérialisable en JSON direct via dataclasses.asdict → destiné à alimenter
    la page publique `vatseal.eu/eutl-verification` et les attestations V2.
    """
    qualified: bool              # True si granted, False si withdrawn/absent
    territory: str               # État Membre où le TSP est listé (ISO 3166)
    tsp_name: str                # raison sociale officielle
    tsp_trade_name: str | None
    service_name: str
    status: str                  # URI de statut
    status_since: str            # ISO 8601 de début du statut courant
    tsl_url: str                 # URL de la TL qui atteste
    tsu_cert_sha256: str         # hex digest du cert matché (traçabilité)


def _load_cert_der(pem_or_der: bytes | Path) -> bytes:
    """Normalise un input PEM ou DER vers bytes DER."""
    if isinstance(pem_or_der, Path):
        pem_or_der = pem_or_der.read_bytes()
    # Détection PEM simple
    if b"-----BEGIN" in pem_or_der:
        # Parse PEM → extraction du DER. On évite d'importer cryptography
        # pour juste ça : base64 stdlib fait l'affaire.
        import base64
        lines = pem_or_der.decode("ascii", errors="ignore").splitlines()
        b64 = "".join(l for l in lines if l and not l.startswith("-----"))
        return base64.b64decode(b64)
    return pem_or_der


def _cert_sha256(der: bytes) -> str:
    import hashlib
    return hashlib.sha256(der).hexdigest()


def lookup_cert(
    cert: bytes | Path,
    *,
    territory_hint: str | None = None,
    refresh: bool = False,
) -> EUTLVerification | None:
    """Cherche un cert (unique) dans l'EUTL. Wrapper sur lookup_certs_any."""
    target_der = _load_cert_der(cert)
    return lookup_certs_any([target_der],
                            territory_hint=territory_hint, refresh=refresh)


def lookup_certs_any(
    cert_ders: list[bytes],
    *,
    territory_hint: str | None = None,
    refresh: bool = False,
    verify_signatures: bool = False,
) -> EUTLVerification | None:
    """Cherche si l'UN DES certs (candidats) est listé dans l'EUTL comme QTSA.

    Utile pour une chain CMS de timestamp : on donne tous les certs embarqués
    (signer + intermédiaires + root), et on match n'importe lequel. En pratique,
    les MS TL listent souvent le Root CA (clause 5.5.3 EXAMPLE 3) plutôt que
    le TSU feuille lui-même — donc matcher un intermédiaire ou root trouvé
    dans le chain CMS suffit à prouver la qualification du service.

    Args:
        cert_ders: liste de bytes DER à tester.
        territory_hint: code ISO pays pour limiter le scan (ex "ES").
        refresh: force re-download (ignore cache .sha2).

    Returns:
        EUTLVerification au premier match, ou None si aucun candidat ne
        matche.
    """
    if not cert_ders:
        return None
    # Index par bytes pour un lookup O(1)
    target_set = set(cert_ders)
    target_shas = [_cert_sha256(d) for d in cert_ders]
    log.info("lookup EUTL : %d cert(s) candidat(s), SHA-256 = %s",
             len(cert_ders), ", ".join(s[:12] + "…" for s in target_shas))

    # 1. LOTL
    lotl = fetch_tl(LOTL_URL, use_sha2=not refresh)
    lotl_xml = lotl.xml or load_cached(LOTL_URL)
    if lotl_xml is None:
        log.error("LOTL introuvable (cache vide + download raté)")
        return None

    # Vérif signature XMLDSig du LOTL contre trust anchors pinnés (opt-in).
    # En cas d'échec, on abort complètement — si on ne peut pas faire confiance
    # au LOTL, les pointeurs vers les MS TL sont potentiellement empoisonnés.
    if verify_signatures:
        try:
            anchor = verify_lotl(lotl_xml)
            log.info("LOTL signature vérifiée (anchor %s)", anchor["subject_cn"])
        except TLSignatureError as e:
            log.error("LOTL signature KO : %s", e)
            return None

    pointers: list[MSTLPointer] = parse_lotl(lotl_xml)
    log.info("LOTL parsé : %d pointeurs de TL nationales", len(pointers))

    # 2. Filtrage éventuel par territoire hint
    if territory_hint:
        th = territory_hint.upper()
        pointers = [p for p in pointers if p.territory.upper() == th]
        log.info("filtre territoire %s : %d pointeur(s) retenu(s)",
                 th, len(pointers))

    # 3. Scan séquentiel. Un scan parallèle serait possible mais les MS TL
    # changent peu → le cache est très efficace → sériel est simple et assez
    # rapide en hot path.
    # Certaines TL nationales publient en PDF au lieu de XML (violation de
    # la spec §6.1 qui impose .xml/.xtsl) — on filtre sur l'extension pour
    # skip proprement avant de tenter un parse qui échouerait en ParseError.
    for ptr in pointers:
        if not ptr.tsl_url or not ptr.territory:
            continue
        if not (ptr.tsl_url.lower().endswith(".xml")
                or ptr.tsl_url.lower().endswith(".xtsl")):
            log.debug("skip %s : URL non-XML (%s)", ptr.territory, ptr.tsl_url)
            continue
        try:
            tl = fetch_tl(ptr.tsl_url, use_sha2=not refresh)
        except Exception as e:
            log.warning("skip %s fetch : %s", ptr.territory, e)
            continue
        tl_xml = tl.xml or load_cached(ptr.tsl_url)
        if tl_xml is None:
            continue

        # Vérif signature XMLDSig de la TL nationale contre les certs
        # autorisés dans le LOTL (opt-in). En cas d'échec, skip — ne pas
        # faire confiance à une TL mal signée, mais continuer avec les
        # autres (isolation d'un éventuel MS compromis).
        if verify_signatures:
            try:
                verify_ms_tl(tl_xml, ptr.signing_certs_der)
            except TLSignatureError as e:
                log.warning("skip %s signature KO : %s", ptr.territory, e)
                continue

        try:
            services = list(iter_qtsa_services(tl_xml, ptr.territory))
        except Exception as e:
            log.warning("skip %s parse : %s", ptr.territory, e)
            continue

        for svc in services:
            for tsu_der in svc.tsu_certs_der:
                if tsu_der in target_set:
                    matched_sha = _cert_sha256(tsu_der)
                    log.info("match dans TL %s : TSP %s (cert %s…)",
                             ptr.territory, svc.tsp_name, matched_sha[:12])
                    return EUTLVerification(
                        qualified=(svc.status == GRANTED_STATUS),
                        territory=svc.territory,
                        tsp_name=svc.tsp_name,
                        tsp_trade_name=svc.tsp_trade_name,
                        service_name=svc.service_name,
                        status=svc.status,
                        status_since=svc.status_since,
                        tsl_url=ptr.tsl_url,
                        tsu_cert_sha256=matched_sha,
                    )

    log.info("cert non trouvé dans l'EUTL")
    return None


def verification_to_dict(v: EUTLVerification) -> dict:
    """Convertit en dict JSON-serializable, pour consommation par la
    page publique vatseal-www ou par l'attestation PDF V2."""
    return asdict(v)
