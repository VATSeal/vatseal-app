"""
Utilitaires pour le prototype VATSeal de timestamping RFC 3161.

Ce module regroupe la plomberie PDF bas niveau et les constantes de charte
graphique. Il ne contient aucune logique de workflow — il répond à des
questions ponctuelles :

    - "quelle URL pour cet alias TSA ?" → resolve_tsa()
    - "quelles coordonnées pour un cartouche en bas à droite ?" → bottom_right_box()
    - "comment bâtir un XObject VATSeal ?" → build_vatseal_appearance()

La séquence de timestamping (ouvrir le PDF, rendre le visuel, appeler la TSA,
écrire le résultat) reste côté tsa_prototype.py.
"""
from datetime import datetime
from pathlib import Path
from typing import Tuple
from urllib.parse import urlparse

from asn1crypto import pem as asn1_pem
from asn1crypto import x509 as asn1_x509
from asn1crypto.core import Any, ObjectIdentifier, Sequence, SequenceOf

from pyhanko.pdf_utils.content import AnnotAppearances
from pyhanko.pdf_utils.font.opentype import GlyphAccumulatorFactory
from pyhanko.pdf_utils.generic import (
    ArrayObject,
    DictionaryObject,
    IndirectObject,
    NameObject,
    NumberObject,
    StreamObject,
)
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign.fields import SigFieldSpec, append_signature_field
from pyhanko.sign.timestamps import HTTPTimeStamper


# ─────────────────────────────────────────────────────────────────────────────
# Constantes — charte graphique et ressources
# ─────────────────────────────────────────────────────────────────────────────

FONTS_DIR = Path(__file__).parent.parent / "pdf_build" / "fonts" / "Space-Grotesk"
FONT_REGULAR_PATH = str(FONTS_DIR / "space-grotesk.ttf")
FONT_BOLD_PATH = str(FONTS_DIR / "space-grotesk-bold.ttf")

# Répertoire où déposer les certificats racines des TSA dont on veut faire LTV.
# Format PEM (.pem) ou DER binaire (.cer/.crt) accepté.
TRUST_ROOTS_DIR = Path(__file__).parent.parent / "certs"

BRAND_BG_HEX = "#0A172C"     # navy foncé, fond du cartouche
BRAND_GREEN_HEX = "#22C27A"  # fresh green, accent sur « Seal » et logo
BRAND_SHIELD_HEX = "#0F2D6E" # navy clair, fond du logo bouclier


# ─────────────────────────────────────────────────────────────────────────────
# Annuaire TSA
#
# URLs extraites du gist public Manouchehri (List of RFC 3161 TSA servers).
# Catégorisation pour guider le choix :
#   - Adobe Trust List : reconnues par Adobe Reader via AATL
#   - EU Trust List    : qualifiées eIDAS (opposables juridiquement)
#   - Untrusted        : gratuites, pratiques pour tester sans compte
# ─────────────────────────────────────────────────────────────────────────────

TSAS = {
    # Adobe Trust List
    "digicert":   "http://timestamp.digicert.com",
    "sectigo":    "http://timestamp.sectigo.com",
    "entrust":    "http://timestamp.entrust.net",
    "identrust":  "http://timestamp.identrust.com",
    "ssl.com":    "http://ts.ssl.com",
    "swisssign":  "http://tsa.swisssign.net",
    "globalsign": "http://timestamp.globalsign.com/advanced",
    "comodo":     "http://timestamp.comodoca.com",
    # EU Trust List (qualifiées eIDAS)
    "belgium":    "http://tsa.belgium.be/connect",
    "sectigo-q":  "http://timestamp.sectigo.com/qualified",
    "accv":       "http://tss.accv.es:8318/tsa",
    "quovadis":   "http://ts.quovadisglobal.com/eu",
    "baltstamp":  "http://tsa2.baltstamp.lt",
    "aped":       "https://timestamp.aped.gov.gr/qtss",
    "cartao-pt":  "http://ts.cartaodecidadao.pt/tsa/server",
    "izenpe":     "http://tsa.izenpe.com",
    # Gratuites / untrusted — pour tests
    "freetsa":    "https://freetsa.org/tsr",
    "certum":     "http://time.certum.pl",
    "dfn":        "http://zeitstempel.dfn.de",
    "apple":      "http://timestamp.apple.com/ts01",
}


def resolve_tsa(value: str) -> str:
    """Résout un alias TSA en URL complète. Si `value` n'est pas un alias connu,
    il est retourné tel quel — ce qui permet de passer une URL brute au CLI."""
    return TSAS.get(value, value)


def make_http_timestamper(url: str, timeout: int = 30) -> HTTPTimeStamper:
    """Construit un HTTPTimeStamper avec détection automatique du schéma
    (pyHanko exige `https=True` explicitement pour une URL HTTPS)."""
    use_https = urlparse(url).scheme == "https"
    return HTTPTimeStamper(url, https=use_https, timeout=timeout)


# ─────────────────────────────────────────────────────────────────────────────
# Analyse eIDAS des certificats X.509
#
# Un certificat X.509 contient des "extensions" (RFC 5280 §4.2), chacune
# identifiée par un OID (Object Identifier). Pour savoir si un cert est
# "qualifié" au sens eIDAS, il faut inspecter deux extensions :
#
#   1. extKeyUsage (OID 2.5.29.37) — à quoi sert la clé. Contient une liste
#      d'OIDs "KeyPurposeId" (ex. TLS serveur, signature de code, TSA…).
#
#   2. qcStatements (OID 1.3.6.1.5.5.7.1.3, défini RFC 3739) — déclarations
#      eIDAS. Contient une SEQUENCE de QCStatement, chacun identifié par un
#      OID qui code une propriété (qualifié ? QSCD ? type ? …).
#
# Les OIDs 0.4.0.1862.x viennent d'ETSI EN 319 412-5 (qui normalise ces
# QcStatements pour eIDAS). Les sous-types de QcType (6.1, 6.2, 6.3)
# discriminent l'usage réglementaire du certificat qualifié.
# ─────────────────────────────────────────────────────────────────────────────

class _QCStatement(Sequence):
    """Un QCStatement = (statement_id, statement_info?) — RFC 3739."""
    _fields = [
        ("statement_id", ObjectIdentifier),
        ("statement_info", Any, {"optional": True}),
    ]


class _QCStatementsSeq(SequenceOf):
    """Contenu de l'extension qcStatements : SEQUENCE OF QCStatement."""
    _child_spec = _QCStatement


# OIDs des extensions X.509 qu'on inspecte
_OID_EXT_KEY_USAGE = "2.5.29.37"       # extKeyUsage (RFC 5280 §4.2.1.12)
_OID_QC_STATEMENTS = "1.3.6.1.5.5.7.1.3"  # qcStatements (RFC 3739 §3.2.6)

# KeyPurposeId "id-kp-timeStamping" (RFC 5280 §4.2.1.12) — identifie un cert TSU
# (Time-Stamping Unit) : sa clé privée ne sert qu'à signer des tokens TSA RFC 3161.
_OID_EKU_TIMESTAMPING = "1.3.6.1.5.5.7.3.8"

# QcStatements eIDAS (ETSI EN 319 412-5)
_OID_QC_COMPLIANCE = "0.4.0.1862.1.1"  # esi4-qcStatement-1 : "certificat qualifié eIDAS"
_OID_QC_SSCD = "0.4.0.1862.1.4"        # esi4-qcStatement-4 : clé privée sur QSCD
                                       # (Qualified Signature Creation Device —
                                       # carte à puce, HSM qualifié, etc.)
_OID_QC_TYPE = "0.4.0.1862.1.6"        # esi4-qcStatement-6 : précise le type
                                       # réglementaire du cert qualifié, via un
                                       # sous-OID (esign / eseal / web).

# Sous-OIDs de QcType (ETSI EN 319 412-5 §4.2.3) — nature de l'usage eIDAS.
#   esign : signature électronique qualifiée (art. 3.12 eIDAS) — personne physique
#   eseal : cachet électronique qualifié   (art. 3.27 eIDAS) — personne morale
#   web   : authentification de site web   (art. 3.38 eIDAS) — QWAC
_QC_TYPE_MAP = {
    "0.4.0.1862.1.6.1": "esign",
    "0.4.0.1862.1.6.2": "eseal",
    "0.4.0.1862.1.6.3": "web",
}


def _has_timestamping_eku(ext_value) -> bool:
    """True si l'extension extKeyUsage contient id-kp-timeStamping."""
    try:
        return any(ku.dotted == _OID_EKU_TIMESTAMPING for ku in ext_value.parsed)
    except Exception:
        return False


def _parse_qc_type(statement_info) -> str | None:
    """QcType : sous-séquence d'OIDs ; renvoie le premier libellé connu ou None."""
    try:
        sub = SequenceOf.load(statement_info.contents, spec=ObjectIdentifier)
    except Exception:
        return None
    for sub_oid in sub:
        if sub_oid.dotted in _QC_TYPE_MAP:
            return _QC_TYPE_MAP[sub_oid.dotted]
    return None


def _apply_qc_statement(stmt, out: dict) -> None:
    """Met à jour `out` avec les drapeaux eIDAS portés par un QCStatement."""
    s_oid = stmt["statement_id"].dotted
    out["oids"].append(s_oid)
    if s_oid == _OID_QC_COMPLIANCE:
        out["qualified"] = True
    elif s_oid == _OID_QC_SSCD:
        out["on_qscd"] = True
    elif s_oid == _OID_QC_TYPE:
        qc_type = _parse_qc_type(stmt["statement_info"])
        if qc_type is not None:
            out["qc_type"] = qc_type


def qc_status(cert) -> dict:
    """Extrait les indicateurs eIDAS du cert (extension QCStatements + EKU).

    Retour :
        {
            "qualified"  : True si QcCompliance (0.4.0.1862.1.1) présent
                           → cert qualifié au sens eIDAS / Regulation 910/2014,
            "on_qscd"    : True si QcSSCD (0.4.0.1862.1.4) → clé hébergée sur
                           un dispositif sécurisé qualifié,
            "qc_type"    : 'esign' / 'eseal' / 'web' si QcType (0.4.0.1862.1.6)
                           avec un sous-OID, sinon None,
            "is_tsa"     : True si EKU id-kp-timeStamping (1.3.6.1.5.5.7.3.8).
                           Un cert TSU ne porte généralement PAS QcCompliance :
                           la qualification d'un timestamp eIDAS se constate
                           via la publication EUTL du TSP (art. 42), pas via
                           QcStatements sur le TSU. Voir ETSI EN 319 422.
            "oids"       : liste brute des statementId trouvés (debug/diag).
        }
    Si l'extension QCStatements est absente, retourne {"qualified": False, ...}.
    """
    out = {
        "qualified": False, "on_qscd": False, "qc_type": None,
        "is_tsa": False, "oids": [],
    }
    for ext in cert["tbs_certificate"]["extensions"]:
        oid = ext["extn_id"].dotted
        if oid == _OID_EXT_KEY_USAGE:
            if _has_timestamping_eku(ext["extn_value"]):
                out["is_tsa"] = True
            continue
        if oid != _OID_QC_STATEMENTS:
            continue
        try:
            statements = _QCStatementsSeq.load(ext["extn_value"].native)
        except Exception:
            continue
        for stmt in statements:
            _apply_qc_statement(stmt, out)
    return out


def load_trust_roots(certs_dir: Path = TRUST_ROOTS_DIR) -> list:
    """Charge tous les certificats racines trouvés dans `certs_dir`.

    Chaque fichier peut être PEM (`.pem`, `.crt` ASCII) ou DER (`.cer`, `.crt`
    binaire). Nécessaire pour activer LTV : pyHanko refuse d'embarquer la
    revinfo si la chaîne ne remonte pas jusqu'à un trust anchor explicite.

    Retourne une liste vide si le dossier n'existe pas ou est vide — le code
    appelant peut alors tomber en mode non-LTV ou avertir l'utilisateur.
    """
    if not certs_dir.is_dir():
        return []
    roots = []
    for path in sorted(certs_dir.iterdir()):
        if path.suffix.lower() not in (".pem", ".crt", ".cer"):
            continue
        data = path.read_bytes()
        if asn1_pem.detect(data):
            _, _, der = asn1_pem.unarmor(data)
        else:
            der = data
        roots.append(asn1_x509.Certificate.load(der))
    return roots


# ─────────────────────────────────────────────────────────────────────────────
# Géométrie & couleurs
# ─────────────────────────────────────────────────────────────────────────────

def hex_to_rgb(hex_str: str) -> Tuple[float, float, float]:
    """Convertit '#RRGGBB' en triplet (r, g, b) de floats dans [0, 1]
    (format attendu par les opérateurs PDF `rg` / `RG`)."""
    h = hex_str.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def bottom_left_box(
    box_w: float = 300,
    box_h: float = 60,
    margin_left: float = 20,
    margin_bottom: float = 20,
) -> Tuple[float, float, float, float]:
    """Coordonnées (x1, y1, x2, y2) d'un cartouche placé en bas à gauche de la
    page 1, en points PDF (1/72 inch, origine = coin bas-gauche de la page).

    `margin_bottom` distinct de `margin_left` pour pouvoir remonter le
    cartouche au-dessus d'un footer HTML sans le décoller du bord gauche.
    """
    return (margin_left, margin_bottom, margin_left + box_w, margin_bottom + box_h)


def vatseal_logo_ops(x: float, y: float, scale: float = 1.0) -> bytes:
    """Ops PDF du logo VATSeal (bouclier + checkmark), position (x, y) = coin
    bas-gauche de la bounding box, dimensions natives 28×36 pt avant scale.

    Chemins transcrits 1:1 depuis img/vatseal-logo.svg. On empile un `cm` pour
    inverser l'axe Y (SVG descend, PDF monte) : à l'intérieur du q/Q, on peut
    dessiner avec les coordonnées SVG d'origine sans réécrire chaque point.
    """
    shield = hex_to_rgb(BRAND_SHIELD_HEX)
    green = hex_to_rgb(BRAND_GREEN_HEX)
    # cm : scale_x=scale, scale_y=-scale, translate=(x, y + 36*scale)
    # Le +36 compense le flip pour que svg(0,0) atterrisse en haut de la bbox PDF.
    ty = y + 36 * scale
    return (
        f"q {scale:.3f} 0 0 {-scale:.3f} {x:.2f} {ty:.2f} cm "
        # Bouclier : fill navy, stroke green, width 1.5
        f"{shield[0]:.3f} {shield[1]:.3f} {shield[2]:.3f} rg "
        f"{green[0]:.3f} {green[1]:.3f} {green[2]:.3f} RG 1.5 w "
        "14 2 m 26 6.5 l "
        "26.6 6.8 27 7.3 27 8 c "
        "27 21 l "
        "27 25 24.5 28.5 21 30.5 c "
        "14 34 l 7 30.5 l "
        "3.5 28.5 1 25 1 21 c "
        "1 8 l "
        "1 7.3 1.4 6.8 2 6.5 c "
        "14 2 l h B "
        # Checkmark : stroke green, width 2.5, joints/bouts arrondis
        "2.5 w 1 J 1 j "
        "8 18 m 12 22 l 20 14 l S "
        "Q "
    ).encode()


def rounded_rect_ops(x: float, y: float, w: float, h: float, r: float) -> bytes:
    """Ops PDF d'un rectangle à coins arrondis, sous forme de chemin fermé.

    Chaque quart de cercle est approximé par une cubique de Bezier avec
    c = r * 0.5523 (constante classique pour approximer un cercle avec 4 Bezier).
    Ne pose ni `f` ni `S` — à l'appelant de choisir fill / stroke.
    """
    c = r * 0.5523
    return (
        f"{x + r:.2f} {y:.2f} m "
        f"{x + w - r:.2f} {y:.2f} l "
        f"{x + w - r + c:.2f} {y:.2f} {x + w:.2f} {y + r - c:.2f} {x + w:.2f} {y + r:.2f} c "
        f"{x + w:.2f} {y + h - r:.2f} l "
        f"{x + w:.2f} {y + h - r + c:.2f} {x + w - r + c:.2f} {y + h:.2f} {x + w - r:.2f} {y + h:.2f} c "
        f"{x + r:.2f} {y + h:.2f} l "
        f"{x + r - c:.2f} {y + h:.2f} {x:.2f} {y + h - r + c:.2f} {x:.2f} {y + h - r:.2f} c "
        f"{x:.2f} {y + r:.2f} l "
        f"{x:.2f} {y + r - c:.2f} {x + r - c:.2f} {y:.2f} {x + r:.2f} {y:.2f} c h"
    ).encode()


# ─────────────────────────────────────────────────────────────────────────────
# Champs de signature & apparences
# ─────────────────────────────────────────────────────────────────────────────

def append_visible_timestamp_field(
    writer: IncrementalPdfFileWriter,
    field_name: str,
    box: Tuple[float, float, float, float],
) -> None:
    """Ajoute un champ de signature visible (widget positionné) sur la 1re page."""
    append_signature_field(
        writer, SigFieldSpec(sig_field_name=field_name, on_page=0, box=box)
    )


def attach_appearance_to_field(
    writer: IncrementalPdfFileWriter,
    field_name: str,
    xobj_ref: IndirectObject,
) -> None:
    """Attache un XObject d'apparence au widget du champ de signature nommé.

    Adobe rendra ce XObject à l'écran et lors du clic ouvrira la popup de
    validation standard de la signature PAdES.
    """
    for field in writer.root["/AcroForm"]["/Fields"]:
        widget = field.get_object()
        if widget.get("/T") == field_name:
            widget[NameObject("/AP")] = AnnotAppearances(normal=xobj_ref).as_pdf_object()
            return
    raise ValueError(f"champ de signature '{field_name}' introuvable dans /AcroForm/Fields")


def build_vatseal_appearance(
    writer: IncrementalPdfFileWriter,
    box_w: float,
    box_h: float,
    tsa_name: str,
) -> IndirectObject:
    """Bâtit un Form XObject respectant la charte VATSeal.

    Contenu rendu :
        - Fond navy (#0A172C) avec coins arrondis 6pt
        - Logo VATSeal (bouclier + checkmark) dessiné vectoriel à gauche
        - Titre bold « Horodaté par VAT » blanc + « Seal » vert (#22C27A)
        - Sous-titre régulier blanc : « via <tsa_name> »
        - Sous-titre régulier blanc : date client au format dd/mm/YYYY à HH:MM <TZ>

    Note : la date affichée est l'heure locale du client au moment du rendu
    (avec son offset timezone, ex. « CEST » ou « +0200 »), pas le genTime
    exact retourné par la TSA (qui arrive quelques secondes plus tard après le
    round-trip HTTP). La date faisant foi reste dans les propriétés de la
    signature du PDF.

    Space Grotesk est embarqué (subset des glyphes utilisés) via le glyph
    accumulator de pyHanko. Le logo est tracé comme opérations PDF natives —
    aucune rasterisation, résolution indépendante de l'échelle d'affichage.

    Retourne une IndirectObject référençant le XObject ajouté au writer —
    à brancher ensuite sur un widget via attach_appearance_to_field().
    """
    # Fonts embarquées : accumulators pyHanko → subsetting automatique
    bold = GlyphAccumulatorFactory(font_file=FONT_BOLD_PATH, font_size=9).create_font_engine(writer)
    regular = GlyphAccumulatorFactory(font_file=FONT_REGULAR_PATH, font_size=7).create_font_engine(writer)

    # Shaping : chaque .shape() retourne les ops PDF prêts à coller dans un bloc BT/ET
    title_white = bold.shape("Horodaté par VAT")
    title_green = bold.shape("Seal")
    stamp_ts = datetime.now().astimezone().strftime("%d/%m/%Y à %H:%M %Z")
    line_tsa = regular.shape(f"via {tsa_name}")
    line_date = regular.shape(stamp_ts)

    bg = hex_to_rgb(BRAND_BG_HEX)
    green = hex_to_rgb(BRAND_GREEN_HEX)
    pad = 10
    # Bandeau vertical gauche type .block.result (border-left 5pt green). Tous
    # les éléments internes sont décalés de strip_w pour garder la même marge
    # visuelle entre le bandeau et le logo qu'avec le bord nu.
    strip_w = 5

    # Logo : scalé pour occuper la hauteur utile (box_h - 2*pad), centré verticalement
    logo_native_h = 36
    logo_scale = (box_h - 2 * pad) / logo_native_h
    logo_w = 28 * logo_scale
    logo_x = strip_w + pad
    logo_y = (box_h - logo_native_h * logo_scale) / 2

    # Texte : décalé à droite du logo
    text_x = logo_x + logo_w + pad
    y_title = box_h - pad - 8
    y_tsa = y_title - 14
    y_date = y_tsa - 10

    content = b"".join([
        b"q\n",
        # Fond plein (pas d'arrondi)
        f"{bg[0]:.3f} {bg[1]:.3f} {bg[2]:.3f} rg\n".encode(),
        f"0 0 {box_w:.2f} {box_h:.2f} re f\n".encode(),
        # Bandeau gauche vert (cohérence avec .block.result du template)
        f"{green[0]:.3f} {green[1]:.3f} {green[2]:.3f} rg\n".encode(),
        f"0 0 {strip_w} {box_h:.2f} re f\n".encode(),
        # Logo vectoriel
        vatseal_logo_ops(logo_x, logo_y, logo_scale) + b"\n",
        # Titre (bicolore dans un même BT/ET pour garder la position de curseur)
        b"1 1 1 rg\nBT\n",
        f"/F1 9 Tf {text_x:.2f} {y_title:.2f} Td ".encode(),
        title_white.graphics_ops + b"\n",
        f"{green[0]:.3f} {green[1]:.3f} {green[2]:.3f} rg\n".encode(),
        title_green.graphics_ops + b"\nET\n",
        # Sous-titre 1 : TSA
        b"1 1 1 rg\nBT\n",
        f"/F2 7 Tf {text_x:.2f} {y_tsa:.2f} Td ".encode(),
        line_tsa.graphics_ops + b"\nET\n",
        # Sous-titre 2 : renvoi vers les propriétés
        b"BT\n",
        f"/F2 7 Tf {text_x:.2f} {y_date:.2f} Td ".encode(),
        line_date.graphics_ops + b"\nET\n",
        b"Q\n",
    ])

    xobj = StreamObject(
        dict_data={
            NameObject("/Type"): NameObject("/XObject"),
            NameObject("/Subtype"): NameObject("/Form"),
            NameObject("/BBox"): ArrayObject([
                NumberObject(0), NumberObject(0),
                NumberObject(box_w), NumberObject(box_h),
            ]),
            NameObject("/Resources"): DictionaryObject({
                NameObject("/Font"): DictionaryObject({
                    NameObject("/F1"): bold.as_resource(),
                    NameObject("/F2"): regular.as_resource(),
                }),
            }),
        },
        stream_data=content,
    )
    return writer.add_object(xobj)
