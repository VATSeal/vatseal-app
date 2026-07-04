# Récap pricing QTSPs EUTL (horodatage qualifié)

Compilation issue de la liste **EUTL** (List Of Trusted Lists publiée par la Commission UE) des **Qualified Trust Service Providers** offrant un service **QTST** (`http://uri.etsi.org/TrstSvc/Svctype/TSA/QTST`) au statut `granted`.

**Scope de recherche** :
- 150 services QTST granted dans l'EUTL, dédupliqués en 142 TSPs uniques
- 34 entités non-commerciales exclues (gouvernements, ordres notariaux, banques, ministères, etc.)
- **108 providers commerciaux** listés individuellement ci-dessous
- **~30 providers** avec recherche approfondie et pricing public vérifié
- **~78 providers** listés avec fiche minimale (à re-explorer si besoin)

Sources : recherches web publiques fin avril 2026. Les prix sont **susceptibles de changer** — toujours vérifier auprès du provider avant contractualisation.

---

## 🏆 TOP 3 des offres les plus intéressantes pour VATSeal

### 1. [SK ID Solutions (EE)](ee-sk-id-solutions-as.md) — **meilleur prix volume public UE**
- **0,006 €/stamp** à 500 k/mois (fee plancher 3 000 €/mois)
- 5 paliers publics clairs ; modèle min-commit mensuel
- RFC 3161, unique QTSP estonien
- ⚠️ Le fee plancher décourage les faibles volumes

### 2. [Datasure (FR)](fr-datasure.md) — **tarification publique la plus détaillée + API PAdES directe**
- **Setup 199 € one-shot** + 2 modèles au choix :
  - Consumption : 49 €/mois + 0,15 → 0,03 €/jeton dégressif mensuel
  - Pack annuel prépayé : 10k (550 €) → 500k (15 000 €), soit **0,030 €/jeton** à 500k
- **Seul QTSP à exposer une API PAdES directe** publique (vs simple RFC 3161)
- Idéal pour startups qui veulent un tarif transparent et une intégration simple

### 3. [Certigna (FR) — Dhimyotis](fr-certigna.md) — **meilleur rapport qualité/prix ANSSI**
- Packs annuels publics : 100 (36 €), 500 (89 €), 2 000 (269 €), 10 000 (809 €)
- **0,081 €/jeton** sur le pack 10 k
- **Qualifié ANSSI** (double qualification RGS + eIDAS) — souveraineté FR
- API dédiée documentée, politique d'horodatage publique

---

## 💰 Pricing public vérifié — table synthétique

| QTSP | Territoire | Model | €/stamp min | Setup | Free tier |
|------|:---:|---|---:|:---:|:---:|
| [ZealiD](se-zealid-ab.md) | SE | Abo mensuel (QES+QTS bundle) | FREE 1 QES/mois | 0 € | ✓ 1 QES/mois |
| [Uanataca](es-uanataca-s-a.md) | ES/IT | Pay-per-use, API gratuites | non affiché | 0 € | ~ (trial API) |
| [Viafirma](es-viafirma-s-l.md) | ES | Inclus gratuit dans cloud signature | gratuit bundle | 0 € | ✓ |
| [SK ID Solutions](ee-sk-id-solutions-as.md) | EE | Min-commit mensuel 5 tiers | **0,006 €** @ 500k | 0 € | ✗ |
| [Datasure](fr-datasure.md) | FR | Conso mensuel OU pack annuel | **0,03 €** @ 500k/an | **199 €** | ✗ |
| [Certigna](fr-certigna.md) | FR | Packs annuels 4 tailles | **0,081 €** @ 10k | 0 € | ✗ |
| [InfoCert](it-infocert-s-p-a.md) | IT | Packs 7 tailles | 0,120 € @ 20k | 0 € | ✗ |
| [Namirial](it-namirial-s-p-a.md) | IT | Packs 4 tailles + custom | ~0,15 € | 0 € | ✗ |
| [Aruba (ArubaPEC)](it-aruba-posta-elettronica-certificata-s-p-a.md) | IT | Packs 4 tailles | 0,15 € @ 2k | 0 € | ✗ |
| [GLOBALTRUST](at-e-commerce-monitoring-gmbh.md) | AT | Packs annuels 2 tailles + best-price guarantee | 0,17 € @ 10k/an | 0 € | ✗ |
| [Penneo](dk-penneo-a-s.md) | DK | Abo mensuel (signature bundle) | bundle | 0 € | ✗ |
| [Universign/Signaturit](fr-cryptolog-international.md) | FR | Abo à partir de 49 €/an | bundle | 0 € | ✓ trial |
| [Lex Persona (Goodflag)](fr-lex-persona.md) | FR | Abo à partir de 42 €/mois | bundle | 0 € | ✗ |
| [Docusign France](fr-docusign-france.md) | FR | API plans 552 €/an→5299 €/an | bundle | 0 € | ✗ |
| [Yousign](fr-yousign.md) | FR | API plans 104 €/mois+ | bundle | 0 € | ✗ |

---

## 🔒 Providers "contact sales only" intéressants

Positionnement grands comptes, pricing caché. À considérer si contrat cadre possible :

| QTSP | Territoire | Notes |
|------|:---:|---|
| [D-Trust (Bundesdruckerei)](de-d-trust-gmbh.md) | DE | Vérif 30 ans, DCF77, public/gov DE |
| [Certinomis (Docaposte/La Poste)](fr-docaposte-certinomis.md) | FR | RGS + eIDAS, 24/7, 4 tiers volume |
| [Worldline France](fr-worldline-france.md) | FR | Groupe paiements, ex-Atos, grands comptes |
| [Swisscom Trust Services](at-swisscom-it-services-finance-s-e.md) | AT | Premium, Java/C# SDK, banking/finance |
| [Signicat](no-signicat-as.md) | NO | Licorne identité, dev docs publiques, QTSA add-on |
| [GlobalSign](be-globalsign-nv-sa.md) | BE | GMO Group, AATL + eIDAS + Code Signing |
| [Sectigo (Europe)](es-sectigo-europe-sl.md) | ES | Endpoint public, ex-Comodo |
| [DigiCert Europe](nl-digicert-europe-netherlands-b-v.md) | NL | Précision ±1 s UTC, global |
| [Certum (Asseco)](pl-asseco-data-systems-s-a.md) | PL | 2 milliards de stamps émis, horloge atomique |
| [MULTICERT](pt-multicert-servicos-de-certificacao-electronica-.md) | PT | 10 ans validité warranty |

---

## 📋 Angles de comparaison pour VATSeal

### Self-service + API dev-friendly (pour MVP)
1. **Datasure (FR)** — tarification publique claire + API PAdES directe
2. **Uanataca (ES/IT)** — APIs gratuites, pay-per-use, pas de setup
3. **Certigna (FR)** — packs publics, politique d'horodatage publique
4. **SK ID Solutions (EE)** — pricelist transparente
5. **Signicat (NO)** — dev docs publiques (sandbox free, contract pour prod)

### Volume haut (> 100 k/mois)
1. **SK ID Solutions** — 0,006-0,010 €/stamp
2. **Datasure** — 0,03 €/stamp+ dégressif
3. **Certigna** — 0,081 €/jeton à 10k/an
4. **InfoCert** — 0,120 € à 20k

### Rotation multi-pays (robustesse EUTL)
- FR : Certigna + Datasure + Lex Persona (tous ANSSI)
- IT : Aruba + InfoCert + Namirial (marché le plus concurrentiel)
- ES : Sectigo + Uanataca (APIs publiques)
- EE : SK ID Solutions (unique)
- DE : D-Trust (gov-grade)

### Souveraineté française (ANSSI)
1. **Certigna** — ANSSI + eIDAS, politique d'horodatage publique
2. **Docaposte Certinomis** — RGS + eIDAS, La Poste
3. **Lex Persona (Goodflag)** — eIDAS EN 319 421 + ANSSI
4. **Datasure** — PSCO français avec API moderne
5. **MailStone** — eIDAS PSHE ANSSI (niche traçabilité emails)

### Free tiers / entry
- **ZealiD** : 1 QES + QTS gratuit/mois (pour dev & tests)
- **Viafirma** : timestamp gratuit dans cloud signature
- **Universign/Signaturit** : free trial (apps.universign.com/start/create)
- **Uanataca** : APIs gratuites (crédits à charger)
- **GLOBALTRUST** : pas de free tier mais best-price guarantee + 10 %

---

## 🧭 Recommendation shortlist VATSeal

Pour la rotation TSA dans le pipeline PDF/A de VATSeal, **3 candidats self-service + 1 backup premium** :

1. **Certigna** (FR, ANSSI) — pricing public, 10 k jetons = 809 €/an, API doc publique → candidat #1 si souveraineté FR prioritaire
2. **Datasure** (FR) — modèle pay-per-use modern, tarifs dégressifs clairs → bon complément FR à Certigna
3. **Uanataca** (ES/IT) — free APIs, pay-per-use, dual-listed ES/IT → diversification géo + développeur-friendly
4. **Sectigo (Europe)** (ES) — endpoint public et déjà utilisé dans la stack VATSeal → backup éprouvé

En plus, conserver **SK ID Solutions** comme option scale > 100 k stamps/mois (meilleur €/stamp UE).

---

## 📄 Liste complète par pays

### AT (Autriche)
- [A-Trust GmbH](at-a-trust-gmbh.md)
- [Swisscom IT Services Finance S.E.](at-swisscom-it-services-finance-s-e.md)
- [e-commerce monitoring GmbH (GLOBALTRUST)](at-e-commerce-monitoring-gmbh.md) ⭐

### BE (Belgique)
- [GlobalSign NV/SA](be-globalsign-nv-sa.md)
- [Zetes S.A./N.V.](be-zetes-s-a-n-v.md)

### BG (Bulgarie)
- [BORICA AD (B-Trust)](bg-borica-ad.md)
- [Evrotrust Technologies JSC](bg-evrotrust-technologies-jsc.md)
- [InfoNotary PLC](bg-infonotary-plc.md)
- [Information Services Plc. (StampIT)](bg-information-services-plc.md)
- [eDocs Bulgaria EOOD](bg-edocs-bulgaria-eood.md)

### CZ (République tchèque)
- [First certification authority, a.s. (I.CA)](cz-first-certification-authority-a-s.md)
- [eIdentity a.s.](cz-eidentity-a-s.md)

### DE (Allemagne)
- [D-Trust GmbH](de-d-trust-gmbh.md)
- [DGN Deutsches Gesundheitsnetz Service GmbH](de-dgn-deutsches-gesundheitsnetz-service-gmbh.md)
- [Netcetera Software Services GmbH](de-netcetera-software-services-gmbh.md)
- [SIGN8 GmbH](de-sign8-gmbh.md)
- [Utimaco IS GmbH](de-utimaco-is-gmbh.md)
- [exceet Secure Solutions GmbH](de-exceet-secure-solutions-gmbh.md)

### DK (Danemark)
- [IN Groupe Denmark A/S](dk-in-groupe-denmark-a-s.md)
- [Penneo A/S](dk-penneo-a-s.md) ⭐

### EE (Estonie)
- [SK ID Solutions AS](ee-sk-id-solutions-as.md) ⭐

### EL (Grèce)
- [ADACOM](el-adacom-advanced-internet-applications-s-a.md)
- [BYTE Computer S.A.](el-byte-computer-s-a.md)

### ES (Espagne) — 36 providers
Voir tous les fichiers `es-*.md` dans ce dossier. Highlights :
- [EAD TRUST](es-ead-trust-european-agency-of-digital-trust-s-l.md)
- [Sectigo (Europe) SL](es-sectigo-europe-sl.md) ⭐
- [UANATACA](es-uanataca-s-a.md) ⭐
- [Viafirma](es-viafirma-s-l.md) ⭐

### FR (France) — 12 providers
- [APP SOLUTIONS](fr-app-solutions.md)
- [CLEARBUS](fr-clearbus.md)
- [Certigna](fr-certigna.md) ⭐⭐⭐
- [Cryptolog International (Universign/Signaturit)](fr-cryptolog-international.md)
- [DARVA](fr-darva.md)
- [DATASURE](fr-datasure.md) ⭐⭐⭐
- [Docaposte Certinomis](fr-docaposte-certinomis.md)
- [Docusign France](fr-docusign-france.md)
- [Lex Persona (Goodflag)](fr-lex-persona.md)
- [MailStone TimeStamp](fr-mailstone-timestamp.md)
- [Worldline France](fr-worldline-france.md)
- [Yousign](fr-yousign.md)

### HR (Croatie)
- [AKD d.o.o.](hr-akd-d-o-o.md)

### HU (Hongrie)
- [Magyar Telekom Public Limited Company](hu-magyar-telekom-public-limited-company.md)
- [Microsec](hu-microsec-micro-software-engineering-consulting-.md)
- [NETLOCK](hu-netlock-informatics-and-network-privacy-service.md)

### IT (Italie) — 14 providers (voir `it-*.md`). Highlights :
- [Actalis](it-actalis-s-p-a.md)
- [Aruba PEC](it-aruba-posta-elettronica-certificata-s-p-a.md) ⭐
- [InfoCert](it-infocert-s-p-a.md) ⭐
- [Intesi Group](it-intesi-group-s-p-a.md)
- [Namirial](it-namirial-s-p-a.md) ⭐
- [Uanataca (cross-listed)](it-uanataca-s-a.md) ⭐

### LT (Lituanie)
- [UAB BalTstamp](lt-uab-baltstamp.md)
- [UAB Mit-Soft](lt-uab-mit-soft.md)

### NL (Pays-Bas)
- [DigiCert Europe Netherlands B.V.](nl-digicert-europe-netherlands-b-v.md)

### NO (Norvège)
- [Signicat AS](no-signicat-as.md)
- [Stø AS](no-st-as.md)

### PL (Pologne)
- [Asseco Data Systems (Certum)](pl-asseco-data-systems-s-a.md)
- [ENIGMA](pl-enigma-systemy-ochrony-informacji-sp-z-o-o.md)
- [EuroCert](pl-eurocert-sp-z-o-o.md)

### PT (Portugal)
- [ACIN iCloud Solutions](pt-acin-icloud-solutions-lda.md)
- [DigitalSign](pt-digitalsign-certificadora-digital.md)
- [MULTICERT](pt-multicert-servicos-de-certificacao-electronica-.md)

### RO (Roumanie)
- [AlfaTrust (qtsa.eu)](ro-alfatrust-certification-s-a.md)
- [CENTRUL DE CALCUL](ro-centrul-de-calcul-sa.md)
- [CERTSIGN](ro-certsign-s-a.md)
- [DigiSign](ro-digisign-s-a.md)
- [SIMPLIWORKS (Simplifi)](ro-simpliworks-srl.md)
- [Trans Sped](ro-trans-sped-s-a.md)
- [ZIPPER SERVICES](ro-zipper-services-srl.md)

### SE (Suède)
- [IDnow Trust Services AB](se-idnow-trust-services-ab.md)
- [ZealiD AB](se-zealid-ab.md) ⭐

### SI (Slovénie)
- [EIUS](si-eius-d-o-o.md)
- [HALCOM](si-halcom-d-d.md)
- [Rekono](si-rekono-d-o-o.md)
