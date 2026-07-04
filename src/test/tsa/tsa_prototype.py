#!/usr/bin/env python3
"""
Prototype VATSeal — timestamping PDF via RFC 3161 (pyHanko).

Horodate un PDF avec une DocTimeStamp PAdES et pose un cartouche visible
charte VATSeal (fond navy, titre bicolore, coins arrondis) en bas à gauche
de la première page.

Usage (depuis src/) :
    python -m test.tsa.tsa_prototype timestamp <pdf> --tsa <alias|url> [--out <pdf>]
    python -m test.tsa.tsa_prototype check     <pdf>
    python -m test.tsa.tsa_prototype list-tsas

La plomberie bas niveau (fonts, couleurs, XObject, champs de signature) est
dans tsa_utils.py. Ce fichier ne contient que l'orchestration des workflows.
"""
import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.pdf_utils.metadata import model as metadata_model
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.signers import PdfTimeStamper
from pyhanko.sign.validation import get_timestamp_chain, validate_pdf_timestamp
from pyhanko_certvalidator import ValidationContext

# Empêche pyHanko d'ajouter "; pyHanko X.Y" au /Producer à chaque signature.
# Dans pyhanko.pdf_utils.metadata.info.update_info_dict(), la concat ne se
# fait que si `VENDOR not in producer_string` — VENDOR = "" est toujours "in"
# toute chaîne → pas de concat. Le brand est posé en amont par la passe
# pikepdf dans le pipeline (pleine révision, pas d'orphelins en scan binaire).
metadata_model.VENDOR = ""

# pylint: disable-next=wrong-import-position
from .tsa_utils import (
    TSAS,
    append_visible_timestamp_field,
    attach_appearance_to_field,
    bottom_left_box,
    build_vatseal_appearance,
    load_trust_roots,
    make_http_timestamper,
    qc_status,
    resolve_tsa,
)

# Silence les warnings pyHanko lors de la validation : sans trust store peuplé,
# la construction de chaîne échoue (attendu) et pollue stderr. Voir le plan
# pour l'évolution vers un snapshot EUTL/AATL.
logging.getLogger("pyhanko_certvalidator").setLevel(logging.CRITICAL)
logging.getLogger("pyhanko.sign.validation").setLevel(logging.CRITICAL)

SIG_FIELD_NAME = "VatSealTimestamp"


def _lookup_eutl(sig, enabled: bool):
    """Lookup EUTL des certs du CMS timestamp. Return None si désactivé ou
    aucun match. Import local pour ne pas forcer la dépendance eutl quand
    on ne fait pas de `check`."""
    if not enabled:
        return None
    try:
        from test.eutl.lookup import lookup_certs_any  # pylint: disable=import-outside-toplevel
    except ImportError:
        return None
    candidates = []
    cert_choices = sig.signed_data['certificates'] if 'certificates' in sig.signed_data else None
    if cert_choices is None:
        return None
    for cc in cert_choices:
        if cc.name == 'certificate':
            candidates.append(cc.chosen.dump())
    if not candidates:
        return None
    return lookup_certs_any(candidates)


# ─────────────────────────────────────────────────────────────────────────────
# Workflow 1 : TIMESTAMP
# ─────────────────────────────────────────────────────────────────────────────

def cmd_timestamp(args: argparse.Namespace) -> int:
    """Horodate un PDF via une TSA RFC 3161 et embarque la réponse.

    Étapes :
        1. Résout l'alias TSA → URL, prépare le client HTTP
        2. Valide le chemin source, calcule le chemin de sortie (préfixé UTC)
        3. Ouvre le PDF en incremental writer
        4. Ajoute le cartouche visible charte VATSeal (widget bas-gauche)
        5. Appelle la TSA, embarque le token comme DocTimeStamp PAdES, écrit le PDF
    """

    # 1. Résolution TSA & client HTTP
    url = resolve_tsa(args.tsa)
    timestamper = make_http_timestamper(url)
    tsa_display = urlparse(url).hostname or args.tsa

    # 2. Chemins
    src = Path(args.path).resolve()
    if not src.is_file():
        print(f"erreur : {src} introuvable", file=sys.stderr)
        return 2

    if args.out:
        out_path = Path(args.out).resolve()
    else:
        prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
        tsa_label = args.tsa if args.tsa in TSAS else tsa_display
        out_dir = Path(__file__).parent.parent / "output"
        out_dir.mkdir(exist_ok=True)
        out_path = out_dir / f"{prefix}_{tsa_label}_{src.name}"

    # 3-4-5. Pipeline PDF
    with open(src, "rb") as f_in, open(out_path, "wb") as f_out:
        writer = IncrementalPdfFileWriter(f_in)

        # 4. Cartouche visible charte VATSeal, bas-gauche de la page 1,
        # ajouté AVANT le timestamping pour que ses octets soient couverts
        # par le hash de la DocTimeStamp (altération détectable).
        # Cliquer sur le widget ouvre la popup de validation Adobe.
        # margin_left=51pt (~18mm) aligne le cartouche sur le padding gauche
        # du body du template ; margin_bottom=85pt le remonte au-dessus du footer.
        box = bottom_left_box(box_w=180, margin_left=51, margin_bottom=85)
        append_visible_timestamp_field(writer, SIG_FIELD_NAME, box)
        box_w, box_h = box[2] - box[0], box[3] - box[1]
        xobj_ref = build_vatseal_appearance(writer, box_w, box_h, tsa_display)
        attach_appearance_to_field(writer, SIG_FIELD_NAME, xobj_ref)

        # 5. DocTimeStamp PAdES. Avec LTV (défaut), pyHanko construit la
        # chaîne de validation (via trust roots locaux + fetch AIA pour les
        # intermédiaires), collecte les CRLs/OCSP, et fige tout dans le DSS
        # du PDF → signature vérifiable même après expiration du cert TSA.
        # Sans trust root pour la TSA en jeu, pyHanko lève PathBuildingError
        # et on bascule silencieusement en mode non-LTV.
        validation_ctx = None
        if args.ltv:
            roots = load_trust_roots()
            if roots:
                validation_ctx = ValidationContext(
                    trust_roots=roots, allow_fetching=True
                )
            else:
                print(
                    "   ⚠ LTV demandé mais aucun trust root dans certs/ → "
                    "fallback non-LTV",
                    file=sys.stderr,
                )
        stamper = PdfTimeStamper(timestamper=timestamper, field_name=SIG_FIELD_NAME)
        stamper.timestamp_pdf(
            writer,
            md_algorithm="sha256",
            output=f_out,
            validation_context=validation_ctx,
        )

    # Garde-fou : scan binaire du PDF final pour s'assurer qu'aucun orphelin
    # (révision pré-signature pas clean, regression VENDOR monkey-patch côté
    # pyHanko, etc.) ne soit signé sous le byte range PAdES. Échoue dur si
    # une fuite est détectée — préférable à livrer un PDF qui fuit en prod.
    from test.pdf_build.verify import scan_binary_leaks  # pylint: disable=import-outside-toplevel
    leaks = scan_binary_leaks(out_path)
    if leaks:
        print(f"ERREUR — fuite binaire dans {out_path.name} :", file=sys.stderr)
        for pattern, count in leaks.items():
            print(f"   {pattern.decode():14} : {count} occurrence(s)", file=sys.stderr)
        print("   → PDF non publiable. Vérifier la chaîne de build "
              "(VENDOR pyHanko, full rewrite pikepdf, etc.).", file=sys.stderr)
        return 3

    print(f"OK — {out_path}")
    print(f"   TSA  : {url}")
    print(f"   LTV  : {'oui (DSS peuplé)' if validation_ctx else 'non (timestamp seul)'}")
    return 0


# ─────────────────────────────────────────────────────────────────────────────
# Workflow 2 : CHECK
# ─────────────────────────────────────────────────────────────────────────────

def cmd_check(args: argparse.Namespace) -> int:
    """Vérifie tous les document timestamps embarqués dans un PDF.

    Pour chaque DocTimeStamp trouvé, rapporte :
        - intact       : les octets signés correspondent au PDF courant
        - valide       : la signature TSA est cryptographiquement correcte
        - signed_time  : la genTime du serveur de la TSA (horloge certifiée)
        - TSA cert     : identité du certificat signataire
        - trust_issue  : éventuel problème de chaîne de confiance

    Note : sans trust store peuplé (cf. plan Option 1/2/3), trust_issue sera
    toujours NO_CERTIFICATE_CHAIN_FOUND. Ceci n'invalide pas intact/valide,
    qui sont des vérifs purement cryptographiques locales.
    """
    src = Path(args.path).resolve()
    if not src.is_file():
        print(f"erreur : {src} introuvable", file=sys.stderr)
        return 2

    # strict=False : autorise les PDF à table xref hybride (courant, pas un
    # risque pour la vérification d'un timestamp).
    # trust_roots chargés depuis certs/ : sans eux, toute chaîne TSA tombe
    # en NO_CERTIFICATE_CHAIN_FOUND. allow_fetching=True pour compléter via AIA.
    validation_ctx = ValidationContext(
        trust_roots=load_trust_roots(),
        allow_fetching=True,
    )
    overall_ok = True

    with open(src, "rb") as f:
        reader = PdfFileReader(f, strict=False)
        timestamps = list(get_timestamp_chain(reader))
        if not timestamps:
            print("aucun document timestamp trouvé dans le PDF", file=sys.stderr)
            return 1

        print(f"{len(timestamps)} document timestamp(s) trouvé(s) dans {src.name}\n")
        for i, sig in enumerate(timestamps, 1):
            status = validate_pdf_timestamp(sig, validation_context=validation_ctx)
            ok = bool(status.intact and status.valid)
            overall_ok = overall_ok and ok

            print(f"[{i}] champ        : {sig.field_name}")
            print(f"    intact       : {status.intact}")
            print(f"    valide       : {status.valid}")
            print(f"    signed_time  : {status.timestamp}")
            print(f"    hash alg     : {status.md_algorithm}")
            print(f"    TSA cert     : {status.signing_cert.subject.human_friendly}")
            qc = qc_status(status.signing_cert)
            if qc["qualified"]:
                badges = ["QcCompliance (eIDAS qualifié)"]
                if qc["on_qscd"]:
                    badges.append("QcSSCD")
                if qc["qc_type"]:
                    badges.append(f"QcType={qc['qc_type']}")
                print(f"    eIDAS        : ✓ {', '.join(badges)}")
            elif qc["is_tsa"]:
                # Cert TSU : la qualification d'un timestamp eIDAS se constate
                # via l'EUTL (art. 42), pas via QcStatements sur le TSU.
                # On fait un lookup effectif dans les TL nationales via le
                # module `test.eutl` plutôt qu'afficher un message générique.
                eutl_match = _lookup_eutl(sig, args.eutl)
                if eutl_match and eutl_match.qualified:
                    print(f"    eIDAS        : ✓ qualifié EUTL — "
                          f"{eutl_match.tsp_name} ({eutl_match.territory}), "
                          f"granted depuis {eutl_match.status_since[:10]}")
                elif eutl_match:
                    print(f"    eIDAS        : ⚠ listé EUTL mais statut "
                          f"{eutl_match.status.rsplit('/', 1)[-1]} "
                          f"({eutl_match.tsp_name}, {eutl_match.territory})")
                elif args.eutl:
                    print("    eIDAS        : ✗ cert TSU non trouvé dans l'EUTL")
                else:
                    print("    eIDAS        : cert TSU (EUTL skip, utiliser --eutl)")
            else:
                print("    eIDAS        : non qualifié (aucun QcCompliance)")
            if status.trust_problem_indic:
                print(f"    trust_issue  : {status.trust_problem_indic}")
            print(f"    résultat     : {'VALID' if ok else 'INVALID'}\n")

    return 0 if overall_ok else 1


# ─────────────────────────────────────────────────────────────────────────────
# Workflow 3 : LIST-TSAS
# ─────────────────────────────────────────────────────────────────────────────

def cmd_list_tsas(_args: argparse.Namespace) -> int:
    """Imprime les alias TSA pré-configurés (utile pour --tsa)."""
    width = max(len(k) for k in TSAS)
    for alias, url in TSAS.items():
        print(f"  {alias.ljust(width)}  {url}")
    return 0


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def main() -> int:
    """Point d'entrée CLI : parse les arguments et dispatche vers le sous-command."""
    parser = argparse.ArgumentParser(
        description="Prototype RFC 3161 timestamping sur PDF (pyHanko)."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ts = sub.add_parser("timestamp", help="timestamp un PDF via une TSA RFC 3161")
    p_ts.add_argument("path", help="chemin du PDF à timestamper")
    p_ts.add_argument("--tsa", required=True, help="URL TSA ou alias (voir list-tsas)")
    p_ts.add_argument(
        "--out",
        help="chemin de sortie (défaut: <dir>/YYYY-MM-DD_HHMMSS_<tsa>_<nom>.pdf)",
    )
    p_ts.add_argument(
        "--no-ltv",
        dest="ltv",
        action="store_false",
        help="désactive l'embed LTV (CRLs/OCSP). Défaut : LTV activé.",
    )
    p_ts.set_defaults(func=cmd_timestamp, ltv=True)

    p_ck = sub.add_parser("check", help="vérifier les document timestamps d'un PDF")
    p_ck.add_argument("path", help="chemin du PDF timestampé")
    p_ck.add_argument(
        "--no-eutl",
        dest="eutl",
        action="store_false",
        help="désactive le lookup EUTL pour les certs TSU. Défaut : activé "
             "(utilise test.eutl, cache HTTP partagé).",
    )
    p_ck.set_defaults(func=cmd_check, eutl=True)

    p_ls = sub.add_parser("list-tsas", help="lister les alias TSA pré-configurés")
    p_ls.set_defaults(func=cmd_list_tsas)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
