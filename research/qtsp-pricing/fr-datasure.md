# DATASURE

- **Trade name**: —
- **Territory (EUTL)**: FR
- **Website**: https://www.datasure.net
- **QTST service page**: https://www.datasure.net/services/horodatage-electronique-qualifie-eidas/ — tarifs : https://www.datasure.net/services/horodatage-electronique-qualifie-eidas/tarifs-horodatage-qualifie/ — API : https://www.datasure.net/services/horodatage-electronique-qualifie-eidas/api/

## Commercial offer for qualified timestamping

### Setup fee obligatoire
- **TSA-SETUP-PU** : **199 € one-shot** (1 organisation, 1 user API/Web, support lun-ven 9h-12h30 / 13h30-17h)

### Option 1 — Abonnement Consumption (pay-per-use mensuel dégressif)
- **49 €/mois** d'abonnement (1 orga, 1 user API, ≤ 2 TS/s, SLA 99,00 %)
- Plus consommation mensuelle dégressive :

| Tranche mensuelle | €/jeton |
|-------------------|--------:|
| 1 – 1 000         | 0,15 €  |
| 1 001 – 3 000     | 0,10 €  |
| 3 001 – 10 000    | 0,04 €  |
| 10 001 +          | 0,03 €  |

Exemple 15 000 jetons/mois : 49 + 1 000×0,15 + 2 000×0,10 + 7 000×0,04 + 5 000×0,03 = **780 €/mois HT** (setup 199 € en sus le premier mois).

### Option 2 — Packs annuels prépayés (pas d'abonnement)

| Volume  | €/jeton | Total annuel |
|---------|--------:|-------------:|
| 10 000  | 0,055 € | 550 €        |
| 25 000  | 0,050 € | 1 250 €      |
| 50 000  | 0,045 € | 2 250 €      |
| 100 000 | 0,040 € | 4 000 €      |
| 250 000 | 0,035 € | 8 750 €      |
| 500 000 | 0,030 € | 15 000 €     |
| > 500k  | Contact sales |        |

Reliquat reportable N+1 si on re-commande le même pack ou supérieur.

### Premium License (add-on)
- Jusqu'à 10 TS/s, SLA 99,50 %, environnement pré-prod dédié, accès API premium
- Prix sur demande

## Integration / API
- **RFC 3161** haute dispo
- **API HTTP simple** pour horodater des PDF en **PAdES** direct (rare côté QTSP)
- API documentées : certificat de fonctionnement, recherche token, création hash-based ou file-based

## Notes
- PSCO français avec **la tarification publique la plus détaillée de tous les QTSPs EUTL** : setup + 2 modèles (conso vs pack annuel) + premium.
- **Setup 199 € à budgéter** — seul provider de la liste à afficher un setup explicite côté self-service.
- Pack annuel **500k à 0,030 €/jeton** = très compétitif hors SK ID Solutions (qui exige fee plancher mensuel).
- **Seul QTSP à exposer publiquement une API PAdES directe** (vs simple RFC 3161).

## Sources
- [Datasure — Tarifs horodatage qualifié](https://www.datasure.net/services/horodatage-electronique-qualifie-eidas/tarifs-horodatage-qualifie/)
- [Datasure — Horodatage qualifié eIDAS](https://www.datasure.net/services/horodatage-electronique-qualifie-eidas/)
- [Datasure — API](https://www.datasure.net/services/horodatage-electronique-qualifie-eidas/api/)
