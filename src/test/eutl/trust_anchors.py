"""
Trust anchors pinnés pour l'authentification du LOTL (European List of Trusted Lists).

Contexte (ETSI TS 119 612 V2.3.1, annexe A.1) :
    Le LOTL est signé XAdES-B-B. Son certificat de signature n'est PAS
    auto-découvrable via une chaîne PKI publique — son digest SHA-256 est
    publié au Journal Officiel de l'Union Européenne (OJEU) et c'est la
    seule source d'autorité pour établir le trust anchor.

Pour une implémentation robuste, on pin manuellement les digests SHA-256
des certificats de signature du LOTL actuellement valides. La Commission
en maintient 2+ en parallèle (périodes de validité décalées, cf. annexe A.2)
pour permettre le rollover sans service interruption.

    ⚠ V0 : on ne fait PAS la vérification XMLDSig du LOTL pour l'instant
    (signxml/xmlsec à ajouter en V1). Ces digests sont ici pour préparation
    et pour que le module `verify` de la V1 puisse les consommer direct.

Procédure de rotation manuelle :
    1. Consulter l'OJEU de l'année courante, section "Commission Notices"
       → rechercher "List of Trusted Lists" ou "LOTL".
       Référence typique : Commission Implementing Decision (EU) 2019/1505
       et ses amendements annuels.
    2. Extraire les digests SHA-256 publiés (format hex).
    3. Mettre à jour LOTL_SIGNING_CERT_DIGESTS ci-dessous.
    4. Commit avec message explicite citant la référence OJEU.

Alternative automatisable V2 :
    Scraper l'OJEU ou utiliser l'API EU EUR-Lex pour extraire les digests.
    Non trivial (format HTML/PDF) et pas strictement nécessaire tant que le
    rollover manuel annuel est acceptable côté process.
"""

# Digests SHA-256 (hex, lowercase) des certificats actuellement entitled à
# signer le LOTL, publiés à l'OJEU. Vide en V0 → verify.py loggera un
# warning "LOTL signature non vérifiée, trust anchor non configuré".
#
# Format d'une entrée :
#     {
#         "digest": "abc123...",          # SHA-256 hex du cert (DER)
#         "subject_cn": "...",            # pour log lisible
#         "valid_from": "2024-01-01",     # période de validité (info)
#         "valid_to":   "2026-01-01",
#         "ojeu_ref":   "C/...",          # référence OJEU du digest
#     }
LOTL_SIGNING_CERT_DIGESTS: list[dict] = [
    # Pin actuel extrait du LOTL effectivement servi par ec.europa.eu le
    # 2026-04-18. À **cross-check manuellement** contre la publication OJEU
    # avant mise en prod (le current digest peut être un MITM improbable mais
    # pas impossible). La rotation se fait normalement ~tous les 4 ans.
    #
    # TODO: avant mise en prod, consulter :
    #   https://eur-lex.europa.eu/legal-content/
    #   chercher "List of Trusted Lists" ou "LOTL digest" dans les décisions
    #   d'exécution récentes de la Commission. Remplacer la valeur ci-dessous
    #   par le digest officiel.
    {
        "digest": "e0a620fbb6747362bb933ac44169d676a553444716cf5f31605f12a22b8396b1",
        "subject_cn": "EUROPEAN COMMISSION (digit-dmo@ec.europa.eu)",
        "valid_from": "2023-11-17",
        "valid_to":   "2027-11-17",
        "ojeu_ref":   "TODO: cross-check via EUR-Lex",
    },
]


def is_lotl_cert_trusted(cert_der: bytes) -> bool:
    """True si le digest SHA-256 du cert matche un trust anchor pinné.

    En V0 avec liste vide, renvoie toujours False → verify.py bascule en
    mode "non vérifié, warning log seulement".
    """
    import hashlib
    digest = hashlib.sha256(cert_der).hexdigest()
    return any(a["digest"].lower() == digest for a in LOTL_SIGNING_CERT_DIGESTS)
