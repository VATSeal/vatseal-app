# eutl — Lookup de TSU dans l'European Union Trusted List

Module Python pour vérifier **programmatiquement** qu'un certificat TSU
(Time Stamping Unit) utilisé par VATSeal est bien listé comme QTSA qualifié
eIDAS dans l'EUTL officielle de la Commission européenne.

Objectif pratique : ne plus dépendre d'Adobe Reader (qui affiche le statut
EUTL quand on ouvre un PDF signé) pour prouver la qualification. Répond à
la question "**notre horodatage Sectigo est-il vraiment qualifié au sens de
Regulation (EU) 910/2014 article 42, aujourd'hui, vérifiable offline ?**".

## Use cases

1. **Intégration `test/tsa/tsa_prototype.py check`** — remplacer le message
   générique "cert TSU (qualification à vérifier via EUTL)" par une assertion
   vérifiée : "✓ qualifié EUTL — Sectigo Europe SL (ES), granted since
   2023-11-21, source https://sede.minetur.gob.es/…".

2. **Attestation V2** — ajouter un champ "Horodatage qualifié eIDAS, vérifié
   EUTL le 2026-04-18" au template [pdf_build/templates/attestation.html](../pdf_build/templates/attestation.html).

3. **Page publique vatseal-www** — exposer une page `vatseal.eu/eutl-verification`
   qui affiche publiquement le statut EUTL actuel de chaque TSA utilisée par
   VATSeal (snapshot quotidien, pitch credibility).

## Architecture

```
test/eutl/
├── fetch.py           — HTTP + cache via .sha2 (optim ETSI TS 119 612 §6.1)
├── parse.py           — parsing XML LOTL + MS TL (stdlib ElementTree)
├── lookup.py          — lookup_cert / lookup_certs_any → EUTLVerification
├── verify.py          — XMLDSig verify (signxml) du LOTL et des TL
├── trust_anchors.py   — digests SHA-256 pinnés du cert LOTL
└── eutl.py            — CLI : lookup, lookup-pdf, refresh, info
```

Sortie JSON-serializable (via `dataclasses.asdict`) pour consommation :
- par le CLI [tsa_prototype check](../tsa/tsa_prototype.py) qui enrichit son
  message eIDAS avec l'info EUTL vérifiée
- par le template attestation V2 (pdf_build)
- par la page publique [vatseal-www /eutl-verification](../../../../vatseal-www/src/app/blueprints/main/templates/eutl/eutl.html)

## Algorithme

```
1. Download LOTL (https://ec.europa.eu/tools/lotl/eu-lotl.xml)
   → avec check .sha2 pour éviter téléchargement inutile.
2. Parse LOTL → 27 pointeurs de TL nationales (EU MS).
3. Si un territoire hint est donné (ex: "ES" pour Sectigo-q) → filtre.
4. Pour chaque TL nationale retenue :
   a. Download .sha2, compare au cache, skip si inchangé.
   b. Sinon download .xml, cache.
   c. Parse → services de type TSA/QTST.
   d. Match des certs TSU listés contre le cert cible (bytes DER exacts).
5. Retourne EUTLVerification au premier match, ou None.
```

## Quick start

```bash
cd vatseal-app/src

# 1. Inspecter un cert TSU en lookup direct
python -m test.eutl.eutl lookup test/certs/sectigo-q_root.pem --territory ES

# 2. Extraire + lookup le TSU d'un PDF signé
python -m test.eutl.eutl lookup-pdf \
    test/output/2026-04-18_170128_sectigo-q_attestation.pdf

# 3. Avec vérification XMLDSig du LOTL et des TL (plus lent, plus strict)
python -m test.eutl.eutl lookup-pdf <pdf> --verify

# 4. Sortie JSON (pour consommation vatseal-www)
python -m test.eutl.eutl lookup-pdf <pdf> --json

# 5. Refresh forcé (purge cache, re-download 28 fichiers)
python -m test.eutl.eutl refresh

# 6. Diagnostic du cache local
python -m test.eutl.eutl info
```

## Intégration CLI tsa_prototype

Le CLI `test.tsa.tsa_prototype check` consomme automatiquement ce module :

```bash
python -m test.tsa.tsa_prototype check <pdf>

# Avant : eIDAS : cert TSU (qualification à vérifier via EUTL)
# Après : eIDAS : ✓ qualifié EUTL — Sectigo (Europe) SL (ES),
#                  granted depuis 2021-05-05
```

Flag `--no-eutl` pour désactiver le lookup (utile en mode offline ou en CI
sans accès internet).

## Exemple de sortie JSON

```json
{
  "qualified": true,
  "territory": "ES",
  "tsp_name": "Sectigo (Europe) SL",
  "tsp_trade_name": "Sectigo Qualified",
  "service_name": "Sectigo Qualified Time Stamping Root R45",
  "status": "http://uri.etsi.org/TrstSvc/TrustedList/Svcstatus/granted",
  "status_since": "2023-11-21T00:00:00Z",
  "tsl_url": "https://sede.serviciosmin.gob.es/Prestadores/TSL/TSL.xml",
  "tsu_cert_sha256": "a1b2c3...",
  "found": true
}
```

## Performance

| Run | Durée approx | Bande passante |
|---|---|---|
| Cold (cache vide) | ~30-60 s | ~10-30 MB (28 TL) |
| Hot (cache à jour via .sha2) | ~1-3 s | ~2-5 KB (28 .sha2) |
| Avec `territory_hint=ES` cold | ~3-5 s | ~1-3 MB (LOTL + 1 TL) |
| Avec hint, hot | <1 s | ~100 bytes |

En prod, un cron quotidien avec hint fait environ 100 KB/jour par TSA
surveillée.

## État V1 — ce qui est fait

- ✅ **Vérification XMLDSig du LOTL** via `signxml` 4.x, trust anchor pinné
  dans [trust_anchors.py](trust_anchors.py) (digest SHA-256 du cert Commission).
  Opt-in via `--verify`.
- ✅ **Vérification en chaîne des TL nationales** : les certs autorisés à
  signer chaque TL sont embarqués dans le LOTL (clause 5.3.13), donc un seul
  point d'ancrage suffit pour authentifier les 27.
- ✅ **Intégration `tsa_prototype check`** avec affichage enrichi EUTL.
- ✅ **Page publique** `/eutl-verification` sur vatseal-www consommant ce
  module via le snapshot [vatseal-www/src/app/data/eutl.py](../../../../vatseal-www/src/app/data/eutl.py).

## Limites restantes

- **Cross-check OJEU pas fait** pour le digest LOTL pinné. Le pin actuel
  (`e0a620fb…`) a été extrait du LOTL servi par `ec.europa.eu` en TLS ; avant
  mise en prod, consulter la publication EUR-Lex pour confirmation.
- **Pas de validation XSD** contre les schémas ETSI officiels. Les erreurs de
  parsing sont tolérées silencieusement (skip des entrées malformées) plutôt
  que bloquantes — priorité au "best effort" sur ce périmètre qui a des TL
  de qualité variable selon l'État Membre.
- **Pas de parsing de l'historique des services** (`ServiceHistory` clause 5.6).
  On ne lookup que le statut courant. Pour valider un timestamp de 2020 avec
  un TSU retiré depuis, il faudrait le history — deferred.
- **Pas de commande `snapshot`** pour bulk-générer le fichier data/eutl.py
  de vatseal-www à partir de toutes les TSAs utilisées. À faire quand on
  ajoutera une seconde TSA au stack VATSeal.
- **Serveurs TL nationaux indisponibles** → on warn et on continue avec les
  autres. Le lookup peut donc renvoyer `None` alors que le cert EST qualifié
  mais la TL du bon pays était down au moment du run.

## Dépendances

Runtime :
- `requests` (déjà dans [pyproject.toml](../../pyproject.toml))
- `signxml` (ajouté pour V1 — `pip install signxml`)
- `xml.etree.ElementTree` (stdlib)
- `asn1crypto` + `pyhanko` pour la sous-commande `lookup-pdf` (déjà là via le
  module [test/tsa](../tsa/))

## Références

- **ETSI TS 119 612 V2.3.1** (2024-11) — format Trusted Lists (normatif)
- **Regulation (EU) 910/2014 article 42** — qualification des horodatages
- **EUTL home** : https://eidas.ec.europa.eu/efda/tl-browser/
- **LOTL XML** : https://ec.europa.eu/tools/lotl/eu-lotl.xml

Cf. [memory/project_etsi_119_612.md](../../../../../.claude/projects/-home-peo-Workspace-python-vatseal/memory/project_etsi_119_612.md)
pour la synthèse spec technique.
