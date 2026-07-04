# VATSeal — Contexte Landing Page

## C'est quoi VATSeal en une phrase

Une entreprise qui vend à des clients B2B en Europe doit prouver que son client est bien assujetti à la TVA **au moment de chaque vente** pour facturer en exonération de TVA. Si elle ne peut pas le prouver lors d'un contrôle fiscal, elle paye la TVA de sa poche — avec pénalités.

VATSeal génère cette preuve automatiquement : une attestation PDF signée, horodatée, liée à chaque facture.

---

## Le problème client

Un DAF ou comptable qui gère des ventes B2B intra-EU se retrouve lors d'un contrôle fiscal à devoir prouver que **chaque** client européen était bien assujetti TVA **au moment de la transaction**. Pas aujourd'hui, pas en fin de mois — au moment de la facture.

Sans outil dédié, il a soit :
- une capture d'écran du site VIES (pas opposable légalement)
- rien du tout (risque maximal)

Le redressement possible : TVA + 40% de pénalité + intérêts de retard. Sur un CA export EU significatif, ça chiffre vite.

---

## Ce que fait VATSeal concrètement

À chaque facture B2B intra-EU émise, VATSeal :
1. Interroge le registre officiel VIES
2. Génère une attestation PDF horodatée et signée cryptographiquement
3. La lie à la facture concernée
4. La stocke de façon inaltérable

En cas de contrôle : le client télécharge son attestation en 30 secondes. Dossier clos.

---

## Pourquoi ne pas le faire soi-même

Parce que la loi exige que l'attestation soit produite par **un tiers indépendant** — l'émetteur de la facture ne peut pas être son propre attesteur. C'est le même principe qu'un commissaire aux comptes. VATSeal engage **sa propre responsabilité légale** sur chaque attestation.

---

## Qui achète

- **Cible principale** : PME et ETI françaises avec des clients B2B en Europe (e-commerce B2B, négoce, SaaS, industrie)
- **Cible technique** : marketplaces et éditeurs de logiciels de facturation qui veulent intégrer la vérification en natif (API)
- **Prescripteurs** : experts-comptables qui recommandent VATSeal à leurs clients

---

## Les prix

| Plan    | Prix         | Vérifs incluses |
|---------|--------------|-----------------|
| Free    | 0€           | 5               |
| PAYG    | 5€/10 crédits | À la carte     |
| Starter | 29€/mois     | 25/mois         |
| Pro     | 79€/mois     | 100/mois        |
| Scale   | 199€/mois    | 500/mois        |
| Enterprise | Sur devis | —              |

Sans engagement. Archive des attestations conservée après résiliation (5€/mois lecture seule).

---

## Ton et positionnement de la landing page

- **Pas un outil IT** — c'est une assurance juridique pour les directions financières
- **Pas de jargon crypto/signature** en avant — parler de "preuve opposable", "dossier de contrôle", "conformité BOFiP"
- **L'ennemi c'est le redressement fiscal**, pas la complexité technique de VIES
- **La confiance vient de la neutralité** : VATSeal n'est pas l'entreprise qui facture, donc son attestation a du poids légal

---

## Arguments commerciaux clés

- **Neutralité du tiers** : l'attesteur ≠ l'émetteur de la facture — exigence BOFiP
- **Preuve par transaction** : même numéro TVA = nouvelle preuve à chaque facture
- **Responsabilité légale distincte** : VATSeal engage sa responsabilité, pas l'entreprise cliente
- **27 registres VIES maintenus** : pannes, changements de format, nouveaux États membres gérés
- **Portail acheteur** : les destinataires peuvent consulter les attestations les concernant
- **Build vs buy** : la neutralité et la responsabilité légale ne s'externalisent pas avec du code interne

---

## Identité visuelle

- Couleur principale : navy `#0F2D6E`
- Couleur accent : vert `#22C27A`
- Logo : bouclier navy, barre top verte, texte "VAT" blanc + "Seal" vert
- Ton visuel : institutionnel, fiable, pas startup tech

---

## Sections existantes de la landing page

1. **Hero** — accroche + CTA principal
2. **Calculateur de risque fiscal** — interactif, basé sur le CA export EU
3. **Bundle de preuve en 6 éléments** — ce que contient chaque attestation
4. **Matrice comparative** — valeur probatoire VATSeal vs alternatives
5. **Bases légales** — CGI 262 ter, BOFiP, Directive 2018/1910/CE, eIDAS, CJUE
6. **Pricing cards** — les 6 paliers
7. **FAQ accordion**
8. **API snippet** — pour les profils intégrateurs

---

## Références légales à mentionner (sans en faire trop)

CGI art. 262 ter I · BOFiP · Directive 2018/1910/CE · eIDAS art. 25 & 41 · Jurisprudence CJUE (C-285/09, C-80/16 FKF, C-639/24 Flo Veneer)