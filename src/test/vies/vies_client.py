"""
Client REST pour l'API VIES (VAT Information Exchange System).

VIES est le service de la Commission européenne qui permet de vérifier la
validité d'un numéro de TVA intracommunautaire auprès de l'État membre qui
l'a émis. Deux interfaces existent côté Commission :

    - SOAP historique (`checkVatService`) — XML / WSDL,
    - REST JSON (`/taxation_customs/vies/rest-api/check-vat-number`) — utilisée
      ici, mêmes données et même `requestIdentifier`, sans WSDL.

Ce module est volontairement minimal et sans état — une fonction = un appel
HTTP — pour pouvoir être réutilisé tel quel par un service applicatif
(`app/services/vies_service.py`) une fois validé.

    parse_vat("FR40303265045")              → ("FR", "40303265045")
    check_vat("FR40303265045")              → dict (validation simple)
    check_vat("FR40303265045", "BE0...")    → dict avec requestIdentifier

Le `requestIdentifier` est une preuve opposable retournée par VIES quand
l'appelant fournit son propre numéro de TVA (paramètres `requesterMemberStateCode`
+ `requesterNumber`) : il scelle l'instant de la consultation et permet
ensuite de prouver à un tiers (administration fiscale, contrepartie) qu'on
a bien interrogé VIES à cette date sur ce numéro.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

import requests


VIES_REST_URL = "https://ec.europa.eu/taxation_customs/vies/rest-api/check-vat-number"

# UA explicite : permet à la Commission d'identifier notre trafic dans ses logs
# (utile en cas de discussion sur le rate-limit ou de panne côté VIES). Format
# conforme RFC 7231 §5.5.3, l'URL entre parenthèses étant la convention pour
# les bots/intégrations identifiables.
VIES_USER_AGENT = "VATSeal/0.1 (+https://vatseal.eu)"

# Codes ISO des États membres acceptés par VIES. La Grèce utilise "EL" (et non
# "GR") au sens fiscal européen — c'est le seul écart par rapport à ISO 3166-1
# alpha-2. L'Irlande du Nord utilise "XI" depuis le Brexit (Northern Ireland
# Protocol) ; le reste du UK n'est plus dans VIES.
VIES_COUNTRY_CODES = frozenset({
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR",
    "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO",
    "SE", "SI", "SK", "XI",
})


class _ProofAdapter(requests.adapters.HTTPAdapter):
    """HTTPAdapter qui capture le socket TLS sous-jacent au moment du send.

    Permet à `format_raw_proof()` d'afficher le pair distant et la session TLS
    réellement négociés — preuve cryptographique qu'on a bien parlé au serveur
    légitime de la Commission. Sans ce hook, on perd l'info dès que urllib3
    rend la connexion au pool.
    """
    def __init__(self) -> None:
        super().__init__()
        self.captured: dict = {}

    def send(self, request, **kwargs):
        response = super().send(request, **kwargs)
        try:
            sock = response.raw.connection.sock  # urllib3 ≥ 2 : .connection ; sinon ._connection
        except AttributeError:
            sock = getattr(getattr(response.raw, "_connection", None), "sock", None)
        if sock is not None:
            try:
                peername = sock.getpeername()
                self.captured["peer_ip"] = peername[0]
                self.captured["peer_port"] = peername[1]
            except OSError:
                pass
            try:
                self.captured["tls_version"] = sock.version()
                cipher = sock.cipher()
                if cipher:
                    self.captured["tls_cipher"] = cipher[0]
            except (AttributeError, OSError):
                pass
        return response


class VIESError(Exception):
    """Erreur applicative VIES (HTTP non-2xx, payload invalide, code pays inconnu).

    Les erreurs réseau (timeout, DNS) remontent telles quelles depuis `requests`
    — elles ne signifient pas la même chose qu'un refus VIES.
    """


@dataclass
class VIESResult:
    """Réponse VIES normalisée. Champs alignés sur le JSON renvoyé par l'API.

    `valid` est l'unique drapeau opposable : un nom/adresse vide n'a aucune
    valeur (certains États membres ne diffusent pas ces champs). À l'inverse,
    un numéro `valid=False` signifie que l'État membre déclare ce numéro
    inconnu ou inactif au moment de la requête.

    Les champs `http_*` permettent l'archivage byte-perfect de l'échange — utile
    pour produire une preuve opposable : on peut rejouer la requête, recalculer
    un hash sur la réponse, ou la sceller (timestamping RFC 3161). Le `raw`
    parsé peut perdre l'ordre des clés et la mise en forme exacte, donc on
    stocke aussi le `response_body` brut.
    """
    country_code: str
    vat_number: str
    valid: bool
    request_date: Optional[str] = None        # ISO 8601 retourné par VIES
    name: Optional[str] = None                # raison sociale, si diffusée
    address: Optional[str] = None             # adresse, si diffusée
    request_identifier: Optional[str] = None  # preuve consult. (si requester fourni)
    raw: dict = field(default_factory=dict)   # JSON parsé, pour usage applicatif
    http_status: int = 0                      # code HTTP de la réponse VIES
    http_reason: str = ""                     # ex. "OK"
    request_method: str = "POST"
    request_url: str = ""
    request_headers: dict = field(default_factory=dict)
    request_body: str = ""                    # JSON envoyé, byte-perfect
    response_headers: dict = field(default_factory=dict)
    response_body: str = ""                   # corps de réponse brut, byte-perfect
    # Capture réseau au moment du send — None si le socket n'a pas pu être inspecté
    peer_host: Optional[str] = None           # ex. "ec.europa.eu"
    peer_ip: Optional[str] = None             # ex. "147.67.45.40"
    peer_port: Optional[int] = None           # ex. 443
    tls_version: Optional[str] = None         # ex. "TLSv1.3"
    tls_cipher: Optional[str] = None          # ex. "TLS_AES_256_GCM_SHA384"


def parse_vat(vat: str) -> tuple[str, str]:
    """Sépare un numéro intracommunautaire en (code pays, numéro national).

    Tolère les espaces et la casse — VIES exige un code pays sur 2 lettres
    majuscules suivi du numéro alphanumérique. Ne fait PAS de validation de
    format national (longueur, clé) : c'est le rôle de VIES de le faire.

        parse_vat("fr 40 303 265 045") → ("FR", "40303265045")
    """
    cleaned = "".join(vat.split()).upper()
    if len(cleaned) < 3 or not cleaned[:2].isalpha():
        raise VIESError(f"numéro TVA invalide : {vat!r}")
    country, number = cleaned[:2], cleaned[2:]
    if country not in VIES_COUNTRY_CODES:
        raise VIESError(f"code pays {country!r} non reconnu par VIES")
    if not number:
        raise VIESError(f"numéro TVA vide après le code pays : {vat!r}")
    return country, number


def check_vat(
    vat: str,
    requester_vat: Optional[str] = None,
    timeout: int = 30,
    verbose: bool = False,
) -> VIESResult:
    """Interroge VIES pour vérifier `vat`.

    Si `requester_vat` est fourni, VIES retourne un `requestIdentifier`
    opposable (preuve qu'on a interrogé tel numéro à telle date depuis tel
    autre numéro). Sans requester, l'API répond mais sans cet identifiant.

    `verbose=True` log la requête HTTP préparée (méthode + URL + headers + body)
    sur stdout — utile en debug pour reproduire la requête au curl ou l'auditer.
    """
    country, number = parse_vat(vat)
    payload = {"countryCode": country, "vatNumber": number}

    if requester_vat is not None:
        req_country, req_number = parse_vat(requester_vat)
        payload["requesterMemberStateCode"] = req_country
        payload["requesterNumber"] = req_number

    request = requests.Request(
        "POST",
        VIES_REST_URL,
        json=payload,
        headers={
            "Accept": "application/json",
            "User-Agent": VIES_USER_AGENT,
        },
    )
    session = requests.Session()
    adapter = _ProofAdapter()
    session.mount("https://", adapter)
    prepared = session.prepare_request(request)

    sent_body = prepared.body.decode() if isinstance(prepared.body, bytes) else (prepared.body or "")

    if verbose:
        # Format curl -v canonique : > / < seulement sur les headers, body raw.
        print(f"> {prepared.method} {prepared.url}")
        for k, v in prepared.headers.items():
            print(f"> {k}: {v}")
        print(">")
        print(sent_body)

    response = session.send(prepared, timeout=timeout)

    if verbose:
        print(f"< HTTP/1.1 {response.status_code} {response.reason}")
        for k, v in response.headers.items():
            print(f"< {k}: {v}")
        print("<")
        print(response.text)

    if not response.ok:
        raise VIESError(
            f"VIES HTTP {response.status_code} : {response.text[:200]}"
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise VIESError(f"VIES réponse non-JSON : {response.text[:200]}") from exc

    # VIES renvoie un champ `actionSucceed` côté technique + `valid` côté métier.
    # Un actionSucceed=False indique une panne côté État membre interrogé.
    if data.get("actionSucceed") is False:
        raise VIESError(
            f"VIES a échoué côté serveur : {data.get('errorWrappers') or data}"
        )

    return VIESResult(
        country_code=data.get("countryCode", country),
        vat_number=data.get("vatNumber", number),
        valid=bool(data.get("valid", False)),
        request_date=data.get("requestDate"),
        name=data.get("name") or None,
        address=data.get("address") or None,
        request_identifier=data.get("requestIdentifier") or None,
        raw=data,
        http_status=response.status_code,
        http_reason=response.reason or "",
        request_method=prepared.method or "POST",
        request_url=prepared.url or VIES_REST_URL,
        request_headers=dict(prepared.headers),
        request_body=sent_body,
        response_headers=dict(response.headers),
        response_body=response.text,
        peer_host=urlparse(prepared.url or VIES_REST_URL).hostname,
        peer_ip=adapter.captured.get("peer_ip"),
        peer_port=adapter.captured.get("peer_port"),
        tls_version=adapter.captured.get("tls_version"),
        tls_cipher=adapter.captured.get("tls_cipher"),
    )


def format_raw_proof(result: VIESResult) -> str:
    """Rend l'échange HTTP brut au format curl -v canonique.

    Destiné à la "page 2 — preuve brute" du PDF VATSeal : permet à un
    auditeur/expert de vérifier exactement ce qui a été envoyé à VIES et ce
    qui a été reçu, dans le format de référence du monde HTTP. La sortie est
    suffisante pour rejouer la requête à l'identique avec curl.

    Convention curl :
        *      info de connexion (résolution, TLS) capturée par le client
        > / <  préfixent UNIQUEMENT les headers (sortants / entrants)
        body   imprimé brut, sans préfixe, séparé par une ligne `>` ou `<`

    Les `*` ne sont émis que pour les valeurs réellement capturées au socket
    (peer IP, version TLS, cipher) — rien n'est inventé.
    """
    lines: list[str] = []

    if result.peer_host and result.peer_ip and result.peer_port:
        lines.append(
            f"* Connected to {result.peer_host} ({result.peer_ip}) port {result.peer_port}"
        )
    if result.tls_version:
        cipher = f" / {result.tls_cipher}" if result.tls_cipher else ""
        lines.append(f"* SSL connection using {result.tls_version}{cipher}")

    lines.append(f"> {result.request_method} {result.request_url}")
    for k, v in result.request_headers.items():
        lines.append(f"> {k}: {v}")
    lines.append(">")
    lines.append(result.request_body)

    lines.append(f"< HTTP/1.1 {result.http_status} {result.http_reason}")
    for k, v in result.response_headers.items():
        lines.append(f"< {k}: {v}")
    lines.append("<")
    lines.append(result.response_body)

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# CLI : `python -m test.vies.vies_client FR40303265045 [--requester BE0...]`
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(description="Vérifie un numéro TVA via VIES.")
    parser.add_argument("vat", help="Numéro TVA à vérifier (ex. FR40303265045)")
    parser.add_argument(
        "--requester",
        help="Numéro TVA du demandeur (active le requestIdentifier opposable)",
    )
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Log la requête HTTP envoyée à VIES")
    parser.add_argument("--archive", action="store_true",
                        help="Affiche l'archive byte-perfect (status + request_body + response_body)")
    parser.add_argument("--proof", action="store_true",
                        help="Affiche la preuve brute curl-style (format page 2 du PDF)")
    args = parser.parse_args()

    try:
        result = check_vat(args.vat, args.requester, timeout=args.timeout,
                           verbose=args.verbose)
    except VIESError as exc:
        print(f"erreur VIES : {exc}", file=sys.stderr)
        sys.exit(1)

    if args.proof:
        print(format_raw_proof(result))
    elif args.archive:
        print(f"url               : POST {VIES_REST_URL}")
        print(f"http_status       : {result.http_status}")
        print(f"valid             : {result.valid}")
        print(f"requestIdentifier : {result.request_identifier or '(absent)'}")
        print("--- request_body ---")
        print(result.request_body)
        print("--- response_body ---")
        print(result.response_body)
    elif not args.verbose:
        # -v / --proof / --archive ont déjà sorti l'info utile
        print(json.dumps(result.raw, indent=2, ensure_ascii=False))
