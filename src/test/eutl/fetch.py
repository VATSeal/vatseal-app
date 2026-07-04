"""
Téléchargement du LOTL (List of Trusted Lists) et des TL nationales eIDAS.

Référence : ETSI TS 119 612 V2.3.1, clauses 5.3.13 (LOTL) et 6.1 (publication).

Optimisation clé — le `.sha2` :
    Chaque Trusted List publie un fichier compagnon à même URL avec suffixe
    `.xml` → `.sha2` contenant le SHA-256 du binaire .xml en hex. On télécharge
    d'abord le .sha2 (~70 bytes), on compare au dernier .sha2 en cache ; si
    identique, on ne retélécharge PAS le .xml. Sinon, nouveau téléchargement.

    → économie ~99% de bande passante pour les runs quotidiens de maintenance
    (le LOTL change rarement, les TL nationales changent en moyenne 2-4× par
    an chacune).

Cache disque :
    Tous les fichiers téléchargés (.xml + .sha2) sont persistés dans
    <repo>/test/eutl/.cache/. Repoussoir à la maladie du "téléchargement à
    chaque lancement" qui ferait peser un load pas nécessaire sur les serveurs
    MS et ralentirait chaque test.

V0 — ce qu'on NE fait PAS encore :
    - Vérif XMLDSig du LOTL et des TL (reporté V1, nécessite signxml/xmlsec).
      En attendant, on se repose sur l'authentification TLS pour l'intégrité
      en transit ; c'est pas complet ISO mais suffisant pour un MVP "ai-je
      bien parlé à ec.europa.eu".
    - Mirror / fallback si le LOTL ou une TL est indisponible (on échoue
      gracieusement avec warning).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import requests


LOTL_URL = "https://ec.europa.eu/tools/lotl/eu-lotl.xml"

# Timeout large pour éviter les faux négatifs sur les MS TLs lentes
# (certains serveurs gouvernementaux sont capricieux).
HTTP_TIMEOUT = 30

# UA explicite pour permettre aux opérateurs TL de nous identifier dans leurs
# logs en cas de discussion ou de rate-limit. Format RFC 7231 §5.5.3.
USER_AGENT = "VATSeal-EUTL/0.1 (+https://vatseal.eu)"

CACHE_DIR = Path(__file__).parent / ".cache"

log = logging.getLogger(__name__)


@dataclass
class FetchResult:
    """Résultat d'un fetch. `xml` est None si rien n'a changé vs cache."""
    xml: bytes | None
    sha256_hex: str
    from_cache: bool


def _http_get(url: str) -> bytes:
    """GET HTTP avec UA + Accept TL, renvoie le body ou lève l'exception."""
    resp = requests.get(
        url,
        timeout=HTTP_TIMEOUT,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.etsi.tsl+xml,application/xml,*/*",
        },
    )
    resp.raise_for_status()
    return resp.content


def _cache_path(url: str) -> Path:
    """Mappe une URL TL vers son chemin cache local.

    On utilise le suffixe de path comme nom de fichier (simple, lisible,
    et comme les TL sont toujours `<something>/<name>.xml`, ça donne des
    noms comme `eu-lotl.xml` ou `tsl-be.xml`). En cas de collision
    (improbable), le premier chargé gagne — le caller peut purger .cache/
    si besoin.
    """
    from urllib.parse import urlparse
    name = Path(urlparse(url).path).name or "unknown.xml"
    return CACHE_DIR / name


def fetch_tl(url: str, use_sha2: bool = True) -> FetchResult:
    """Télécharge une Trusted List (LOTL ou MS TL) avec optim .sha2.

    Si `use_sha2=True` (défaut) :
        1. GET `<url>.sha2` (suffixe .xml remplacé) → digest distant
        2. Compare au digest local en cache (si existe)
        3. Si identique → renvoie (xml=None, ...) depuis le cache
        4. Sinon → GET le .xml complet, persiste en cache, renvoie (xml=...)

    Si `use_sha2=False` (force refresh) ou si le serveur ne sert pas de .sha2
    (certaines MS TL ne le publient pas bien que la spec l'exige) :
        → GET direct du .xml, cache updated.
    """
    import hashlib

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    xml_cache = _cache_path(url)
    sha2_cache = xml_cache.with_suffix(".sha2")

    # 1. Si .sha2 compagnon dispo → check rapide
    if use_sha2:
        sha2_url = url[:-4] + ".sha2" if url.endswith(".xml") else url + ".sha2"
        try:
            # Tolérance encoding : certaines MS TL (SK) servent un .sha2
            # avec BOM/non-ASCII — on decode en latin-1 qui accepte tout,
            # puis on extrait la séquence hex.
            remote_sha = _http_get(sha2_url).decode("latin-1").strip().split()[0]
        except (requests.HTTPError, requests.RequestException, IndexError):
            remote_sha = None

        if remote_sha and xml_cache.is_file() and sha2_cache.is_file():
            local_sha = sha2_cache.read_text(encoding="ascii").strip()
            if local_sha.lower() == remote_sha.lower():
                log.debug("cache hit via .sha2 : %s", url)
                return FetchResult(xml=None, sha256_hex=local_sha, from_cache=True)

    # 2. Téléchargement complet
    log.info("download : %s", url)
    xml = _http_get(url)
    sha = hashlib.sha256(xml).hexdigest()
    xml_cache.write_bytes(xml)
    sha2_cache.write_text(sha, encoding="ascii")
    return FetchResult(xml=xml, sha256_hex=sha, from_cache=False)


def load_cached(url: str) -> bytes | None:
    """Lit la dernière version cache d'une TL (pour post-hit où xml=None)."""
    p = _cache_path(url)
    return p.read_bytes() if p.is_file() else None
