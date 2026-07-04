#!/usr/bin/env python3
"""
CLI du module EUTL — prouver la qualification d'un TSU eIDAS.

Sous-commandes :
    lookup <pem>        vérifie si un cert TSU est dans l'EUTL comme QTSA
    lookup-pdf <pdf>    extrait le cert TSU d'un PDF signé et lookup
    refresh             force re-download du LOTL et des 27 TL nationales
    info                diagnostic du cache local

Exemples (depuis src/) :
    python -m test.eutl.eutl lookup test/certs/sectigo-q_tsu.pem --territory ES
    python -m test.eutl.eutl lookup-pdf test/output/attestation.pdf --json
    python -m test.eutl.eutl refresh
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from .fetch import LOTL_URL, fetch_tl, CACHE_DIR
from .lookup import lookup_cert, lookup_certs_any, verification_to_dict
from .parse import parse_lotl


def _cmd_lookup(args: argparse.Namespace) -> int:
    cert_path = Path(args.cert).resolve()
    if not cert_path.is_file():
        print(f"erreur : {cert_path} introuvable", file=sys.stderr)
        return 2

    v = lookup_cert(cert_path, territory_hint=args.territory,
                    refresh=args.refresh, verify_signatures=args.verify)
    if v is None:
        msg = "cert non trouvé dans l'EUTL"
        if args.json:
            print(json.dumps({"qualified": False, "found": False, "message": msg}))
        else:
            print(f"✗ {msg}")
        return 1

    if args.json:
        d = verification_to_dict(v)
        d["found"] = True
        print(json.dumps(d, indent=2, ensure_ascii=False))
    else:
        _pretty_print(v)
    return 0 if v.qualified else 1


def _cmd_lookup_pdf(args: argparse.Namespace) -> int:
    """Extrait tous les certs du CMS timestamp d'un PDF et lookup any.

    Les MS TL listent en général le Root CA plutôt que le TSU feuille (cf.
    clause 5.5.3 EXAMPLE 3 de ETSI TS 119 612) — on doit donc matcher
    N'IMPORTE LEQUEL des certs embarqués dans la SignedData CMS du
    DocTimeStamp : signer, intermédiaires, root. Un match prouve que le
    service qui a produit le timestamp est listé QTSA qualifié.
    """
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import get_timestamp_chain

    pdf_path = Path(args.pdf).resolve()
    if not pdf_path.is_file():
        print(f"erreur : {pdf_path} introuvable", file=sys.stderr)
        return 2

    with open(pdf_path, "rb") as f:
        reader = PdfFileReader(f, strict=False)
        ts_sigs = list(get_timestamp_chain(reader))
        if not ts_sigs:
            print("aucun DocTimeStamp dans ce PDF", file=sys.stderr)
            return 1

        sig = ts_sigs[0]
        # Extraction de tous les certs X.509 du CMS SignedData. Le champ
        # `certificates` de SignedData contient des CertificateChoices
        # (peut inclure attribute certs) — on filtre sur les X.509 regular.
        candidates: list[bytes] = []
        signed_data = sig.signed_data
        cert_choices = signed_data['certificates'] if 'certificates' in signed_data else None
        if cert_choices is None:
            print("aucun cert dans le SignedData du timestamp", file=sys.stderr)
            return 1
        for cc in cert_choices:
            if cc.name == 'certificate':
                candidates.append(cc.chosen.dump())
        if not candidates:
            print("aucun X.509 regular dans le CMS", file=sys.stderr)
            return 1
        print(f"  chain CMS : {len(candidates)} cert(s) candidats")

    v = lookup_certs_any(candidates,
                          territory_hint=args.territory,
                          refresh=args.refresh,
                          verify_signatures=args.verify)
    if v is None:
        if args.json:
            print(json.dumps({"qualified": False, "found": False,
                              "message": "TSU cert not in EUTL"}))
        else:
            print("✗ le TSU du PDF n'est pas listé dans l'EUTL")
        return 1

    if args.json:
        d = verification_to_dict(v)
        d["found"] = True
        print(json.dumps(d, indent=2, ensure_ascii=False))
    else:
        _pretty_print(v)
    return 0 if v.qualified else 1


def _cmd_refresh(_args: argparse.Namespace) -> int:
    """Force re-download du LOTL + des 27 TL nationales (purge cache)."""
    print(f"refresh : {LOTL_URL}")
    lotl = fetch_tl(LOTL_URL, use_sha2=False)
    print(f"  sha256 = {lotl.sha256_hex}")

    ptrs = parse_lotl(lotl.xml or b"")
    for i, p in enumerate(ptrs, 1):
        if not p.tsl_url:
            continue
        try:
            r = fetch_tl(p.tsl_url, use_sha2=False)
            print(f"[{i:2}/{len(ptrs)}] {p.territory}  {r.sha256_hex[:16]}…")
        except Exception as e:
            print(f"[{i:2}/{len(ptrs)}] {p.territory}  ERREUR : {e}")
    return 0


def _cmd_info(_args: argparse.Namespace) -> int:
    """Inspecte le cache local."""
    if not CACHE_DIR.is_dir():
        print(f"cache vide : {CACHE_DIR}")
        return 0
    xmls = sorted(CACHE_DIR.glob("*.xml"))
    print(f"cache : {CACHE_DIR} ({len(xmls)} TL)")
    total = 0
    for p in xmls:
        size_kb = p.stat().st_size / 1024
        total += p.stat().st_size
        sha2 = p.with_suffix(".sha2")
        sha_short = sha2.read_text().strip()[:16] + "…" if sha2.is_file() else "?"
        print(f"  {p.name:<30} {size_kb:>7.1f} KB  {sha_short}")
    print(f"  total : {total / 1024 / 1024:.2f} MB")
    return 0


def _pretty_print(v) -> None:
    """Rendu humain d'un EUTLVerification."""
    badge = "✓" if v.qualified else "✗"
    status_label = "QUALIFIÉ EUTL" if v.qualified else f"NON ACTIF ({v.status})"
    print(f"{badge} {status_label}")
    print(f"  TSP            : {v.tsp_name}")
    if v.tsp_trade_name:
        print(f"  (trade name)   : {v.tsp_trade_name}")
    print(f"  Service        : {v.service_name}")
    print(f"  Pays           : {v.territory}")
    print(f"  Statut depuis  : {v.status_since}")
    print(f"  TL source      : {v.tsl_url}")
    print(f"  Cert SHA-256   : {v.tsu_cert_sha256}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lu = sub.add_parser("lookup", help="lookup d'un cert TSU (PEM ou DER)")
    p_lu.add_argument("cert", help="chemin du cert TSU")
    p_lu.add_argument("--territory", help="hint pays ISO pour limiter le scan")
    p_lu.add_argument("--refresh", action="store_true",
                      help="ignore le cache, force re-download")
    p_lu.add_argument("--verify", action="store_true",
                      help="verify signatures XMLDSig (LOTL + TL nationales) "
                           "contre trust anchors pinnés. Plus lent.")
    p_lu.add_argument("--json", action="store_true",
                      help="output JSON (consommable par vatseal-www)")
    p_lu.set_defaults(func=_cmd_lookup)

    p_lp = sub.add_parser("lookup-pdf", help="lookup du TSU d'un PDF signé")
    p_lp.add_argument("pdf", help="chemin du PDF horodaté")
    p_lp.add_argument("--territory", help="hint pays ISO")
    p_lp.add_argument("--refresh", action="store_true")
    p_lp.add_argument("--verify", action="store_true",
                      help="verify signatures XMLDSig")
    p_lp.add_argument("--json", action="store_true")
    p_lp.set_defaults(func=_cmd_lookup_pdf)

    p_rf = sub.add_parser("refresh", help="force re-download LOTL + 27 TL")
    p_rf.set_defaults(func=_cmd_refresh)

    p_in = sub.add_parser("info", help="diagnostic du cache local")
    p_in.set_defaults(func=_cmd_info)

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
