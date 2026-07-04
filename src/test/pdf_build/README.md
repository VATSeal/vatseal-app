# pdf_build — Génération d'attestations PDF/A-2b signées

Module de prototypage du pipeline de production des attestations VIES VATSeal.
Produit un PDF/A-2b strictement conforme ISO 19005-2:2011, signé par la TSA
Sectigo qualifiée (DocTimeStamp PAdES-B-LT), validé par veraPDF à **0 finding**.

## État au 2026-04-18

Pipeline par défaut : **zéro dépendance AGPL**, zéro Docker pour le build.

```
HTML template
  → WeasyPrint 68.1 (pdf_variant='pdf/a-2b')
                                           (~27 KB, 1 finding — glyph widths 6.2.11.5)
  → pikepdf + fontTools (hmtx fix + brand) (~27 KB, 0 finding — ✓ PDF/A-2b)
  → pyHanko + Sectigo Qualified TSA        (~60 KB, 0 finding — ✓ PDF/A-2b + signé)
  → veraPDF REST                            compliant: true
  → tsa_prototype check                     intact: True, valide: True, LTV: oui
```

Résultat veraPDF après signature :
```
Profil   : PDF/A-2B validation profile
Conforme : True
Rules    : 144 OK / 0 KO
Checks   : 18517 OK / 0 KO
```

Chaîne historique gs + qpdf (AGPL) toujours accessible via
`--with-gs` pour comparaison — résultats identiques côté conformité.

## Les étapes du pipeline, expliquées

Chaque passe a un rôle précis. Si une passe échoue, on sait où regarder.

### Étape 1 — WeasyPrint : HTML → PDF/A-2b

**Ce qui rentre** : [templates/attestation.html](templates/attestation.html)
+ [templates/styles.css](templates/styles.css) + les fonts (Space Grotesk, Space Mono)
et le logo SVG.

**Ce qui sort** : `<timestamp>_01_weasyprint.pdf` — un PDF avec tout ce que
WeasyPrint sait poser en mode `pdf_variant='pdf/a-2b'` :
- OutputIntent ICC sRGB embarqué (règle 6.2.4.3)
- Stream XMP dans le Catalog (règle 6.6.2.1)
- `/ID` trailer (règle 6.1.3)
- Fonts en subset TrueType avec `@font-face` (règle 6.2.11.*)
- `/Length` direct partout (pas de references indirectes)

**Ce qui reste cassé** : les TTF embeddées ont leur table `hmtx` à zéro sauf
`.notdef`, alors que le font dict PDF porte un `/W` correct. veraPDF lève
la règle 6.2.11.5 "glyph width inconsistent". C'est un bug WeasyPrint que
l'étape 2 corrige — pas la peine d'attendre un fix upstream.

**Piège à mémoriser** : `write_pdf()` utilise `**options`. Passer
`options={"pdf_variant": "..."}` (dict littéral) est absorbé sans erreur
et **désactive silencieusement le mode PDF/A**. Toujours passer
`pdf_variant="pdf/a-2b"` en kwarg direct
(cf. [render.py:44-52](render.py) et
[issue Kozea/WeasyPrint#2731](https://github.com/Kozea/WeasyPrint/issues/2731)).

**Licence** : BSD-3. Libre pour usage commercial.

### Étape 2 — pikepdf + fontTools : fix hmtx + brand + full rewrite

**Ce qui rentre** : le PDF de l'étape 1.

**Ce qui sort** : `<timestamp>_02_final.pdf` — prêt pour signature.

**Ce que fait la passe**, dans cet ordre, dans
[`run_pikepdf_finalize`](pipeline.py) :

1. **Fix hmtx** ([`_fix_cid_font_widths_inplace`](pipeline.py)) : pour chaque
   Type0 CID font avec FontFile2 (TTF), on lit `/W`, on mappe `cid → gid`
   via `/CIDToGIDMap`, on patche `tt['hmtx'].metrics[glyph_name] = (advance, lsb)`
   pour qu'hmtx matche `/W`. fontTools re-sérialise la TTF, pikepdf remplace
   le stream du font program. Résout 6.2.11.5.
2. **Brand `/Info`** : écrase `/Producer`, `/Creator`, `/Author` avec
   l'identité VATSeal. Sinon `/Producer` serait "WeasyPrint 68.1".
3. **Brand XMP** : idem sur `pdf:Producer`, `xmp:CreatorTool`, `dc:creator`.
   `set_pikepdf_as_editor=False` pour que pikepdf n'écrase pas nos valeurs
   au save avec sa propre signature.
4. **Full rewrite** au `pdf.save()` : libqpdf reconstruit le xref table à
   partir de zéro, ce qui garantit qu'**aucun orphelin** de l'étape 1 ne
   persiste dans les bytes. Crucial pour l'étape 3 (voir ci-dessous).

**Licences** : pikepdf = MPL-2, fontTools = MIT. Rien d'AGPL.

### Étape 3 — pyHanko : signature PAdES-B-LT

**Ce qui rentre** : le PDF de l'étape 2.

**Ce qui sort** : `<timestamp>_sectigo-q_<timestamp>_02_final.pdf` — PDF
horodaté + signé.

**Ce que fait la passe**, dans [tsa_prototype.py `cmd_timestamp`](../tsa/tsa_prototype.py) :

1. Ajoute un **widget de signature visible** (cartouche charte VATSeal en
   bas-gauche, logo + date + TSA hostname) avec `append_visible_timestamp_field`.
2. Appelle la TSA **Sectigo Qualified** via RFC 3161 pour obtenir un token
   d'horodatage cryptographique.
3. Construit une **DocTimeStamp PAdES-B-LT** : le token est embeddé dans
   une nouvelle révision PDF, avec signature couvrant un `/ByteRange` fixé.
4. Avec `--ltv` (défaut), peuple la **DSS** (Document Security Store) :
   chaîne de certificats + CRLs + OCSP responses, pour que la signature
   soit vérifiable après expiration du cert TSA.

**Pourquoi le full rewrite de l'étape 2 est crucial** : une signature PAdES
couvre un `/ByteRange` (plage d'octets). Ces octets sont **immuables après
signature** — les modifier casserait la signature. Donc tout orphelin laissé
dans le PDF pré-signature reste **physiquement** dans le fichier final,
scannable même si `/Info` courant a été mis à jour. Le full rewrite pikepdf
garantit qu'il n'y a rien à cacher sous la signature.

**Piège pyHanko** : dans `update_info_dict()`, pyHanko append
systématiquement `; pyHanko X.Y` à `/Producer`. Neutralisé via
`metadata_model.VENDOR = ""` au niveau module dans
[tsa_prototype.py](../tsa/tsa_prototype.py) : empty string est toujours "in"
toute chaîne → condition de concat toujours fausse → pas d'append. Garde-fou
post-signature ajouté pour détecter une régression (voir section suivante).

**Licence** : MIT.

### Étape 4 — veraPDF : validation officielle PDF/A-2b

**Ce qui rentre** : le PDF signé.

**Ce qui sort** : un rapport JSON avec `compliant: true/false` et la liste
des rules KO.

Service REST Java, tourne dans un container Docker long-running. Pas utilisé
par attestation en prod (trop lent pour ça), utilisé en CI/dev comme
référence de conformité. **La seule implémentation de référence officielle
ISO 19005-2** (projet Open Preservation Foundation).

**Licence** : MPL-2.

## Architecture

```
┌──────────────────┐   ┌──────────────────────┐   ┌──────────────┐   ┌──────────────┐
│ WeasyPrint       │   │ pikepdf + fontTools  │   │ pyHanko +    │   │ veraPDF REST │
│ HTML → PDF/A-2b  │ → │ 1. fix hmtx vs /W    │ → │ Sectigo TSA  │ → │ /api/validate│
│ (pdf_variant +   │   │ 2. /Info + XMP brand │   │ DocTimeStamp │   │   /2b        │
│  srgb ICC native)│   │    + full rewrite    │   │ PAdES-B-LT   │   │ (container   │
│  (BSD-3)         │   │    (MPL + MIT)       │   │ (MIT)        │   │  verapdf/    │
│                  │   │                      │   │              │   │  rest)       │
└──────────────────┘   └──────────────────────┘   └──────────────┘   └──────────────┘
       │                          │                        │                  │
       ↓                          ↓                        ↓                  ↓
  01_weasyprint.pdf         02_final.pdf          <tsa>_02_final.pdf    report JSON
   (1 finding,              (0 finding,            (0 finding, signé)     (compliant)
    glyph widths)            hmtx patché)
```

Les PDF intermédiaires sont conservés dans [`../output/`](../output/) avec un
préfixe horodaté — inspectable en cas de régression.

## Garde-fous automatiques

Deux checks tournent automatiquement, pensés pour détecter les régressions
silencieuses d'un upgrade de dépendance.

### Binary leak scan ([verify.py](verify.py))

Constante `FORBIDDEN_BINARY_PATTERNS` = liste de chaînes qui ne doivent
**jamais** apparaître dans les bytes bruts d'un PDF livrable :

    Ghostscript, GPL Ghost, Artifex, WeasyPrint, pyHanko, pikepdf, fontTools, MuPDF

La fonction `scan_binary_leaks(pdf_path)` renvoie un dict `{pattern: count}`
des patterns effectivement trouvés. Appelée :
- Automatiquement à la fin de `python -m test.pdf_build.verify <pdf>`, qui
  exit code 1 si fuite détectée (CI-friendly).
- Automatiquement à la fin de `python -m test.tsa.tsa_prototype timestamp`
  (voir point suivant).

Pourquoi scanner les bytes et pas juste lire `/Info` : les viewers lisent
`/Info` courant, mais un PDF signé PAdES contient aussi des bytes de révisions
antérieures (incremental updates). Si une de ces révisions porte "WeasyPrint
68.1" en `/Producer`, les octets restent physiquement présents dans le
fichier signé (impossible à supprimer sans casser la signature). Seul un
scan binaire détecte ce genre de fuite.

### Assertion post-signature ([tsa_prototype.py](../tsa/tsa_prototype.py))

Après écriture du PDF signé, `cmd_timestamp` appelle `scan_binary_leaks`
sur le résultat et **fait échouer le process (exit code 3)** si une fuite
est détectée. Message d'erreur pointe sur les causes probables :
- `VENDOR = ""` monkey-patch pyHanko qui a cassé (upgrade pyHanko ?)
- Full rewrite pikepdf qui ne s'est pas fait correctement à l'étape 2
- Nouvelle chaîne de build qui introduit un tool oublié dans la liste

Objectif : attraper une régression **au moment où elle se produit**, pas
6 mois plus tard lors d'un audit client qui fait `strings attestation.pdf`.

## Filigrane de contenu — couche de sécurité visuelle

Texte répété en fond de page, chiffré en clair sous forme de chaîne
concaténée :

    VATSeal#<dateHheure>#<TVA demandeur>#<requesterID>#<TVA vérifiée>#<status>#

Ex. : `VATSeal#20260418H1532#FR88898942255#WAPIAAAAZ2hOGYbO#BE0417497106#VALID#`

Rendu via [build_watermark.py](build_watermark.py) qui écrit un SVG
vectoriel dans [img/watermark.svg](img/), appliqué en `background-image`
du `body` (CSS repeat). Vert VATSeal `#22C27A`, opacité ~6 %, tuile
horizontale serrée (inter-ligne = font-size, texte étiré via `textLength`
pour tiler sans coupure). Séparateur `#` en fin de ligne pour éviter
la fusion glyph entre la fin d'une tuile et le début de la suivante.

**Ce que ça apporte par rapport à la signature PAdES seule** :

- **Détection de trafic visuel** : si un attaquant modifie un champ
  visible (ex. passe `VALID` à `INVALID` ou édite la TVA vérifiée)
  sans casser la signature, le filigrane conserve les valeurs d'origine.
  Incohérence détectable **à l'œil nu** par le vérificateur.
- **Redondance forensique** : chaque donnée d'attestation est dupliquée
  ~100× sur la page. Pour falsifier l'attestation, il faut éditer le
  texte visible ET effacer chaque occurrence du filigrane — infaisable
  proprement sur un PDF vectoriel sans laisser de trace d'édition.
- **Survie photocopie / scan / OCR** : rendu vectoriel, le filigrane
  reste lisible après passage scan → ré-impression. Un OCR sur
  l'impression redonne la chaîne canonique, comparable à l'attestation
  numérique d'origine.
- **Signal faible sur usage légitime** : à 6 % d'opacité + vert peu
  contrasté, ça ne perturbe pas la lecture. Uniquement visible quand
  on regarde le fond de près.

**Ce que ça n'apporte pas** : le filigrane n'est **pas cryptographique**
— il ne remplace pas la signature PAdES ni la TSA. C'est une couche
forensique complémentaire, utile contre les falsifications "low-tech"
(capture d'écran remise au propre, édition PDF grossière) qui
court-circuitent le reflexe de vérifier la signature.

**Paramètres CLI** (régénère le SVG, à relancer avant `pipeline.py`) :

```bash
python -m test.pdf_build.build_watermark --mode text \
    --text VATSeal \
    --vies-date 2026-04-18 --vies-time 15:32 \
    --vat FR88898942255 --vies-id WAPIAAAAZ2hOGYbO \
    --vat-checked BE0417497106 --status VALID \
    --color '#22C27A' --opacity 0.06 --tile 45
```

| Flag | Rôle |
|---|---|
| `--mode {logo,text}` | `logo` = shield bouclier + "VATSeal". `text` = ligne dense avec champs variables. |
| `--text` | mot de base (défaut `VATSeal`) |
| `--vies-date` / `--vies-time` | date/heure de la requête VIES (tirets et `:` strippés, séparés par `H`) |
| `--vat` / `--vat-checked` | TVA demandeur / TVA vérifiée |
| `--vies-id` | requester identifier renvoyé par VIES |
| `--status` | `VALID` ou `INVALID` |
| `--color` / `--opacity` / `--tile` | teinte (hex), opacité 0-1, largeur tuile en mm (pilote la densité) |

La hauteur de ligne est calée sur la taille de font (inter-ligne serré).
La taille de font est auto-calculée pour que la ligne remplisse exactement
la largeur de tuile via `textLength` SVG → chaînage sans coupure visible.

## Pourquoi pas Ghostscript par défaut

gs est en **AGPL-3**. Pour un SaaS commercial (VATSeal = Opernia SAS facture
des attestations), distribuer un service qui embarque du code AGPL sans offrir
le code source déclenche des obligations de conformité non triviales, et Artifex
fait de l'enforcement actif. Le chemin par défaut est donc conçu pour s'en
passer intégralement : WeasyPrint (BSD-3) + pikepdf (MPL-2) + fontTools (MIT)
+ pyHanko (MIT).

## Analyse des licences

Toutes les dépendances du pipeline par défaut sont compatibles avec un
**SaaS commercial propriétaire** — aucune obligation de publier le code
source, aucun contrat de licence B2B à négocier.

### Pipeline par défaut (cible prod)

| Dépendance | Licence | Type | Impact commercial |
|---|---|---|---|
| **WeasyPrint** (HTML → PDF) | BSD-3-Clause | Permissive | Aucune obligation hors attribution. OK prod SaaS. |
| **pikepdf** (wrapper libqpdf) | MPL-2.0 | Faible copyleft **par fichier** | Pas d'obligation de publier ton code ; si tu patches un fichier pikepdf, tu dois publier le diff de ce fichier uniquement. Utilisation classique = zéro friction. |
| **libqpdf** (via pikepdf) | Apache-2.0 | Permissive | Aucune obligation hors attribution + notice explicite des modifications. |
| **fontTools** (édition TTF/OTF) | MIT | Permissive | Attribution uniquement. |
| **pyHanko** (signature PAdES) | MIT | Permissive | Attribution uniquement. |
| **Sectigo Qualified TSA** | Service gratuit, quota par IP | API externe | Pas de licence code. Quota suffisant en MVP / early customers ; les QTSP facturent typiquement au volume au-dessus d'un seuil (ordre de grandeur ~10k horodatages/jour à vérifier auprès du fournisseur). À budgéter le jour où VATSeal approche cette échelle, ou prévoir bascule vers un deuxième QTSP. |
| **veraPDF** (validation) | MPL-2.0 + Apache-2.0 | Permissif / faible copyleft | Tourne en container séparé, pas embeddé dans le binaire VATSeal → aucun risque de contamination. |

**Obligations agrégées en prod** : nuance importante selon le mode de
distribution.

- **Ce que les licences exigent, littéralement** : reproduire les notices
  de copyright et le texte des licences dans toute **distribution de code
  ou de binaire**. MIT : "notice shall be included in all copies or
  substantial portions". BSD-3 : "reproduce in the documentation provided
  with the distribution". Apache-2.0 : fournir une copie de la licence aux
  "recipients of the Work or Derivative Works" + conserver les notices
  NOTICE. MPL-2.0 : texte de licence + indication que le fichier concerné
  est sous MPL.
- **Ce que ça donne pour VATSeal en SaaS pur** : aucun binaire n'est envoyé
  au client. Le client tape un domaine HTTPS, reçoit un PDF (qui est la
  *sortie* du logiciel, pas le logiciel). Strictement parlant, **aucune
  des licences ci-dessus ne déclenche d'obligation** dans ce mode —
  c'est exactement la "ASP loophole" que l'AGPL a été conçue pour fermer,
  et que les licences BSD/MIT/Apache laissent intentionnellement ouverte.
- **Pourquoi on le fait quand même** : trois raisons pragmatiques, aucune
  n'est une obligation légale.
  1. **Due diligence** : la première question d'un avocat d'investisseur
     ou d'acheteur est "quelles deps open-source et comment respectez-vous
     leurs licences ?". Un `NOTICES.md` dans le repo = réponse instantanée,
     pas une journée d'audit payante en plus.
  2. **Courtoisie** : les mainteneurs (CourtBouillon pour WeasyPrint, etc.)
     vivent souvent de sponsoring. Citer leur boulot quand on facture
     coûte rien et ouvre la porte à "on utilise X en prod, on sponsorise ?".
  3. **Cohérence interne** : si VATSeal sort un jour un SDK JS client
     embarquable (canal B2B courant), on devient sous obligation stricte
     rétroactive. Autant prendre le pli dès maintenant.
- **Comment s'y prendre** : un script dédié régénère
  [`NOTICES.md`](../../../NOTICES.md) depuis le venv actuel, avec un split
  runtime vs dev/tooling automatique basé sur la clôture transitive des
  deps déclarées dans [pyproject.toml](../../pyproject.toml).
  ```bash
  # depuis vatseal-app/
  pip install -e .[pdf,dev]           # installe runtime + tooling
  python -m tools.regen_notices       # régénère NOTICES.md
  ```
  Le script est dans
  [`tools/regen_notices.py`](../../../tools/regen_notices.py). Il fait trois
  choses :
  1. Lit les deps runtime depuis `pyproject.toml` (`dependencies` + extra
     `pdf`), les déclarées explicites + les optionnelles runtime (brotli,
     uharfbuzz, zopfli, signxml).
  2. Résout la clôture transitive via `pipdeptree` → clôture complète des
     libs shipped en prod.
  3. Tout le reste du venv = dev/tooling. `pip-licenses` appelé deux fois
     pour chaque groupe, sortie concaténée dans NOTICES.md.

  Re-run à chaque release, pas maintenu à la main. Éventuellement exposé
  via `https://vatseal.eu/opensource` au launch, sinon reste dans le repo.

### Mode héritage `--with-gs` (à ne PAS utiliser en prod)

| Dépendance | Licence | Pourquoi c'est problématique |
|---|---|---|
| **Ghostscript (Artifex)** | **AGPL-3.0** ou licence commerciale (~1-3K€/an) | Copyleft réseau : si tu offres un service en ligne qui utilise gs, tu dois offrir le code source du service aux utilisateurs. Artifex enforce activement. |
| **MuPDF / mutool (Artifex)** | **AGPL-3.0** ou commercial | Même éditeur, même modèle dual-license. |
| **qpdf (CLI)** | Apache-2.0 | OK, pas problématique en soi. Reste dans cette chaîne uniquement car il accompagne gs dans l'image pdftools. |

La présence de gs/mutool est la **seule** raison pour laquelle le mode
`--with-gs` existe — il est gardé comme référence pour comparer si le
pipeline par défaut régressait un jour. Pas destiné à la prod.

### Fonts

| Asset | Licence | Source |
|---|---|---|
| **Space Grotesk** (titres, corps) | SIL OFL 1.1 | [fonts.floriankarsten.com/space-grotesk](https://fonts.floriankarsten.com/space-grotesk) |
| **Space Mono** (annexe HTTP) | SIL OFL 1.1 | [github.com/googlefonts/spacemono](https://github.com/googlefonts/spacemono) |

SIL OFL autorise l'embed dans un PDF distribué commercialement sans
obligation de publier le code — le seul piège est de ne **pas** renommer
le font sans changer le nom (pratique standard, pas un souci pour VATSeal
qui embarque sans modification).

### Ressources PDF/A

| Asset | Licence | Source |
|---|---|---|
| **sRGB-v4.icc** (profil ICC) | Public domain | [saucecontrol/Compact-ICC-Profiles](https://github.com/saucecontrol/Compact-ICC-Profiles) |

### Résumé licence

- **Pipeline défaut** : 100 % compatible SaaS propriétaire, aucun coût
  licence, aucune obligation de release code source.
- **Pipeline héritage `--with-gs`** : INCOMPATIBLE SaaS propriétaire sans
  licence commerciale payante d'Artifex. À éviter en prod.
- **Prod** : prévoir une page `/licenses` ou `NOTICES.md` avec les textes
  d'attribution. C'est tout.

## Mode héritage `--with-gs` (référence historique)

Chaîne complète `WeasyPrint → gs → qpdf → pikepdf → pyHanko` accessible via
`python -m test.pdf_build.pipeline --with-gs`. Même résultat de conformité
(0 finding), **uniquement gardé** pour :
- Comparer la sortie pikepdf+fontTools à une référence gs si une régression
  apparaît côté défaut (bug WeasyPrint, fonttools, etc.)
- Debug d'un édge-case éventuel

Composants AGPL : gs 10.05 (via PDFA_def.ps + sRGB-v4.icc), mutool (opt-in
via `--with-gs --with-mutool`, introduit des régressions). Image Docker
`pdftools` requise uniquement pour ce mode. **À ne PAS utiliser en prod**
(cf. section "Analyse des licences").

## Services Docker

| Service | Type | Durée de vie | Raison |
|---|---|---|---|
| `verapdf` (`verapdf/rest:latest`) | long-running | `docker compose up -d` | JVM ~30 s de cold start — on la garde warm |
| `pdftools` (alpine + gs + mupdf-tools + qpdf + ICC + PDFA_def.ps) | **optionnel** | `docker compose run --rm` | **Uniquement pour `--with-gs`**, pas nécessaire en défaut |

Les ressources PDF/A (ICC + prefix PostScript) sont bundled dans l'image
`pdftools` quand elle est utilisée — le pipeline par défaut n'en a pas besoin.

## Howto — générer une attestation complète de bout en bout

Workflow complet pour sortir **un PDF signé publiable** à partir d'un payload
VIES (demandeur, tiers vérifié, réponse, horodatage). En V1, les champs sont
**hardcodés dans [templates/attestation.html](templates/attestation.html)** ;
en V2 ils viendront d'un dataclass + Jinja2 (cf. limites V1 plus haut).

### Pré-requis (une fois par machine)

```bash
# depuis vatseal-app/src/ (venv actif)
pip install -e .[pdf]             # weasyprint, pikepdf, fonttools, pyhanko, segno

# veraPDF REST : container long-running pour validation PDF/A-2b
cd test/pdf_build && docker compose up -d verapdf
docker compose ps                 # attendre HEALTHY (~30 s JVM cold start)
cd ../..
```

### Étape 1 — Poser le payload dans le template

Édite [templates/attestation.html](templates/attestation.html) et remplace
en clair les valeurs de l'attestation concernée. Les champs à ajuster, dans
l'ordre du document :

| Champ | Où dans le HTML | Exemple |
|---|---|---|
| **GUID** attestation | `<title>` + `.doc-uid a href` + `.doc-uid span` | `7c9e6ab3-4f2d-4c1a-9e8b-2f5a6d8c3b19` |
| **Demandeur** — dénomination / TVA / adresse | bloc `.block` (1er) | `KERN & LIGA SAS` / `FR 88 898942255` / `12 rue…` |
| **Tiers vérifié** — dénomination / TVA / adresse | bloc `.block` (2e) | `NV Anheuser-Busch InBev` / `BE 0417 497 106` / … |
| **Résultat** — timestamp CEST, badge VALID/INVALID | bloc `.block.result` | `le 18/04/2026 à 15:32 CEST` + `N° TVA intracom valide` |
| **Request Identifier VIES** | `.fields dd.mono` | `WAPIAAAAZ2hOGYbO` |
| **Demandeur consulté** | `.fields dd.vat` (result) | `FR 88 898942255` |
| **Hôte / Session TLS / Horloge** (annexe) | `.exchange-meta` | `ec.europa.eu (147.67.34.30:443)` / `TLSv1.3 …` / `Sat, 18 Apr 2026 15:32:01 GMT` |
| **Payload JSON requête/réponse VIES** | `pre.http-log` (annexe) | trace brute, tel que reçue |

Le **GUID** pilote à la fois le lien du QR code (via
[build_watermark.py](build_watermark.py) OU via régénération du SVG QR)
et le lien cliquable sur l'identifiant affiché.

### Étape 2 — Régénérer le QR code (si le GUID change)

Le QR encode `https://vatseal.eu/v/{guid}`. À chaque nouveau GUID :

```bash
python3 -c "
import segno
guid = '7c9e6ab3-4f2d-4c1a-9e8b-2f5a6d8c3b19'
segno.make(f'https://vatseal.eu/v/{guid}', error='m').save(
    'test/pdf_build/img/qr-verif.svg',
    kind='svg', scale=10, border=4,
    dark='#0A172C', light=None, svgns=True, nl=False,
)"
```

Conditions actuelles (calibrées pour le layout) :
- EC-M (15 %) + mode byte → V4 (33 modules utiles + 8 quiet zone)
- Couleur navy `#0A172C` sur card verte CSS (`.header-qr { background: var(--green); }`)
- Taille physique 28mm — réglable dans [styles.css](templates/styles.css) si besoin

### Étape 3 — Régénérer le filigrane (couche forensique)

Ligne répétée en fond de page. **À relancer à chaque changement de payload**
pour que le filigrane colle aux valeurs affichées :

```bash
python -m test.pdf_build.build_watermark --mode text --text VATSeal \
    --vies-date 2026-04-18 --vies-time 15:32 \
    --vat FR88898942255 \
    --vies-id WAPIAAAAZ2hOGYbO \
    --vat-checked BE0417497106 \
    --status VALID \
    --color '#22C27A' --opacity 0.06 --tile 45
```

Résultat : `VATSeal#20260418H1532#FR88898942255#WAPIAAAAZ2hOGYbO#BE0417497106#VALID#`
tuilé en diagonale horizontale sur toute la surface @page. Les tirets/espaces/
deux-points sont strippés, `H` fait office de délimiteur date/heure.
Voir section "Filigrane de contenu" plus haut pour le rationale sécurité.

### Étape 4 — Générer le PDF/A-2b

```bash
# Pipeline par défaut (zéro AGPL) : WeasyPrint + pikepdf/fontTools
python -m test.pdf_build.pipeline
```

Produit dans [test/output/](../output/) :
- `<ts>_01_weasyprint.pdf` — sortie WeasyPrint brute (1 finding veraPDF)
- `<ts>_02_final.pdf` — après fix hmtx + brand + full rewrite, **0 finding**

Dernière ligne de la sortie = la validation veraPDF (`Conforme : True`).
Itération rapide sans re-valider : `--skip-verify`.

### Étape 5 — Signer avec la TSA Sectigo qualifiée

```bash
python -m test.tsa.tsa_prototype timestamp \
    test/output/<ts>_02_final.pdf --tsa sectigo-q
```

Produit `<ts>_sectigo-q_<ts>_02_final.pdf` avec :
- DocTimeStamp PAdES-B-LT, SHA-384, horodaté par Sectigo Qualified Signer #3 (ES)
- LTV embarqué (DSS peuplé : chaîne + CRLs + OCSP → vérifiable après
  expiration du cert TSA)
- Cartouche visible bas-gauche charte VATSeal (cliquable → popup Adobe)
- Scan binaire automatique post-signature — exit 3 si fuite détectée

### Étape 6 — Vérifier la signature + qualification eIDAS

```bash
python -m test.tsa.tsa_prototype check \
    test/output/<ts>_sectigo-q_<ts>_02_final.pdf
```

Sortie attendue :
```
intact       : True
valide       : True
signed_time  : 2026-04-18 22:25:53+00:00
hash alg     : sha384
TSA cert     : Common Name: Sectigo Qualified Time Stamping Signer #3, …
eIDAS        : ✓ qualifié EUTL — Sectigo (Europe) SL (ES), granted depuis 2021-05-05
résultat     : VALID
```

Le lookup EUTL est fait par le module [test/eutl/](../eutl/) — snapshot
local du LOTL + 27 TL nationales, rafraîchi via `fetch_tsa_roots.py`.

### Résumé d'une passe complète

```bash
# (pré-requis : payload édité dans attestation.html)

python3 -c "import segno; segno.make('https://vatseal.eu/v/<guid>', error='m').save(
    'test/pdf_build/img/qr-verif.svg', kind='svg', scale=10, border=4,
    dark='#0A172C', light=None, svgns=True, nl=False)"

python -m test.pdf_build.build_watermark --mode text \
    --vies-date <YYYY-MM-DD> --vies-time <HH:MM> \
    --vat <demandeur> --vat-checked <tiers> \
    --vies-id <WAPI...> --status <VALID|INVALID> \
    --color '#22C27A' --opacity 0.06 --tile 45

python -m test.pdf_build.pipeline
python -m test.tsa.tsa_prototype timestamp test/output/<ts>_02_final.pdf --tsa sectigo-q
python -m test.tsa.tsa_prototype check    test/output/<ts>_sectigo-q_*_02_final.pdf
```

À industrialiser en V2 via une fonction `build_attestation(payload) -> Path`
qui orchestre les 5 étapes et prend le payload VIES directement en entrée
(cf. limite V1 §1).

### Optionnel : chaîne héritage gs + qpdf (AGPL, à ne pas utiliser en prod)

```bash
docker compose build pdftools     # une fois
python -m test.pdf_build.pipeline --with-gs
```

Cf. section "Mode héritage" pour le contexte licence.

## Layout du module

```
pdf_build/
├── README.md                   ← ce fichier
├── docker-compose.yml          ← services verapdf (obligatoire) + pdftools (optionnel)
├── Dockerfile.pdftools         ← alpine + gs + mupdf-tools + qpdf (chaîne --with-gs)
├── render.py                   ← WeasyPrint en mode pdf_variant='pdf/a-2b'
├── pipeline.py                 ← orchestration (2 stages défaut, 5 stages --with-gs)
├── build_watermark.py          ← génère img/watermark.svg (couche forensique)
├── verify.py                   ← client Python pour veraPDF REST
└── templates/
    ├── attestation.html        ← template statique (V1 : payload VIES hardcodé)
    └── styles.css              ← charte VATSeal (Space Grotesk 400/700,
                                  Space Mono 400/700 pour l'annexe HTTP,
                                  navy #0A172C, green #22C27A)

Ressources voisines :
../icc/sRGB-v4.icc              ← profil ICC sRGB v4 (utilisé uniquement en
                                  mode --with-gs ; WeasyPrint embarque son
                                  propre ICC en natif)
../icc/PDFA_def.ps              ← prefix PostScript gs (mode --with-gs)

../fonts/Space-Grotesk/         ← TTF regular + bold
../fonts/Space-Mono/            ← WOFF2 regular + bold (fontsource/jsdelivr)
```

## Endpoints veraPDF utiles

- `http://localhost:8080/swagger` — doc Swagger interactive
- `http://localhost:8080/api/profiles/ids` — liste des profils (2b, 2u, 3u, ua1…)
- `POST http://localhost:8080/api/validate/2b` — multipart `file=@attestation.pdf`
- `http://localhost:8080/` — UI web (drag & drop d'un PDF, rapport visuel)

## Patterns dev vs prod

### Dev (ce module)

- **`docker compose run --rm pdftools`** par call (overhead ~800 ms spawn)
- Compose + volume mount `../output:/work` pour que les PDF produits par
  WeasyPrint (host) soient lisibles par gs (container)
- Itération manuelle : 1 PDF par commande → overhead spawn invisible

### Dev intensif — `docker compose exec`

Si un jour tu génères 50+ PDFs d'affilée (tests E2E locaux), ajouter à
`pdftools` dans [`docker-compose.yml`](docker-compose.yml) :
```yaml
command: sleep infinity
restart: unless-stopped
```
Puis `docker compose up -d pdftools` une fois + `docker compose exec pdftools gs ...`
→ overhead ~50 ms par call au lieu de 800 ms.

### Prod (pas dans ce module, anticipation)

Le worker RabbitMQ/Celery a juste besoin de Python + libs natives WeasyPrint.
Pas de binaires externes à spawn par job, tout reste in-process :

```dockerfile
# Dockerfile du worker VATSeal prod (esquisse)
FROM python:3.12-slim
RUN apt-get install -y libpango-1.0-0 libcairo2 libgdk-pixbuf-2.0-0
RUN pip install weasyprint pikepdf fonttools pyhanko requests
# … code Celery du worker
```

Aucune licence AGPL. veraPDF **reste** un service séparé (JVM), joignable
via HTTP — utilisé pour spot-checks sur un échantillon de prod, pas par
attestation.

Ratio attendu en prod : **estimation à benchmarker** — ~200-500 attestations/s
par worker si on extrapole depuis le coût CPU de pikepdf/fontTools/pyHanko
seuls. En pratique le point limitant sera très probablement **WeasyPrint** :
sur un HTML complexe avec plusieurs fonts et du layout non trivial (comme
notre attestation), il peut descendre à 20-50/s sur un core moderne. À
mesurer avant de dimensionner l'infra prod. TODO : script de benchmark
(`python -m test.pdf_build.bench --n 1000 --workers 4`) à ajouter le jour
où on attaque le sizing.

## Le point inattendu : signature préserve PDF/A-2b

Hypothèse initiale : l'ajout d'une signature PAdES via `tsa_prototype.py`
(pyHanko incremental update) casserait la conformité PDF/A-2b.

**Vérifié faux** sur ce pipeline :
- PDF post-finalize (pikepdf/fontTools) : 144/144 rules OK, 17591/17591 checks OK
- PDF post-signature Sectigo-q : 144/144 rules OK, **18517/18517 checks OK**
- Les ~920 checks supplémentaires sont les contrôles PAdES / DSS / signature
  widget que veraPDF valide automatiquement

pyHanko en mode `DocTimeStamp PAdES-B-LT` avec `validation_context` peuplé
respecte l'**appendice B de ISO 19005-2** (§6.8 "Digital signatures in PDF/A").
La DSS (Document Security Store) et le widget de signature sont ajoutés dans
des structures que veraPDF reconnaît comme conformes.

→ La livraison produit : **PDF/A-2b + horodatage qualifié eIDAS + LTV,
validé zero-finding**. Pas besoin de livrer deux fichiers (archival vs signé).

## Adobe AIC (Appearance Integrity Check) — findings

Quand un utilisateur ouvre le PDF signé dans Adobe Reader, clique sur la
signature dans le panneau Signatures puis « Cliquer pour afficher cette
version » → « Afficher le rapport », Adobe lance un **Appearance Integrity
Check** qui peut remonter des codes informatifs. Ces codes **n'invalident
pas** la signature cryptographique (Adobe confirme par ailleurs « La
signature est VALABLE, le document n'a pas été modifié ») mais peuvent
alarmer un lecteur final non initié.

### Codes rencontrés sur notre sortie

| Code | Libellé Adobe FR | Cause identifiée | Statut |
|------|------------------|------------------|--------|
| 1002 | « Le commentaire ou le champ de formulaire peut changer » | `/Link` annotations (WeasyPrint rend les `<a href>` comme /Link avec /A /URI) — Adobe les classe "commentaires" | **Fixé** — strip dans `run_pikepdf_finalize` |
| 1008 | « Type d'action désactivé : URI » | Actions `/A /URI` sur ces mêmes /Link — Adobe les classe "actions masquées" | **Fixé** — strip en même temps que 1002 |
| 4000 | « Contenu PDF non reconnu » | Intrinsèque à la signature PAdES générée par pyHanko | **Non fixable sans forker** — documenté |

### Campagne d'isolation (2026-04-19)

Outil : [aic_isolate.py](aic_isolate.py) génère des variantes pré-signature
en strippant différentes features, chacune est ensuite horodatée via
`tsa_prototype timestamp` et ouverte dans Adobe pour noter les codes AIC.

| Variante | Strip | Codes AIC observés |
|----------|-------|--------------------|
| v0_baseline | aucun | 4000, 1002, 1008 |
| v1_no_links | /Link annotations | **4000 seul** — confirme /Link = 1002+1008 |
| v2_no_outlines | /Outlines | 4000, 1002, 1008 — /Outlines n'est pas en cause |
| v3_no_links_no_outlines | /Link + /Outlines | 4000 seul |
| v5_no_visible | widget signature invisible (pas de /AP custom) | 4000 seul — cartouche charte pas en cause |
| v6_no_ltv | `--no-ltv` (pas de /DSS) | 4000 seul — /DSS pas en cause |
| v7_no_esic | monkeypatch `_ensure_esic_ext` → pas de /Extensions /ESIC | 4000 seul — extension ETSI PAdES pas en cause |
| v8_vendor_fix | `VENDOR = "VATSeal / Opernia SAS"` (cohérence /Info ↔ XMP) | 4000 seul — cohérence metadata pas en cause |

Les variantes v0→v4 sont générées via `aic_isolate.py`. Les variantes
v5→v8 ont été produites par de petits scripts ad-hoc qui appelaient
`PdfTimeStamper` directement en by-passant `cmd_timestamp` pour désactiver
une feature à la fois (widget invisible, `--no-ltv`, monkeypatch de
`_ensure_esic_ext`, correction du `VENDOR` de pyHanko). Non conservés —
à régénérer si besoin de re-trianguler.

### Conclusion technique sur 4000

Après avoir éliminé : `/Link`, `/Outlines`, `/AP` custom, `/DSS`,
`/Extensions /ESIC`, cohérence `/Info` ↔ XMP — le **4000** reste déclenché.
Il persiste donc sur un artefact structurel **intrinsèque à la signature
pyHanko** : vraisemblablement le widget signature (`/Subtype /Widget`
`/FT /Sig` `/V /DocTimeStamp`) ou la façon dont pyHanko re-sérialise le
XMP en incremental update (attribut `x:xmptk`, ré-ordonnancement des
`rdf:Description`).

Corriger 4000 demanderait de forker pyHanko ou de passer à une autre lib
de signature PAdES. Coût disproportionné pour un warning informatif qui
n'apparaît qu'après deux clics dans Adobe Reader et ne remet pas en
cause la validité cryptographique de la signature.

### Décision produit

- **1002 + 1008 corrigés** (strip /Link pré-signature). Coût UX : URL
  plus cliquable sur le PDF mais reste affichée en texte et scannable
  via le QR. Bénéfice : deux codes sur trois disparaissent du rapport AIC.
- **4000 documenté** comme limite connue dans la FAQ
  [vatseal-www](../../../../vatseal-www/src/app/data/faq.py) (catégorie
  « Technique & fiabilité »). Réponse : warning d'affichage Adobe, la
  signature cryptographique reste VALABLE (cf. texte principal du
  même dialogue Adobe).

## Limites V1 actuelles

### 1. Template statique — payload VIES hardcodé

[attestation.html](templates/attestation.html) contient en dur le payload
KERN & LIGA → Anheuser-Busch BE. **Fix V2** : introduire Jinja2 +
dataclass `AttestationData`, rendre `render_html(data)` appelé depuis le
client VIES réel. **Effort** : ~1-2h quand la V1 visuelle est figée.

### 2. ~~Font mono non embed~~ — RÉSOLU

Space Mono (OFL, ~16 KB × 2 WOFF2) embarquée via `@font-face` pour l'annexe
HTTP. Plus de dépendance aux fonts système Courier.

### 3. ~~Signature casse PDF/A-2b~~ — RÉSOLU

Faux problème. pyHanko + DocTimeStamp PAdES-B-LT préservent la conformité
(validé 0 finding post-signature).

### 4. ~~Qualification eIDAS offline (EUTL snapshot)~~ — IMPLÉMENTÉ

Module dédié [test/eutl/](../eutl/) qui télécharge + parse + vérifie le LOTL
et les 27 TL nationales (ETSI TS 119 612). Intégré à `tsa_prototype check`
qui affiche maintenant :

    eIDAS : ✓ qualifié EUTL — Sectigo (Europe) SL (ES), granted depuis 2021-05-05

V1 inclut la vérification XMLDSig du LOTL contre un trust anchor pinné (à
cross-checker vs OJEU avant prod). Une page publique vatseal-www consomme
le snapshot pour affichage grand public.

Limites restantes documentées dans [test/eutl/README.md](../eutl/README.md).

### 5. Key Usage contrainte — pas de "vraie" signature Opernia SAS

Le cert TSA Sectigo porte `extKeyUsage = id-kp-timeStamping` (RFC 5280) qui
**restreint** sa clé privée à signer des tokens TSA uniquement. **Impossible**
de l'utiliser pour signer le document en tant qu'émetteur Opernia SAS.

Conséquence : on prouve **intégrité + date certaine**, pas l'**identité de
l'émetteur**. Pour une signature d'identité complète (PAdES-B-LTA avec cert
d'Opernia), il faudrait acheter un **qualified e-seal certificate** auprès
d'un QTSP (~100-500 €/an selon format remote HSM vs carte à puce).

**Choix de conception actuel** : l'identité VATSeal est portée par
(a) le domaine TLS `vatseal.eu`, (b) les métadonnées `/Producer` du PDF,
(c) le GUID unique du document. Approche "issuer = service" acceptable
en V1, à réévaluer si un client ou un auditeur conteste.

### 6. Pipeline in-memory (prod-shaped) — TODO

Aujourd'hui le pipeline écrit 3 intermédiaires sur disque
(`01_weasyprint.pdf`, `02_final.pdf`, `<tsa>_sectigo-q_*.pdf`) + les SVG
QR et filigrane dans [img/](img/). Choix délibéré pour que chaque étape
soit inspectable en cas de régression **en dev**. En prod, tout doit
rester en `BytesIO` :

- **QR + filigrane** : `segno.save(BytesIO, kind='svg', …)` / retour de
  string dans `build_watermark.build()` au lieu de `out.write_text(...)`
- **WeasyPrint** : `HTML(string=rendered_html, url_fetcher=f).write_pdf()`
  retourne `bytes`. Le `url_fetcher` custom sert les assets virtuels
  (QR, filigrane, fonts, logo, icon) depuis un cache mémoire pré-chargé
  au boot du worker.
- **pikepdf** : `pikepdf.open(BytesIO)` → `pdf.save(BytesIO)`
- **pyHanko** : déjà file-like, `IncrementalPdfFileWriter(BytesIO)`

**Gains** : ~5-6 syscalls évités par attestation, filesystem conteneur en
read-only possible (hardening sec), pas de nettoyage `/tmp`, pas de
collision en concurrent, ratio attesté/core attendu à la hausse.

**À faire en parallèle du §1** (template Jinja + dataclass) — les deux
changements sont couplés : le dataclass `AttestationData` feed à la fois
le rendu HTML et les `make_qr_svg(guid)` / `make_watermark_svg(fields)`.

**Cible** : `build_attestation(payload: AttestationData) -> bytes`
orchestrant les 5 étapes sans aucun I/O disque. **Une seule écriture
terminale** au choix de l'appelant :

```python
pdf_bytes = build_attestation(payload)

# Option A — S3 prod (courant)
s3.put_object(Bucket='vatseal-attestations',
              Key=f'{payload.guid}.pdf',
              Body=pdf_bytes,
              ContentType='application/pdf')

# Option B — local/NFS (dev, audit, export)
Path(f'/var/vatseal/{payload.guid}.pdf').write_bytes(pdf_bytes)
```

Aucun `/tmp`, aucun fichier intermédiaire. Le worker peut tourner avec
`readOnlyRootFilesystem: true` côté k8s. Tests locaux à faire avant prod
pour valider que la conformité veraPDF reste identique à la chaîne
disque actuelle.

## Références

- **ISO 19005-2:2011** (PDF/A-2) — texte normatif des règles PDF/A
- **ETSI EN 319 142-1** (PAdES) — signatures PDF Advanced Electronic
- **ETSI TS 119 612** (TSL) — format de l'EUTL
- **RFC 3161** — horodatage TSA
- **RFC 5280** — profil X.509 (extKeyUsage, extensions)
- [veraPDF project](https://verapdf.org/) — validateur de référence ISO 19005
- [WeasyPrint PDF/A docs](https://doc.courtbouillon.org/weasyprint/stable/api_reference.html)
- [pikepdf docs](https://pikepdf.readthedocs.io/) — wrapper Python libqpdf
- [fontTools docs](https://fonttools.readthedocs.io/) — parsing/édition TTF/OTF
- [Ghostscript PDF/A switches](https://ghostscript.com/docs/current/VectorDevices.htm#PDFA) — mode héritage `--with-gs` uniquement
- [Compact-ICC-Profiles](https://github.com/saucecontrol/Compact-ICC-Profiles) — sRGB v4 utilisé en mode `--with-gs`
