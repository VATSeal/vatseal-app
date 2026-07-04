# Sectigo (Europe) SL

- **Trade name**: SECTIGO
- **Territory (EUTL)**: ES
- **Website**: https://www.sectigo.com
- **QTST service page**: https://www.sectigo.com/resource-library/time-stamping-server — eIDAS hub : https://www.sectigo.com/eidas-products

## Commercial offer for qualified timestamping
**Pas de pricing public** pour l'offre QTST eIDAS.
- CPS eIDAS : https://www.sectigo.com/eidascps
- TSPPS PDF : https://sectigo.com/uploads/files/Sectigo_eIDAS_TSPPS_v1.0.8.pdf
- DS PDF : https://www.sectigo.com/uploads/legal/eIDAS/Sectigo_eIDAS_TSA_DS_v1.0.3.pdf

**Endpoint public RFC 3161 qualifié** :
```
http://timestamp.sectigo.com/qualified
```

- SLA : 24×7 / 99,9 % dispo annuelle
- Conforme ETSI EN 319 421 + EN 319 422 + RFC 3161

## Integration / API
- RFC 3161 HTTP standard
- Endpoint qualifié public : http://timestamp.sectigo.com/qualified (usage commercial sous contrat)

## Notes
- Ex-Comodo CA. Entité ES supervisée eIDAS via filiale Sectigo (Europe) SL.
- Le TSA brand Sectigo publie un endpoint qualifié, usage souvent bundlé avec Code Signing.
- Pour VATSeal : déjà utilisé dans la stack VATSeal selon code repo (voir sectigo-q_tsu).

## Sources
- [Sectigo TSPPS v1.0.8 PDF](https://sectigo.com/uploads/files/Sectigo_eIDAS_TSPPS_v1.0.8.pdf)
- [Sectigo eIDAS Products](https://www.sectigo.com/eidas-products)
- [Sectigo CPS Repository](https://www.sectigo.com/eidascps)
