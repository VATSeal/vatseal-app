#!/usr/bin/env python3
"""
Génère le SVG filigrane (shield + "VATSeal") utilisé en background repeat par
le template d'attestation. Paramètres exposés en CLI : couleur, opacité,
angle, taille de tuile.

Usage (depuis src/) :
    python -m test.pdf_build.build_watermark            # défauts
    python -m test.pdf_build.build_watermark --color '#0F2D6E' --opacity 0.04
    python -m test.pdf_build.build_watermark --angle -20 --tile 70
"""
import argparse
from pathlib import Path

OUT_PATH = Path(__file__).parent / "img" / "watermark.svg"

# Mode "logo" : shield bouclier + "VATSeal" à côté, tuile centrée.
LOGO_TMPL = """<svg xmlns="http://www.w3.org/2000/svg" width="{tile}mm" height="{tile}mm" viewBox="0 0 {tile} {tile}">
  <g transform="rotate({angle} {cx} {cx})" opacity="{opacity}">
    <g fill="none" stroke="{color}" stroke-width="1.6">
      <path d="M20.5 30.5L27.5 33.1C27.85 33.27 28.08 33.56 28.08 33.97V41.5C28.08 43.81 26.63 45.84 24.6 47L20.5 49.04L16.4 47C14.37 45.84 12.92 43.81 12.92 41.5V33.97C12.92 33.56 13.15 33.27 13.5 33.1L20.5 30.5Z"/>
      <path d="M16.55 40.4L18.86 42.71L23.48 38.09" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
    <text x="32" y="45" font-family="Space Grotesk, sans-serif" font-weight="700" font-size="11" fill="{color}" stroke="none" dominant-baseline="middle">VATSeal</text>
  </g>
</svg>
"""

# Mode "text" : ligne horizontale « VATSeal/ » étirée via textLength pour
# occuper exactement la largeur du tile → CSS background-repeat chaîne des
# « VATSeal/VATSeal/VATSeal/… » continus sans coupure visible. Hauteur de
# tuile = font-size × 1.1 pour un inter-ligne serré. Pas de rotation.
TEXT_TMPL = """<svg xmlns="http://www.w3.org/2000/svg" width="{tile_w}mm" height="{tile_h}mm" viewBox="0 0 {tile_w} {tile_h}">
  <g opacity="{opacity}">
    <text x="0" y="{cy}" textLength="{text_len}" lengthAdjust="spacingAndGlyphs"
          font-family="Space Grotesk, sans-serif" font-weight="700"
          font-size="{font_size}" fill="{color}" dominant-baseline="middle">{text_row}</text>
  </g>
</svg>
"""


def build(color: str, opacity: float, angle: float, tile: float,
          mode: str = "logo", text: str = "VATSeal",
          fields: list[str] | None = None,
          out: Path = OUT_PATH) -> Path:
    if mode == "text":
        # Compose la ligne : "VATSeal" + champs variables séparés par '#'.
        # Strip tirets et espaces dans les champs (dates "2026-04-18" →
        # "20260418", TVA "FR 88 …" → "FR88…") pour densifier le flow.
        def _clean(s: str) -> str:
            return s.replace("-", "").replace(" ", "").replace(":", "")
        row_parts = [text] + [_clean(f) for f in (fields or []) if f]
        # Trailing '#' → garantit un délimiteur entre le dernier champ d'une
        # tuile et le premier de la suivante (sinon fusion glyph, ex: D↔V).
        row_text = "#".join(row_parts) + "#"
        # Auto-dimensionne la font pour que le texte occupe ~85% du tile via
        # textLength. Plus la ligne est longue, plus la font rapetisse → le
        # user passe --tile pour piloter la densité globale.
        font_size = 1.55 * tile / max(1, len(row_text))
        tile_h = font_size
        text_len = tile
        out.write_text(TEXT_TMPL.format(
            tile_w=tile, tile_h=tile_h, cy=tile_h / 2,
            opacity=opacity, color=color, text_len=text_len,
            font_size=font_size, text_row=row_text,
        ))
    else:
        out.write_text(LOGO_TMPL.format(
            tile=tile, cx=tile / 2, angle=angle,
            opacity=opacity, color=color,
        ))
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    p.add_argument("--color", default="#6B7383", help="couleur du filigrane (défaut: --muted)")
    p.add_argument("--opacity", type=float, default=0.05, help="opacité 0..1 (défaut: 0.05)")
    p.add_argument("--angle", type=float, default=-30, help="angle rotation en degrés (défaut: -30)")
    p.add_argument("--tile", type=float, default=90,
                   help="taille de la tuile SVG en mm (défaut: 90). `background-size` côté CSS pilote le repeat.")
    p.add_argument("--mode", choices=["logo", "text"], default="logo",
                   help="logo: shield + 'VATSeal'. text: ligne 'VATSEAL · VATSEAL …' répétée.")
    p.add_argument("--text", default="VATSeal", help="mot de base en mode text (défaut: VATSeal)")
    p.add_argument("--vat", help="TVA demandeur à inclure dans la ligne filigrane (ex: FR88898942255)")
    p.add_argument("--vat-checked", dest="vat_checked",
                   help="TVA du tiers vérifié (ex: BE0417497106)")
    p.add_argument("--vies-date", dest="vies_date", help="date requête VIES (ex: 2026-04-18)")
    p.add_argument("--vies-time", dest="vies_time", help="heure requête VIES (ex: 15:32 → HHMM)")
    p.add_argument("--vies-id", dest="vies_id", help="requester identifier VIES (ex: WAPIAAAAZ2hOGYbO)")
    p.add_argument("--status", help="résultat VIES (VALID / INVALID)")
    args = p.parse_args()

    # Date et heure concaténées dans un seul segment avec "H" séparateur :
    # 2026-04-18 + 15:32 → 20260418H1532 (les tirets/colons sont strippés
    # par _clean côté build()).
    datetime_field = args.vies_date or ""
    if args.vies_time:
        datetime_field = (datetime_field + "H" + args.vies_time) if datetime_field else ("H" + args.vies_time)

    # Ordre figé : DATE+TIME · TVA demandeur · REQ ID · TVA demandé · STATUS
    out = build(args.color, args.opacity, args.angle, args.tile,
                mode=args.mode, text=args.text,
                fields=[datetime_field, args.vat, args.vies_id,
                        args.vat_checked, args.status])
    print(f"OK — {out}")
    print(f"   mode={args.mode}  color={args.color}  opacity={args.opacity}  "
          f"angle={args.angle}°  tile={args.tile}mm")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
