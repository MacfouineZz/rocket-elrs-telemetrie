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

## Étape 2 — LCSC (composants)

1. Compte sur lcsc.com → outil BOM ou recherche avec `lcsc-3-cartes.csv`
2. Pour les lignes « à chercher » : suivre les critères de la colonne Remarque (CL=12pF du quartz, ±1 % pour la 49,9 Ω, fiche ST pour l'USBLC6, Isat ≥ 1,5 A pour L1)
3. Prix estimé : **~55-70 €** de composants pour 3 cartes avec réserves
4. Astuce : commander les JST-GH et l'USB-C au même endroit ; vérifier chaque MOQ

## Soudure (rappel)

LQFP-64 0,5 mm et USB-C top-mount : pâte à souder + pochoir + air chaud + beaucoup de flux. Les pastilles de test TP ne portent rien.

## Hors BOM (à prévoir séparément)

Fiches JST-GH femelles avec fils (4, 4, 5, 12 broches), batterie LiPo 2S + chargeur externe (la carte NE charge pas), 4 vis M2 + entretoises nylon, allumeur + charge pyro (via club Argos), tube de 45 mm intérieur minimum (carte 33×33 → diagonale 42 mm).

**Tous les prix de ce dossier sont des ESTIMATIONS** — les prix réels s'affichent dans les paniers au moment de la commande.

---

## Notes obsolètes (scénario A, abandonné le 13.12)

- Scénario A : JLCPCB fabrique et soude, ≈ 120-150 € les 5 cartes. Erreurs vues dans la correspondance BOM du 13.12 : LED verte matchée en rouge, SW2 en bouton traversant, USBLC6 en clone unidirectionnel, 10 lignes sans correspondance. `jlc-bom.csv`/`jlc-cpl.csv` restent utilisables si besoin.

