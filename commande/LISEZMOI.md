# Commander KESTREL-FC — guide pour 3 cartes

**Décision du 13.12 : scénario B choisi par l'auteur (PCB JLCPCB nu + assemblage maison + composants LCSC).**

Fichiers prêts :
- `kestrel-fc/kestrel-fc-v4/fabrication/kestrel-fc_gerbers.zip` : les Gerbers (fabrication du PCB)
- `lcsc-3-cartes.csv` (ce dossier) : panier LCSC pour 3 cartes — **numéros C vérifiés via la correspondance JLC du 13.12** pour 24 lignes, 12 lignes « à chercher » avec critères
- `jlc-bom.csv` / `jlc-cpl.csv` : au format JLCPCB si on repasse plus tard en assemblage usine
- `bom-3-cartes.csv` : le détail par référence (MOQ inclus)

## Étape 1 — JLCPCB (PCB seul + pochoir)

1. jlcpcb.com → **PCB Quote** → uploader `kestrel-fc_gerbers.zip`
2. Options : **4 couches**, 1,6 mm, 5 cartes, finition ENIG (recommandé pour les fines pastilles du LQFP), couleur libre
3. **Ajouter le pochoir (stencil)** dans la commande (~5-9 €) : quasi indispensable pour étaler la pâte à souder sur les 0603/LQFP à l'air chaud
4. Prix estimé : **~8-15 € + port** (avec pochoir)

## Étape 2 — LCSC (composants) — IMPORT EN UN CLIC

1. Va sur **lcsc.com/bom** (outil « BOM Tool » / « Copy & Paste » en haut du site)
2. Clique **Upload BOM File**, choisis **`lcsc-import.csv`** (ce dossier) — 23 lignes, les MPN déjà vérifiés via la correspondance JLC du 13.12, quantités pour 3 cartes (MOQ inclus)
3. LCSC affiche la correspondance (normalement directe, ce sont de vrais numéros fabricant) → **Add all to cart**
4. Ajoute ensuite les **12 lignes manuelles** (pas de MPN confirmé) une par une, avec les critères de `lcsc-3-cartes.csv` :

| Pièce | Chercher | Critère |
|---|---|---|
| LED1 verte | `XL-2012UGC` | même série que la bleue (XL-2012UBC), juste verte |
| U3 USBLC6-2SC6 | `USBLC6-2SC6` | prends la fiche **STMicroelectronics**, pas un clone |
| U1 TPS54202 | `TPS54202DDCR` | fiche Texas Instruments |
| SW1/SW2 | `PTS810` | bouton SMD 4 pastilles (pas de traversant !) |
| F1 | `PTC 1206 1A` | fusible réarmable |
| L1 | `NR4018T100M` | Taiyo-Yuden, Isat ≥ 1,5 A |
| J3 | `USB4105-GF-A` | GCT, vérifier le stock |
| J4, J5 | `BM04B-GHS-TBT` | JST GH 4 broches |
| J6 | `BM12B-GHS-TBT` | JST GH 12 broches |
| J7 | `BM05B-GHS-TBT` | JST GH 5 broches |
| R4 | `49.9 0603 1%` | ±1 % obligatoire |
| Y1 | `8MHz 3225 12pF` | CL = 12 pF impératif |

5. Prix estimé total : **~55-70 €** pour 3 cartes avec réserves
6. Vérifie chaque MOQ (déjà respecté dans le fichier d'import) avant de valider

## Soudure (rappel)

LQFP-64 0,5 mm et USB-C top-mount : pâte à souder + pochoir + air chaud + beaucoup de flux. Les pastilles de test TP ne portent rien.

## Hors BOM (à prévoir séparément)

Fiches JST-GH femelles avec fils (4, 4, 5, 12 broches), batterie LiPo 2S + chargeur externe (la carte NE charge pas), 4 vis M2 + entretoises nylon, allumeur + charge pyro (via club Argos), tube de 45 mm intérieur minimum (carte 33×33 → diagonale 42 mm).

**Tous les prix de ce dossier sont des ESTIMATIONS** — les prix réels s'affichent dans les paniers au moment de la commande.

---

## Notes obsolètes (scénario A, abandonné le 13.12)

- Scénario A : JLCPCB fabrique et soude, ≈ 120-150 € les 5 cartes. Erreurs vues dans la correspondance BOM du 13.12 : LED verte matchée en rouge, SW2 en bouton traversant, USBLC6 en clone unidirectionnel, 10 lignes sans correspondance. `jlc-bom.csv`/`jlc-cpl.csv` restent utilisables si besoin.

