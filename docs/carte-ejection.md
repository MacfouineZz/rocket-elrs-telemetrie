# Carte d'éjection (brouillon, hors périmètre pour l'instant)

## Cahier des charges provisoire

- **Dimensionnée large : 12 V / 5 A**, avec de la marge, sur une carte à part où la place ne manque pas. Allumeur électrique, **un par charge pyro**, modèle non encore choisi.
- **Décision (12.12.2026) : un convertisseur élévateur (boost) sur la carte d'éjection** pour fournir la tension d'allumeur voulue à partir de la 2S. À dimensionner plus tard avec le modèle d'allumeur ; non traité ici.
- **Alimentation réelle : la batterie 2S** (6 à 8,4 V). Une 2S ne délivre pas 12 V : le chiffre 12 V/5 A est une **tenue** des composants (MOSFET ≥ 30 V et plusieurs dizaines d'ampères en impulsion, pistes larges en cuivre épais, fusible), pas une tension d'alimentation. Si un allumeur demandait vraiment 12 V, il faudrait une batterie 3S ou un convertisseur élévateur : à décider avec le modèle d'allumeur.
- Plus de courant ne rend pas le tir « meilleur » : l'allumeur est un fil résistif. La marge sert à ne rien faire chauffer ni lâcher.
- **Durée d'impulsion limitée** (de l'ordre de la seconde, à ajuster) pour ne pas vider la batterie ni griller un allumeur en court-circuit.
- Le tir fait chuter la tension de la batterie : découplage sur la carte cerveau pour qu'elle ne redémarre pas.
- Sortie coupée par défaut, armement matériel (cavalier retiré = aucun tir), pull-down de grille, courant de test de continuité de quelques mA seulement.

