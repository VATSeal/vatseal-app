#!/usr/bin/env python3
"""
Isolation des déclencheurs Adobe AIC (Appearance Integrity Check).

Adobe Reader lance un « Rapport sur l'intégrité de l'aspect » quand on clique
« Afficher cette version » sur un PDF signé. Il peut remonter des codes
informatifs qui n'invalident PAS la signature cryptographique mais alarment
l'utilisateur final :

    4000  — « Contenu PDF non reconnu »
    1002  — « Le commentaire ou le champ de formulaire peut changer »
    1008  — « Type d'action désactivé : URI » / comportement masqué

Ce script génère des variantes d'un PDF de baseline (post-pikepdf, pré-TSA)
en retirant des features suspectées, pour identifier empiriquement laquelle
déclenche chaque code.

Note : /Extensions /ESIC et /AcroForm /DSS sont ajoutés PAR pyHanko pendant
la signature, pas présents dans la baseline. On ne peut pas les tester en
stripping pré-signature — il faudrait un test post-signature qui casserait
la signature. On les note "hors périmètre" et on se concentre sur les
artefacts WeasyPrint.

Utilisation : chaque variante est **non signée**, à horodater ensuite via
`tsa_prototype.py timestamp` puis à ouvrir dans Adobe Reader (panneau
Signatures → « Cliquer pour afficher cette version » → rapport d'intégrité).

Usage (depuis src/) :
    python -m test.pdf_build.aic_isolate <baseline.pdf> [--outdir <dir>]

Puis :
    for v in <dir>/*.pdf; do
        python -m test.tsa.tsa_prototype timestamp "$v" --tsa sectigo-q
    done
"""
import argparse
import sys
from pathlib import Path

import pikepdf


# ─────────────────────────────────────────────────────────────────────────────
# Opérations de stripping (sur baseline pré-signature)
# ─────────────────────────────────────────────────────────────────────────────

def strip_link_annots(pdf: pikepdf.Pdf) -> int:
    """Retire toutes les /Link annotations de toutes les pages.

    Hypothèse : Adobe AIC classe les /Link comme "commentaires" (1002) et
    leurs /A /URI comme "actions masquées" (1008). Les retirer doit faire
    tomber les deux codes. Le texte reste visible dans la page (juste plus
    cliquable).
    """
    removed = 0
    for page in pdf.pages:
        annots = page.get("/Annots")
        if annots is None:
            continue
        kept = []
        for a in annots:
            subtype = a.get("/Subtype") if hasattr(a, "get") else None
            if str(subtype) == "/Link":
                removed += 1
                continue
            kept.append(a)
        if kept:
            page["/Annots"] = pikepdf.Array(kept)
        else:
            del page["/Annots"]
    return removed


def strip_outlines(pdf: pikepdf.Pdf) -> bool:
    """Retire /Outlines (bookmarks générés par WeasyPrint depuis h1/h2).
    Hypothèse 4000 : structure d'outlines non re-parsable par l'AIC."""
    touched = False
    if "/Outlines" in pdf.Root:
        del pdf.Root["/Outlines"]
        touched = True
    # /PageMode /UseOutlines perd son sens sans /Outlines
    if pdf.Root.get("/PageMode") == pikepdf.Name("/UseOutlines"):
        del pdf.Root["/PageMode"]
        touched = True
    return touched


def strip_pattern_shading(pdf: pikepdf.Pdf) -> tuple[int, int]:
    """Retire /Pattern et /Shading des resources de chaque page.
    Hypothèse 4000 : gradients SVG que l'AIC ne sait pas re-rendre.

    ATTENTION : casse visuellement le rendu (logo/QR sans remplissage).
    Purement diagnostique — ne pas utiliser en prod.
    """
    patterns = shadings = 0
    for page in pdf.pages:
        res = page.get("/Resources")
        if res is None:
            continue
        if "/Pattern" in res:
            patterns += len(res["/Pattern"])
            del res["/Pattern"]
        if "/Shading" in res:
            shadings += len(res["/Shading"])
            del res["/Shading"]
    return patterns, shadings


# ─────────────────────────────────────────────────────────────────────────────
# Générateur de variantes
# ─────────────────────────────────────────────────────────────────────────────

VARIANTS = [
    {
        "id": "v0_baseline",
        "desc": "baseline inchangée (référence des 3 codes)",
        "strip": lambda pdf: "aucun strip",
    },
    {
        "id": "v1_no_links",
        "desc": "strip /Link — cible 1002 + 1008",
        "strip": lambda pdf: f"{strip_link_annots(pdf)} /Link retirées",
    },
    {
        "id": "v2_no_outlines",
        "desc": "strip /Outlines — cible 4000 (hypothèse outlines)",
        "strip": lambda pdf: f"/Outlines={'supprimé' if strip_outlines(pdf) else 'absent'}",
    },
    {
        "id": "v3_no_links_no_outlines",
        "desc": "v1 ∪ v2 — si 4000 et 1002/1008 disparaissent, combo identifié",
        "strip": lambda pdf: (
            f"{strip_link_annots(pdf)} /Link, "
            f"/Outlines={'supprimé' if strip_outlines(pdf) else 'absent'}"
        ),
    },
    {
        "id": "v4_no_pattern_shading",
        "desc": "DIAG (visuel cassé) — cible 4000 via Pattern/Shading",
        "strip": lambda pdf: (
            f"{strip_link_annots(pdf)} /Link, "
            f"Pattern/Shading retirés : {strip_pattern_shading(pdf)}"
        ),
    },
]


def generate_variants(baseline: Path, outdir: Path) -> list[Path]:
    """Pour chaque variante, copie baseline → applique les strips → sauve."""
    outdir.mkdir(parents=True, exist_ok=True)
    produced = []
    for v in VARIANTS:
        dst = outdir / f"{v['id']}.pdf"
        with pikepdf.open(baseline) as pdf:
            summary = v["strip"](pdf)
            pdf.save(dst)
        size_kb = dst.stat().st_size / 1024
        print(f"  {v['id']:30s} {size_kb:6.1f} KB — {v['desc']}")
        print(f"  {'':30s}        strip : {summary}")
        produced.append(dst)
    return produced


def main() -> int:
    """Point d'entrée CLI : génère les variantes AIC pour diagnostic Adobe."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("baseline", help="PDF baseline (sortie pikepdf finalize, pré-TSA)")
    parser.add_argument(
        "--outdir",
        default=None,
        help="dossier de sortie (défaut: <baseline_parent>/aic_variants/)",
    )
    args = parser.parse_args()

    src = Path(args.baseline).resolve()
    if not src.is_file():
        print(f"erreur : {src} introuvable", file=sys.stderr)
        return 2

    outdir = Path(args.outdir).resolve() if args.outdir else src.parent / "aic_variants"

    print(f"baseline : {src.name}")
    print(f"outdir   : {outdir}")
    print()
    print("Génération des variantes :")
    produced = generate_variants(src, outdir)

    print()
    print(f"{len(produced)} variantes produites.")
    print()
    print("Étape suivante (depuis src/) :")
    print(f"  for v in {outdir.name}/*.pdf; do")
    print("      python -m test.tsa.tsa_prototype timestamp \"$v\" --tsa sectigo-q")
    print("  done")
    print()
    print("Puis ouvrir chaque PDF signé dans Adobe Reader et noter les codes")
    print("AIC remontés (panneau Signatures → « Afficher cette version »).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
