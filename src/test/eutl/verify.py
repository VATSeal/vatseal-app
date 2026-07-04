"""
Vérification de la signature XMLDSig/XAdES des Trusted Lists eIDAS.

Scope V1 :
    - Verify du LOTL contre un trust anchor pinné (digest SHA-256 en hard
      dans trust_anchors.py, à cross-check OJEU).
    - Verify des TL nationales contre les certs embarqués dans le LOTL
      (auto-chainage via le champ ServiceDigitalIdentities de chaque
      OtherTSLPointer, cf. ETSI TS 119 612 §5.3.13).

Format de signature attendu : XAdES-B-B enveloppée (§5.7.1 + annexe B),
avec canonicalization exclusive (http://www.w3.org/2001/10/xml-exc-c14n#).

En pratique, `signxml` gère la couche XMLDSig sous-jacente ; le XAdES-B-B
n'ajoute que des propriétés signées supplémentaires qui n'empêchent pas
la verify baseline. Pour une verify stricte ETSI (vérifier aussi les
propriétés xades:SigningCertificate, etc.), il faudrait une lib XAdES
dédiée (ex: `dss` Java). Acceptable pour VATSeal qui vise l'intégrité
cryptographique, pas la certification complète ETSI.
"""
from __future__ import annotations

import base64
import hashlib
import logging
import xml.etree.ElementTree as ET

from signxml import XMLVerifier
from signxml.exceptions import InvalidSignature

from .trust_anchors import LOTL_SIGNING_CERT_DIGESTS


log = logging.getLogger(__name__)

NS_DS = "{http://www.w3.org/2000/09/xmldsig#}"


class TLSignatureError(Exception):
    """Levée quand une TL a une signature invalide ou un cert non pinné."""


def _extract_signing_cert_der(xml: bytes) -> bytes | None:
    """Extrait le cert de signature embarqué dans ds:KeyInfo/ds:X509Data/ds:X509Certificate.

    Selon TS 119 612 §5.7.1, le TLSO certificate DOIT être inclus dans
    ds:KeyInfo et aucun autre cert (pas de chaîne intermédiaire) — self-
    contained. Le premier X509Certificate trouvé est le bon.
    """
    root = ET.fromstring(xml)
    for elem in root.iter(f"{NS_DS}X509Certificate"):
        if elem.text:
            try:
                return base64.b64decode(elem.text.strip())
            except (ValueError, TypeError):
                continue
    return None


def _is_digest_pinned(cert_der: bytes) -> dict | None:
    """True + metadata si le digest SHA-256 du cert est dans les trust anchors."""
    digest = hashlib.sha256(cert_der).hexdigest()
    for anchor in LOTL_SIGNING_CERT_DIGESTS:
        if anchor["digest"].lower() == digest.lower():
            return anchor
    return None


def _der_to_pem(der: bytes) -> str:
    """Convertit un cert DER en chaîne PEM (ce que signxml attend)."""
    b64 = base64.b64encode(der).decode("ascii")
    lines = [b64[i:i+64] for i in range(0, len(b64), 64)]
    return "-----BEGIN CERTIFICATE-----\n" + "\n".join(lines) + "\n-----END CERTIFICATE-----\n"


def _verify_xmldsig(xml: bytes, expected_cert_der: bytes) -> None:
    """Verify la signature XMLDSig du XML avec le cert attendu comme trust anchor.

    Lève TLSignatureError si la signature est invalide ou si un autre cert
    a été utilisé.
    """
    pem = _der_to_pem(expected_cert_der)
    try:
        # x509_cert force ce cert comme trust anchor : signxml vérifiera
        # que la signature est bien produite par ce cert précis. API attend
        # du PEM, pas du DER binaire.
        # expect_references=2 : XAdES-B-B typiquement = 1 ref sur le root TL
        # + 1 ref sur xades:SignedProperties. Certaines TL en ajoutent plus
        # (horodatages archivés, etc.) — on pourrait auto-détecter mais 2
        # suffit pour la structure B-B de base.
        XMLVerifier().verify(xml, x509_cert=pem, expect_references=2)
    except InvalidSignature as e:
        raise TLSignatureError(f"XMLDSig invalide : {e}") from e
    except Exception as e:
        # signxml peut lever d'autres exceptions (XML malformé, algo non
        # supporté, etc.) — on wrap tout en TLSignatureError pour que le
        # caller puisse gérer uniformément.
        raise TLSignatureError(f"verify failed : {e}") from e


def verify_lotl(xml: bytes) -> dict:
    """Verify le LOTL contre les trust anchors pinnés.

    Returns le metadata de l'anchor matché en cas de succès.
    Raise TLSignatureError si :
        - le LOTL n'embarque pas de cert dans KeyInfo
        - le digest du cert embarqué ne matche aucun anchor pinné
        - la signature XMLDSig ne valide pas contre ce cert
    """
    cert_der = _extract_signing_cert_der(xml)
    if cert_der is None:
        raise TLSignatureError("pas de cert dans ds:KeyInfo du LOTL")

    anchor = _is_digest_pinned(cert_der)
    if anchor is None:
        actual = hashlib.sha256(cert_der).hexdigest()
        raise TLSignatureError(
            f"cert signature LOTL non pinné — digest SHA-256 observé : {actual}. "
            "Rotation du cert Commission ? Mettre à jour trust_anchors.py."
        )

    _verify_xmldsig(xml, cert_der)
    log.info("LOTL signature OK — signed by %s (valid %s..%s)",
             anchor["subject_cn"], anchor["valid_from"], anchor["valid_to"])
    return anchor


def verify_ms_tl(xml: bytes, expected_certs_der: list[bytes]) -> bytes:
    """Verify une TL nationale contre les certs de signature listés dans le LOTL.

    Chaque OtherTSLPointer du LOTL embarque un ou plusieurs certs autorisés
    à signer la TL pointée (ServiceDigitalIdentities). On tente chacun comme
    trust anchor ; un seul doit valider pour que la TL soit authentique.

    Returns le cert DER qui a validé (pour log/traçabilité).
    Raise TLSignatureError si aucun cert ne valide, ou si la TL n'a pas de
    signature parseable.
    """
    if not expected_certs_der:
        raise TLSignatureError("aucun cert de référence fourni")

    # Quick check : le cert embarqué dans KeyInfo doit être un des autorisés
    embedded = _extract_signing_cert_der(xml)
    if embedded is None:
        raise TLSignatureError("pas de cert dans ds:KeyInfo de la TL")
    if embedded not in expected_certs_der:
        raise TLSignatureError(
            "cert embarqué non autorisé par le LOTL pour cette TL"
        )

    _verify_xmldsig(xml, embedded)
    return embedded
