"""
Parsing XML des Trusted Lists eIDAS selon ETSI TS 119 612 V2.3.1.

Deux types de documents traités :
    - LOTL (List of Trusted Lists) — contient SchemeInformation + liste des
      OtherTSLPointers (une par État Membre), PAS de TrustServiceProviderList.
    - MS TL (Member State Trusted List) — contient une TrustServiceProviderList
      avec les TSPs supervisés nationalement et leurs services.

Namespace XML : http://uri.etsi.org/02231/v2# (naming historique de TS 102 231,
volontairement préservé dans TS 119 612 pour compat).

Le parsing reste simple (pas d'XMLDSig verify en V0) et utilise xml.etree
de la stdlib plutôt que lxml pour éviter une dépendance supplémentaire.
"""
from __future__ import annotations

import base64
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Iterator


# Namespace TS 119 612. ElementTree attend {ns}tag en XPath.
NS = "{http://uri.etsi.org/02231/v2#}"

# URIs normalisées ETSI TS 119 612 annexe D.5.x qu'on matche dans les TL
QTST_SERVICE_TYPE = "http://uri.etsi.org/TrstSvc/Svctype/TSA/QTST"
GRANTED_STATUS    = "http://uri.etsi.org/TrstSvc/TrustedList/Svcstatus/granted"
WITHDRAWN_STATUS  = "http://uri.etsi.org/TrstSvc/TrustedList/Svcstatus/withdrawn"


# ─────────────────────────────────────────────────────────────────────────
# Dataclasses de sortie — structure JSON-serializable pour consommation
# par vatseal-www (page publique EUTL-verification) ou par la couche tsa/
# ─────────────────────────────────────────────────────────────────────────

@dataclass
class MSTLPointer:
    """Pointeur vers la TL d'un État Membre, extrait du LOTL."""
    territory: str              # code pays ISO (ex: "BE", "ES", "EL")
    tsl_url: str                # URL absolue de la TL nationale .xml
    signing_certs_der: list[bytes] = field(default_factory=list)
    # Certs autorisés à signer la TL nationale (embarqués dans le LOTL).
    # DER bytes, pas PEM — simplifie le compare direct byte-by-byte.


@dataclass
class QTSAService:
    """Service TSA qualifié (QTST) actif (granted) d'une TL nationale."""
    territory: str              # pays propriétaire de la TL
    tsp_name: str               # raison sociale officielle du TSP
    tsp_trade_name: str | None  # nom commercial (optionnel)
    service_name: str           # nom du service TSA chez ce TSP
    status: str                 # URI de statut (granted / withdrawn)
    status_since: str           # ISO 8601, début de statut courant
    tsu_certs_der: list[bytes] = field(default_factory=list)
    # Un service peut lister plusieurs certs TSU (rollover/renewal).


# ─────────────────────────────────────────────────────────────────────────
# Helpers XML bas niveau
# ─────────────────────────────────────────────────────────────────────────

def _text(elem: ET.Element | None, xpath: str, default: str = "") -> str:
    """Texte d'un sous-élément, ou default si absent/vide."""
    if elem is None:
        return default
    found = elem.find(xpath)
    if found is None or found.text is None:
        return default
    return found.text.strip()


def _text_en(elem: ET.Element, xpath_parent: str) -> str:
    """Extrait le Name en langue 'en' (par défaut dans TS 119 612).

    La structure typique est :
        <Parent>
          <Name xml:lang="en">English name</Name>
          <Name xml:lang="fr">Nom français</Name>
        </Parent>

    On privilégie 'en' (requis par la spec pour chaque TL — clause 5.1.4),
    fallback sur le premier Name trouvé si 'en' absent.
    """
    parent = elem.find(xpath_parent)
    if parent is None:
        return ""
    # xml:lang est dans le namespace XML lui-même
    lang_attr = "{http://www.w3.org/XML/1998/namespace}lang"
    for name in parent.findall(f"{NS}Name"):
        if name.get(lang_attr) == "en" and name.text:
            return name.text.strip()
    # fallback : premier Name trouvé
    first = parent.find(f"{NS}Name")
    return first.text.strip() if (first is not None and first.text) else ""


def _x509_certs(elem: ET.Element) -> list[bytes]:
    """Extrait tous les X509Certificate base64 sous un élément, décodés DER.

    Structure typique (clause 5.5.3 + annexe B) :
        <ServiceDigitalIdentity>
          <DigitalId>
            <X509Certificate>BASE64...</X509Certificate>
          </DigitalId>
          ...
        </ServiceDigitalIdentity>
    """
    certs = []
    # On cherche récursivement pour absorber les variantes de nesting
    # (certaines TL mettent l'X509Certificate sous DigitalId, d'autres
    # directement sous ServiceDigitalIdentity).
    for xc in elem.iter(f"{NS}X509Certificate"):
        if xc.text:
            try:
                certs.append(base64.b64decode(xc.text.strip()))
            except (ValueError, TypeError):
                # silently ignore malformed, typique des TL poussiéreuses
                pass
    return certs


# ─────────────────────────────────────────────────────────────────────────
# Parsers haut niveau
# ─────────────────────────────────────────────────────────────────────────

def parse_lotl(xml: bytes) -> list[MSTLPointer]:
    """Parse le LOTL et renvoie un pointeur par TL nationale.

    Structure LOTL (clause 5.3.13) :
        <TrustServiceStatusList>
          <SchemeInformation>
            <PointersToOtherTSL>
              <OtherTSLPointer>
                <TSLLocation>https://...</TSLLocation>
                <ServiceDigitalIdentities>
                  <ServiceDigitalIdentity>
                    <DigitalId><X509Certificate>...</></></>
                  </>
                  ...
                </>
                <AdditionalInformation>
                  <OtherInformation>
                    <SchemeTerritory>BE</>
                    ...
                  </>
                </>
              </>
              ... (27× pour EU)
            </>
          </>
        </>

    Les pointeurs vers d'autres LOTL (non-EU) sont ignorés — on ne s'intéresse
    qu'aux TL nationales contenant des services (TSLType/EUgeneric).
    """
    root = ET.fromstring(xml)

    pointers = []
    for ptr in root.iter(f"{NS}OtherTSLPointer"):
        url = _text(ptr, f"{NS}TSLLocation")
        if not url:
            continue

        # Le code pays est enfoui dans AdditionalInformation/OtherInformation.
        # Plusieurs OtherInformation peuvent exister, on cherche celui avec
        # SchemeTerritory.
        territory = ""
        for oi in ptr.iter(f"{NS}OtherInformation"):
            st = oi.find(f"{NS}SchemeTerritory")
            if st is not None and st.text:
                territory = st.text.strip()
                break

        pointers.append(MSTLPointer(
            territory=territory,
            tsl_url=url,
            signing_certs_der=_x509_certs(ptr),
        ))

    return pointers


def iter_qtsa_services(tsl_xml: bytes, territory: str) -> Iterator[QTSAService]:
    """Yield chaque service TSA/QTST de la TL (granted et withdrawn inclus).

    Le filtrage par statut (garder seulement `granted`) se fait côté lookup.py
    — ici on yield tout pour que l'appelant puisse aussi constater les
    retraits historiques si besoin (utile pour valider un horodatage ancien
    contre un TSU depuis retiré).
    """
    root = ET.fromstring(tsl_xml)

    for tsp in root.iter(f"{NS}TrustServiceProvider"):
        tsp_info = tsp.find(f"{NS}TSPInformation")
        if tsp_info is None:
            continue
        tsp_name = _text_en(tsp_info, f"{NS}TSPName")
        trade_name = _text_en(tsp_info, f"{NS}TSPTradeName") or None

        for svc in tsp.iter(f"{NS}TSPService"):
            si = svc.find(f"{NS}ServiceInformation")
            if si is None:
                continue

            svc_type = _text(si, f"{NS}ServiceTypeIdentifier")
            if svc_type != QTST_SERVICE_TYPE:
                continue

            yield QTSAService(
                territory=territory,
                tsp_name=tsp_name,
                tsp_trade_name=trade_name,
                service_name=_text_en(si, f"{NS}ServiceName"),
                status=_text(si, f"{NS}ServiceStatus"),
                status_since=_text(si, f"{NS}StatusStartingTime"),
                tsu_certs_der=_x509_certs(si.find(f"{NS}ServiceDigitalIdentity")
                                          or ET.Element("dummy")),
            )
