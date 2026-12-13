# Commander KESTREL-FC — guide pour 3 cartes

Fichiers prêts :
- `kestrel-fc/kestrel-fc-v4/fabrication/kestrel-fc_gerbers.zip` : les Gerbers (fabrication du PCB)
- `kestrel-fc/kestrel-fc-v4/fabrication/kestrel-fc-pos.csv` : positionnement des composants (assemblage)
- `bom-3-cartes.csv` (ce dossier) : composants pour 3 cartes, MOQ inclus

## Scénario A — JLCPCB fabrique ET soude (recommandé pour le LQFP-64)

1. Compte sur jlcpcb.com → **PCB Quote** → uploader `kestrel-fc_gerbers.zip`
   - 4 couches, 1,6 mm, 5 cartes, ENIG si proposé, couleur au choix (le reste par défaut)
2. Cocher **PCBA** (assemblage) → uploader le BOM (`bom-3-cartes.csv` en retirant les quantités MOQ — mettre la quantité réelle par carte, 1 par ligne) et le fichier de position `kestrel-fc-pos.csv`
3. Vérifier ligne par ligne les correspondances proposées (boîtier, valeur) ; les pastilles de test TP et J1/J2 ne sont pas à assembler
4. **Prix ESTIMÉ (non relevé)** : PCB ~5-8 € + frais fixes d'assemblage ~25 € + composants + ~3 €/carte + port ~20 € → **≈ 120-150 € pour 5 cartes prêtes** (elles fabriquent par 5 minimum)

## Scénario B — JLCPCB fabrique, tu soudes (le moins cher, plus formateur)

1. PCB seul chez JLCPCB : ~5-8 € les 5 + port
2. Composants chez LCSC (lcsc.com → outil BOM ou recherche une à une avec `bom-3-cartes.csv`)
   - Prix ESTIMÉ : **≈ 55-70 €** de composants pour 3 cartes (MOQ inclus, reste des réserves)
3. Il faut une station air chaud pour le LQFP-64 et les SOT

## Composants à choisir soi-même (pas de référence exacte dans la BOM)

| Pièce | Chercher | Critère |
|---|---|---|
| Y1 quartz | « 8MHz 3225 4pin 12pF ±20ppm » | CL = 12 pF (sinon recalculer C24/C25 : C = 2×(CL−4) pF) |
| LED1/LED2 | « LED 0805 verte/bleue » | n'importe laquelle 20 mA |
| F1 | « fuse PTC 1206 1A » | tenue ~1 A |
| L1 | « NR4018T100M » | Taiyo-Yuden, Isat 1,5 A |
| D2/D3 | « SS14 SMA » | Schottky 1 A |

Références principales (MPN à donner à JLC/LCSC) : STM32F405RGT6, W25Q128JV (attention : plusieurs variantes —SIQ/-SIM, prendre SOIC-8 208 mil), TPS54202DDCR, TLV75533PDBVR, USBLC6-2SC6, AO3401A, SMAJ9.0A, GCT USB4105-GF-A (vérifier le stock), JST BM04B/BM05B/BM12B-GHS-TBT.

## Pièges connus

- Vérifier chaque MOQ et multiple sur LCSC (résistances 100, condensateurs 20+, semi-conducteurs 10, connecteurs 5)
- W25Q128 : une offre LCSC a un MOQ de 54 000 (reel industriel) — prendre une autre fiche
- USBLC6 : des clones existent (HXY…) — préférer ST
- USB4105-GF-A : souvent en rupture — le remplaçant -GF-B a un blindage différent (vérifier l'empreinte)

## Hors BOM (à prévoir séparément)

Fiches JST-GH femelles avec fils (4, 4, 5, 12 broches), batterie LiPo 2S + chargeur externe (la carte NE charge pas), 4 vis M2 + entretoises nylon, allumeur + charge pyro (via club Argos), tube de 45 mm intérieur minimum (carte 33×33 → diagonale 42 mm).

**Tous les prix de ce dossier sont des ESTIMATIONS** — les prix réels s'affichent dans les paniers JLCPCB/LCSC au moment de la commande.
