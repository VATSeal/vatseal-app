"""
Échantillonne une TVA par pays via Wikidata (propriété P3608) puis interroge
VIES pour chacune avec KERN & LIGA comme requester. Objectif : observer la
variation du `requestIdentifier` retourné selon l'État membre interrogé.

Wikidata est la seule source publique cross-EU exposant des numéros TVA
nominatifs : on requête son endpoint SPARQL, on filtre par pays (P17), on
prend un échantillon par code ISO (P297), puis on tape VIES.
"""
from __future__ import annotations

import base64
import time
from typing import Optional

import requests

from .vies_client import VIESError, check_vat


REQUESTER = "FR88898942255"  # KERN & LIGA, par convention de test du projet

# Codes ISO Wikidata (P297) pour les 27 États membres + XI (NI Protocol).
# Note : Wikidata utilise "GR" pour la Grèce, mais VIES attend "EL" — la
# conversion est faite à l'envoi vers VIES.
EU_ISO_CODES = [
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR",
    "GR", "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL",
    "PT", "RO", "SE", "SI", "SK",
]

WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"

SPARQL_QUERY_ONE = """
SELECT ?vat WHERE {
  ?country wdt:P297 "%s" .
  ?company wdt:P17 ?country .
  ?company wdt:P3608 ?vat .
}
LIMIT 5
"""


def fetch_wikidata_vats() -> dict[str, list[str]]:
    """Renvoie {countryCode: [vat, ...]} via 27 mini-queries SPARQL.

    Une seule requête couvrant tous les pays sature le Query Service (P3608
    a trop d'occurrences) — on découpe en une requête par pays, LIMIT 5,
    sans SERVICE label. Bonus : on contourne le throttling éventuel.
    """
    headers = {
        "User-Agent": "VATSeal-test/1.0 (https://vatseal.eu)",
        "Accept": "application/sparql-results+json",
    }
    by_country: dict[str, list[str]] = {}
    for cc in EU_ISO_CODES:
        try:
            response = requests.post(
                WIKIDATA_SPARQL,
                data={"query": SPARQL_QUERY_ONE % cc, "format": "json"},
                headers=headers,
                timeout=30,
            )
            response.raise_for_status()
            rows = response.json()["results"]["bindings"]
        except requests.RequestException as exc:
            print(f"  Wikidata {cc} : échec ({exc}), on saute")
            continue

        vats = [r["vat"]["value"] for r in rows]
        if vats:
            by_country[cc] = vats
        time.sleep(0.2)  # poli avec WDQS
    return by_country


def normalize_vat(country_code: str, raw_vat: str) -> str:
    """Construit un numéro VIES (CC + chiffres) à partir du brut Wikidata.

    Wikidata stocke parfois `FR40303265045`, parfois `40303265045` seul. On
    s'assure que le préfixe pays est bien présent. Wikidata "GR" → VIES "EL".
    """
    vies_cc = "EL" if country_code == "GR" else country_code
    cleaned = "".join(raw_vat.split()).upper()
    if cleaned.startswith(country_code) or cleaned.startswith(vies_cc):
        return vies_cc + cleaned[2:]
    return vies_cc + cleaned


def decode_identifier(req_id: str) -> Optional[str]:
    """Tente un decode base64 pour afficher la structure interne en hex."""
    if not req_id:
        return None
    try:
        raw = base64.b64decode(req_id + "==")
        return raw.hex()
    except Exception:
        return None


def main() -> None:
    print("Récupération des TVAs depuis Wikidata…")
    catalog = fetch_wikidata_vats()
    missing = [cc for cc in EU_ISO_CODES if cc not in catalog]
    print(f"  → {len(catalog)} pays trouvés, {len(missing)} manquants : {missing}\n")

    print(f"{'Pays':<4} {'TVA testée':<22} {'valid':<6} {'requestIdentifier':<24} hex (12o)")
    print("-" * 100)

    for cc in EU_ISO_CODES:
        candidates = catalog.get(cc, [])
        if not candidates:
            print(f"{cc:<4} (aucune TVA dans Wikidata)")
            continue

        # Essaie successivement chaque candidat jusqu'à un appel VIES qui aboutit
        # (un numéro Wikidata peut être obsolète / l'État membre peut throttle).
        last_err: Optional[str] = None
        for raw_vat in candidates[:3]:
            vat = normalize_vat(cc, raw_vat)
            try:
                result = check_vat(vat, requester_vat=REQUESTER, timeout=20)
            except VIESError as exc:
                last_err = f"{vat} → {exc}"
                continue
            except requests.RequestException as exc:
                last_err = f"{vat} → réseau : {exc}"
                continue

            req_id = result.request_identifier or ""
            hex_dump = decode_identifier(req_id) or "-"
            print(f"{cc:<4} {vat:<22} {str(result.valid):<6} {req_id:<24} {hex_dump}")
            time.sleep(0.5)  # poli avec VIES
            break
        else:
            print(f"{cc:<4} échec : {last_err}")


if __name__ == "__main__":
    main()
