#!/usr/bin/env python3
"""
Pipeline complet de génération PDF/A-2b + validation veraPDF.

Chaîne par défaut (zéro dépendance AGPL, zéro Docker pour le build) :
    1. WeasyPrint 68+ (pdf_variant='pdf/a-2b') : HTML + CSS → PDF (BSD-3)
    2. pikepdf + fontTools : patche hmtx vs /W (fix 6.2.11.5) et écrase
       /Info + XMP avec l'identité VATSeal (MPL-2 + MIT)
    3. veraPDF REST : validation finale contre ISO 19005-2:2011 PDF/A-2b

Chaîne héritage via `--with-gs` (AGPL, gardée pour comparaison seulement) :
    1. WeasyPrint → 2. gs + PDFA_def.ps → 3. qpdf normalise → 4. pikepdf brand
    → 5. veraPDF. Tourne dans le container `vatseal-pdftools`
    (docker-compose.yml), pas nécessaire pour le mode défaut.

Étape veraPDF : service `verapdf` (REST) du compose, up via
`docker compose up -d verapdf` — JVM ~30 s de cold start.

Les PDF intermédiaires sont conservés dans test/output/ avec un préfixe
numérique pour pouvoir inspecter chaque étape.

Usage (depuis src/) :
    python -m test.pdf_build.pipeline              # défaut : WeasyPrint + pikepdf
    python -m test.pdf_build.pipeline --skip-verify
    python -m test.pdf_build.pipeline --with-gs    # chaîne héritage AGPL
"""
import argparse
import subprocess
import sys
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pikepdf
from fontTools.ttLib import TTFont

from .render import render as weasyprint_render
from .verify import summarize, validate, VERAPDF_URL


# Identité injectée dans /Info et XMP à la passe pikepdf. Les valeurs
# doivent matcher PDFA_def.ps (Author/Subject/Creator) pour que les deux
# sources restent cohérentes.
BRAND_PRODUCER = "VATSeal / Opernia SAS"
BRAND_CREATOR = "VATSeal / Opernia SAS"
BRAND_AUTHOR = "VATSeal / Opernia SAS"


HERE = Path(__file__).parent
COMPOSE_DIR = HERE                                # docker-compose.yml est ici
OUTPUT_DIR = HERE.parent / "output"
TEMPLATE = HERE / "templates" / "attestation.html"
ICC_PATH = HERE / "icc" / "sRGB-v4.icc"


# ─────────────────────────────────────────────────────────────────────────
# Passes docker (gs, mutool)
#
# docker-compose.yml monte ../output:/work donc, côté container, les PDF
# dans test/output/ sont accessibles sous /work/<basename>. Le working_dir
# est /work → on peut aussi omettre le préfixe /work/ et utiliser juste
# le basename. Les commandes ci-dessous sont explicites (/work/...) pour
# lever toute ambiguïté.
# ─────────────────────────────────────────────────────────────────────────

def _compose_run(container_cmd: list[str]) -> None:
    """Lance une commande dans le service `pdftools` en container éphémère.

    `docker compose run --rm` crée un container, exécute la commande, le
    supprime (--rm). Aucun daemon n'est maintenu entre les appels — coût
    spawn ~500ms-1s, acceptable pour les 1-2 passes PDF/A par attestation.
    """
    cmd = ["docker", "compose", "run", "--rm", "--no-TTY", "pdftools", *container_cmd]
    subprocess.run(cmd, cwd=COMPOSE_DIR, check=True)


def run_gs_pdfa(src_name: str, dst_name: str) -> None:
    """Passe Ghostscript PDF/A-2b.

    Flags clés :
        -dPDFA=2                      cible PDF/A-2 (levels a/b/u choisis auto)
        -dPDFACompatibilityPolicy=1   échoue si un élément n'est pas convertissable
                                      (plutôt que de sortir un PDF non conforme)
        -sColorConversionStrategy=RGB convertit toutes les couleurs en RGB cohérent
                                      avec l'OutputIntent sRGB posé par gs
        -sDEVICE=pdfwrite             device qui ré-émet un PDF (vs pdfimage, etc.)
        -dCompatibilityLevel=1.7      PDF/A-2 est basé sur PDF 1.7 (ISO 32000-1)

    gs interprète le content stream et ré-émet depuis zéro : c'est ce qui
    corrige les glyph widths inconsistants (finding 6.2.11.5), le /ID
    manquant (6.1.3), le /Metadata Catalog (6.6.2.1), et l'OutputIntent
    absent (6.2.4.3).
    """
    _compose_run([
        "gs",
        "-dPDFA=2",
        "-dPDFACompatibilityPolicy=1",
        "-sColorConversionStrategy=RGB",
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.7",
        "-dNOPAUSE", "-dBATCH", "-dQUIET",
        # SAFER mode (défaut gs 10+) interdit la lecture hors /work. On whitelist
        # explicitement /opt/pdfa/ pour que PDFA_def.ps puisse lire sRGB-v4.icc.
        "--permit-file-read=/opt/pdfa/",
        f"-sOutputFile=/work/{dst_name}",
        # PDFA_def.ps AVANT le PDF source : pose OutputIntent sRGB (fix 6.2.4.3)
        # et métadonnées via pdfmarks. Bundled dans l'image pdftools.
        "/opt/pdfa/PDFA_def.ps",
        f"/work/{src_name}",
    ])


def run_pikepdf_brand(src_path: Path, dst_path: Path) -> None:
    """Réécrit le PDF (pleine révision, pas incrémental) en écrasant les
    métadonnées `/Info` et XMP par l'identité VATSeal.

    Pourquoi cette passe existe :
      - gs ignore le pdfmark `/Producer` et pose systématiquement son propre
        `GPL Ghostscript X.Y.Z`, et écrit un XMP `pdf:Producer=GPL Ghostscript…`
      - pyHanko signe ensuite en incremental update ; le PAdES byte range
        couvre toute la révision 1 → si les octets "GPL Ghostscript" y
        figurent, ils restent **physiquement** dans le PDF final même si
        `/Info/Producer` de la dernière révision dit autre chose (fuite en
        scan binaire, cf. analyse 2026-04-18)

    Solution : faire une réécriture pleine (full rewrite, xref table rebuilt
    from scratch) avec pikepdf AVANT la signature. Après ça la révision 1
    contient "VATSeal / Opernia SAS" partout, et les incrementals pyHanko
    n'ajoutent que leurs propres blobs signature.

    pikepdf embarque libqpdf — zéro nouvelle techno, juste une API Python
    sur le binaire qu'on utilise déjà au stage précédent.
    """
    with pikepdf.open(src_path) as pdf:
        # /Info — utilisé par les viewers legacy (Adobe Reader < DC, etc.)
        pdf.docinfo["/Producer"] = BRAND_PRODUCER
        pdf.docinfo["/Creator"] = BRAND_CREATOR
        pdf.docinfo["/Author"] = BRAND_AUTHOR
        # XMP — source canonique pour les viewers modernes (PDF/A-2 l'exige
        # d'ailleurs, c'est un stream catalog obligatoire). open_metadata()
        # synchronise les dc:creator, xmp:CreatorTool, pdf:Producer quand on
        # les pose via ses clés typées.
        # set_pikepdf_as_editor=False : sinon pikepdf écrase pdf:Producer
        # par sa propre signature « pikepdf X.Y » au save.
        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            meta["pdf:Producer"] = BRAND_PRODUCER
            meta["xmp:CreatorTool"] = BRAND_CREATOR
            meta["dc:creator"] = [BRAND_AUTHOR]
        pdf.save(dst_path)


def _iter_w_array(w_array: pikepdf.Array):
    """Itère un /W PDF selon les deux syntaxes de la spec (ISO 32000-1 §9.7.4.3).

    Forme A  [ cid_first [w1 w2 …] ]          : widths successifs à partir de cid_first
    Forme B  [ cid_first cid_last width ]     : même width pour cid_first..cid_last inclus

    Yield (cid, advance_in_pdf_units).
    """
    items = list(w_array)
    i = 0
    while i < len(items):
        first = int(items[i])
        nxt = items[i + 1]
        if isinstance(nxt, pikepdf.Array):
            for j, w in enumerate(nxt):
                yield first + j, int(w)
            i += 2
        else:
            last = int(nxt)
            width = int(items[i + 2])
            for cid in range(first, last + 1):
                yield cid, width
            i += 3


def _fix_cid_font_widths_inplace(pdf: pikepdf.Pdf) -> int:
    """Patche la table hmtx des TTF CID embeddées pour qu'elles matchent le
    /W du font dictionnary. Corrige veraPDF 6.2.11.5 (WeasyPrint embarque des
    fonts avec hmtx à zéro sauf .notdef, /W correct).

    Retourne le nombre de fonts patchées. Ignore silencieusement les CFF
    (FontFile3) que WeasyPrint n'utilise pas sur notre template.
    """
    patched = 0
    for obj in pdf.objects:
        if not isinstance(obj, pikepdf.Dictionary):
            continue
        if obj.get("/Type") != pikepdf.Name("/Font"):
            continue
        if obj.get("/Subtype") != pikepdf.Name("/Type0"):
            continue

        cidfont = obj["/DescendantFonts"][0]
        fd = cidfont["/FontDescriptor"]
        ff = fd.get("/FontFile2")  # TTF. FontFile3 = CFF, non géré ici.
        if ff is None:
            continue
        w_array = cidfont.get("/W")
        if w_array is None:
            continue

        # CIDToGIDMap : /Identity (typique WeasyPrint) ou stream de paires big-endian
        cmap = cidfont.get("/CIDToGIDMap")
        if cmap is None or cmap == pikepdf.Name("/Identity"):
            cid_to_gid = lambda c: c  # noqa: E731
        else:
            raw = bytes(cmap.read_bytes())
            cid_to_gid = lambda c, r=raw: int.from_bytes(r[c * 2:c * 2 + 2], "big") if c * 2 + 2 <= len(r) else 0

        tt = TTFont(BytesIO(bytes(ff.read_bytes())))
        units = tt["head"].unitsPerEm
        hmtx = tt["hmtx"].metrics
        glyph_order = tt.getGlyphOrder()

        for cid, width in _iter_w_array(w_array):
            gid = cid_to_gid(cid)
            if gid == 0 or gid >= len(glyph_order):
                continue  # .notdef (déjà bon) ou hors subset
            gname = glyph_order[gid]
            advance = width if units == 1000 else round(width * units / 1000)
            _, lsb = hmtx.get(gname, (0, 0))
            hmtx[gname] = (advance, lsb)

        out = BytesIO()
        tt.save(out)
        ff.write(out.getvalue())
        patched += 1
    return patched


def _strip_link_annots_inplace(pdf: pikepdf.Pdf) -> int:
    """Retire toutes les /Link annotations de toutes les pages.

    Rationale (Adobe AIC) : après signature, Adobe Reader classe les /Link
    comme "commentaires" (code 1002 « le commentaire ou le champ de formulaire
    peut changer ») et leurs actions /A /URI comme "actions masquées" (code
    1008 « Type d'action désactivé : URI »). Ces deux codes apparaissent dans
    le Rapport sur l'intégrité de l'aspect quand l'utilisateur clique
    « Afficher cette version » sur un PDF signé — sans invalider la signature,
    mais en alarmant le lecteur final. Les retirer avant signature fait
    tomber les deux warnings. L'URL reste lisible (texte visible) et le QR
    reste scannable — seule la cliquabilité disparaît.

    Cf. test/pdf_build/aic_isolate.py pour la campagne d'isolation qui a
    confirmé empiriquement cette cause (avril 2026).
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


def run_pikepdf_finalize(src_path: Path, dst_path: Path) -> None:
    """Passe pikepdf unique pour les pipelines WeasyPrint direct :
      1. Patche hmtx des TTF CID pour aligner avec /W (fix 6.2.11.5)
      2. Retire les /Link annotations (fix Adobe AIC 1002 + 1008)
      3. Écrase /Info + XMP avec l'identité VATSeal (brand + orphan guard)

    Le full rewrite pikepdf au save garantit un xref reconstruit, donc pas
    d'orphelins pouvant fuiter "WeasyPrint" ou une ancienne version en scan
    binaire sous la signature PAdES posée ensuite par pyHanko.
    """
    with pikepdf.open(src_path) as pdf:
        patched = _fix_cid_font_widths_inplace(pdf)
        stripped = _strip_link_annots_inplace(pdf)
        pdf.docinfo["/Producer"] = BRAND_PRODUCER
        pdf.docinfo["/Creator"] = BRAND_CREATOR
        pdf.docinfo["/Author"] = BRAND_AUTHOR
        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            meta["pdf:Producer"] = BRAND_PRODUCER
            meta["xmp:CreatorTool"] = BRAND_CREATOR
            meta["dc:creator"] = [BRAND_AUTHOR]
        pdf.save(dst_path)
    print(f"            fonts patchées : {patched}, /Link retirées : {stripped}")


def run_pikepdf_pdfa_fixups(src_path: Path, dst_path: Path) -> None:
    """Passe expérimentale : tente de rendre une sortie WeasyPrint directement
    conforme PDF/A-2b, **sans Ghostscript**.

    Corrige :
      - 6.2.4.3 : embed ICC sRGB-v4 + OutputIntent /GTS_PDFA1 sur le Catalog
      - 6.6.2.1 : /Metadata stream avec markers pdfaid:part=2 / conformance=B
      - 6.1.3   : /ID trailer (libqpdf le pose tout seul au save)

    Ne corrige PAS :
      - 6.2.11.5 (glyph widths incohérents entre /W font dict et hmtx embed)
        → nécessite de ré-interpréter le content stream + re-subset les fonts
        via fonttools, ce que gs fait nativement et pikepdf ne fait pas.

    Utilisé par `pipeline(use_gs=False)` pour mesurer l'écart vs la chaîne
    complète. En l'état, le PDF produit reste non-conforme sur 6.2.11.5.
    """
    with pikepdf.open(src_path) as pdf:
        # /Info + XMP brand (pareil que run_pikepdf_brand)
        pdf.docinfo["/Producer"] = BRAND_PRODUCER
        pdf.docinfo["/Creator"] = BRAND_CREATOR
        pdf.docinfo["/Author"] = BRAND_AUTHOR
        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            meta["pdf:Producer"] = BRAND_PRODUCER
            meta["xmp:CreatorTool"] = BRAND_CREATOR
            meta["dc:creator"] = [BRAND_AUTHOR]
            meta["pdfaid:part"] = "2"
            meta["pdfaid:conformance"] = "B"

        # OutputIntent sRGB — seulement si absent (WeasyPrint peut déjà en
        # poser un, mais on a vu en test qu'il manque sur notre sortie).
        if "/OutputIntents" not in pdf.Root:
            icc_data = ICC_PATH.read_bytes()
            icc_stream = pdf.make_stream(
                icc_data,
                pikepdf.Dictionary(
                    N=3,
                    Alternate=pikepdf.Name.DeviceRGB,
                ),
            )
            output_intent = pdf.make_indirect(pikepdf.Dictionary(
                Type=pikepdf.Name.OutputIntent,
                S=pikepdf.Name("/GTS_PDFA1"),
                DestOutputProfile=icc_stream,
                OutputConditionIdentifier="sRGB",
                Info="sRGB IEC61966-2.1",
            ))
            pdf.Root.OutputIntents = pikepdf.Array([output_intent])

        pdf.save(dst_path)


def run_qpdf_normalize(src_name: str, dst_name: str) -> None:
    """Passe qpdf — normalise les streams pour éliminer les `/Length N 0 R`
    (longueurs en référence indirecte) que gs laisse sur les content streams
    de page et les ObjStm. veraPDF les tolère (0 finding) mais log des
    WARNINGs « Stream length has wrong value or is missing » à chaque parse.

    qpdf, en ré-émettant, pose toujours `/Length <int>` direct. On conserve
    les ObjStm (autorisés PDF/A-2) via `--object-streams=preserve` pour
    éviter un diff inutile avec la sortie gs.
    """
    _compose_run([
        "qpdf",
        "--object-streams=preserve",
        "--stream-data=preserve",
        # PDF/A exige un EOL avant `endstream` (clause 6.1.7.1 test 2). qpdf
        # élide ce saut de ligne par défaut, on le ré-injecte explicitement.
        "--newline-before-endstream",
        f"/work/{src_name}",
        f"/work/{dst_name}",
    ])


def run_mutool_pdfa(src_name: str, dst_name: str) -> None:
    """Passe mutool — canonicalisation + garbage collect.

    Options `-O` :
        compress   recompresse les streams en FlateDecode propre
        garbage=3  supprime les objets orphelins et dédoublonne
        pdfa       applique les contraintes structurelles PDF/A restantes
                   (packet XMP, /MarkInfo, /Lang)

    Mutool ne ré-interprète pas le content stream — il ne refera pas le
    travail de gs sur les fonts. C'est une passe complémentaire qui
    nettoie la structure sans toucher au rendu.
    """
    _compose_run([
        "mutool", "convert",
        "-O", "compress,garbage=3,pdfa",
        "-o", f"/work/{dst_name}",
        f"/work/{src_name}",
    ])


# ─────────────────────────────────────────────────────────────────────────
# Orchestration
# ─────────────────────────────────────────────────────────────────────────

def pipeline(skip_verify: bool = False, with_mutool: bool = False, use_gs: bool = False) -> Path:
    """Exécute le pipeline et renvoie le chemin du PDF final.

    Étapes par défaut : WeasyPrint → gs → qpdf → veraPDF. mutool est
    **désactivé** par défaut car dans notre cas il introduit des régressions
    PDF/A (CIDToGIDMap stripped, /ID et /Metadata perdus) alors que la
    sortie gs + qpdf passe veraPDF à 0 finding et 0 warning.
    Activer mutool via `with_mutool=True` uniquement pour expérimenter.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")

    weasy_pdf = OUTPUT_DIR / f"{prefix}_01_weasyprint.pdf"

    if use_gs:
        gs_pdf    = OUTPUT_DIR / f"{prefix}_02_gs.pdf"
        qpdf_pdf  = OUTPUT_DIR / f"{prefix}_03_qpdf.pdf"
        brand_pdf = OUTPUT_DIR / f"{prefix}_04_brand.pdf"
        steps = 5 + (1 if with_mutool else 0)

        print(f"[1/{steps}] WeasyPrint → {weasy_pdf.name}")
        weasyprint_render(TEMPLATE, weasy_pdf)

        print(f"[2/{steps}] gs PDF/A-2b → {gs_pdf.name}")
        run_gs_pdfa(weasy_pdf.name, gs_pdf.name)

        # qpdf : /Length direct, EOL avant endstream (cf. docstring).
        print(f"[3/{steps}] qpdf normalise → {qpdf_pdf.name}")
        run_qpdf_normalize(gs_pdf.name, qpdf_pdf.name)

        # pikepdf : écrase /Info et XMP en full rewrite pour que la révision
        # signée ensuite par pyHanko ne contienne plus les bytes
        # "GPL Ghostscript" en orphelins (fuite en scan binaire sinon).
        print(f"[4/{steps}] pikepdf brand   → {brand_pdf.name}")
        run_pikepdf_brand(qpdf_pdf, brand_pdf)
        final_pdf = brand_pdf

        if with_mutool:
            mu_pdf = OUTPUT_DIR / f"{prefix}_05_mutool.pdf"
            print(f"[5/{steps}] mutool canonicalise → {mu_pdf.name}")
            run_mutool_pdfa(brand_pdf.name, mu_pdf.name)
            final_pdf = mu_pdf
    else:
        # Pipeline sans dépendance AGPL : WeasyPrint (mode PDF/A-2b natif
        # pose OutputIntent + /Metadata + /ID + /Length direct) + pikepdf
        # (fix hmtx via fontTools pour 6.2.11.5 + brand /Info/XMP).
        # Zéro gs, zéro qpdf, zéro Docker.
        final_path = OUTPUT_DIR / f"{prefix}_02_final.pdf"
        steps = 3

        print(f"[1/{steps}] WeasyPrint PDF/A → {weasy_pdf.name}")
        weasyprint_render(TEMPLATE, weasy_pdf)

        print(f"[2/{steps}] pikepdf finalize → {final_path.name}")
        run_pikepdf_finalize(weasy_pdf, final_path)
        final_pdf = final_path

    size_kb = final_pdf.stat().st_size / 1024
    print(f"\nPDF final : {final_pdf} ({size_kb:.1f} KB)")

    # 4. veraPDF
    if skip_verify:
        print(f"[{steps}/{steps}] validation veraPDF : skipped (--skip-verify)")
        return final_pdf

    print(f"[{steps}/{steps}] validation veraPDF (profile 2b)")
    report = validate(final_pdf, "2b", VERAPDF_URL)
    print()
    summarize(report)
    return final_pdf


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument(
        "--skip-verify", action="store_true",
        help="saute la passe veraPDF (utile si le service n'est pas up)",
    )
    parser.add_argument(
        "--with-mutool", action="store_true",
        help="ajoute la passe mutool après gs. Désactivé par défaut car "
             "introduit des régressions PDF/A sur notre cas (cf. docstring).",
    )
    parser.add_argument(
        "--with-gs", action="store_true",
        help="utilise l'ancienne chaîne gs + qpdf (AGPL). Défaut : off, le "
             "pipeline WeasyPrint + pikepdf/fontTools donne le même 0 finding.",
    )
    args = parser.parse_args()
    try:
        pipeline(
            skip_verify=args.skip_verify,
            with_mutool=args.with_mutool,
            use_gs=args.with_gs,
        )
    except subprocess.CalledProcessError as e:
        print(f"\nerreur : commande docker a échoué ({e.cmd[:3]}...)", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
