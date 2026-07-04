#!/usr/bin/env python3
"""
Rendu PDF/A-2b du template attestation statique (stage 1 du pipeline).

Pipeline par défaut :
    HTML + CSS → WeasyPrint (pdf_variant='pdf/a-2b')
                  → pikepdf + fontTools (fix hmtx + brand)
                    → pyHanko (signature qualifiée)

En mode `pdf_variant='pdf/a-2b'`, WeasyPrint pose directement OutputIntent
sRGB ICC, /Metadata catalog XMP, /ID trailer, et impose l'embed des fonts
(@font-face). Reste une seule non-conformité veraPDF au sortir : clause
6.2.11.5 (glyph widths : /W correct mais hmtx des TTF embeddées à zéro) —
corrigée ensuite par la passe pikepdf+fontTools dans pipeline.py.

Usage (depuis src/) :
    python -m test.pdf_build.render [--out <pdf>]
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from weasyprint import HTML


TEMPLATE_PATH = Path(__file__).parent / "templates" / "attestation.html"
OUTPUT_DIR = Path(__file__).parent.parent / "output"


def render(template: Path, out_path: Path) -> None:
    """Rend le template HTML en PDF/A-2b via WeasyPrint.

    `base_url` pointe sur le dossier du template pour que les chemins relatifs
    (../img/, ../fonts/) résolvent correctement via le file:// resolver
    par défaut de WeasyPrint.

    Options clés :
        - pdf_variant='pdf/a-2b' : active les marqueurs XMP/OutputIntent/ICC
          et impose l'embed des fonts (WeasyPrint refuse la génération si un
          glyph ne peut pas être embed, ce qui est le but d'un PDF/A).
        - pdf_version='1.7' : PDF/A-2 est basé sur ISO 32000-1 (PDF 1.7).
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)

    html = HTML(filename=str(template), base_url=str(template.parent))
    # pdf_variant / pdf_version sont des kwargs directs de write_pdf (absorbés
    # par **options). Les passer dans un dict `options=` les enferme sous une
    # clé jamais relue → WeasyPrint tombe en mode PDF normal silencieusement.
    html.write_pdf(
        target=str(out_path),
        pdf_variant="pdf/a-2b",
        pdf_version="1.7",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument(
        "--out",
        help="chemin de sortie (défaut: test/output/YYYY-MM-DD_HHMMSS_attestation.pdf)",
    )
    parser.add_argument(
        "--template",
        default=str(TEMPLATE_PATH),
        help=f"template HTML (défaut: {TEMPLATE_PATH})",
    )
    args = parser.parse_args()

    template = Path(args.template).resolve()
    if not template.is_file():
        print(f"erreur : template {template} introuvable", file=sys.stderr)
        return 2

    if args.out:
        out_path = Path(args.out).resolve()
    else:
        prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
        out_path = OUTPUT_DIR / f"{prefix}_attestation.pdf"

    print(f"rendu : {template.name} → {out_path}")
    render(template, out_path)
    size_kb = out_path.stat().st_size / 1024
    print(f"OK — {out_path} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
