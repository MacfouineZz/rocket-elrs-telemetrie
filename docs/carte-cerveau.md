# Carte cerveau (ordinateur de bord) : fiche de conception V1

Statut : **brouillon, rien n'est dessiné ni commandé.** Les références de composants sont des candidats à confirmer sur datasheet. Les brochages viennent de la mémoire de l'auteur : à recouper avec la datasheet du STM32F405 avant le schéma.

## Décisions prises (12.12.2026)

| Sujet | Choix |
|---|---|
| Objectif | Ordinateur de bord réutilisable ; l'adaptation à la fusée vient plus tard |
| Format | Carte « FC drone » : entraxe de fixation 30,5 × 30,5 mm (trous M3) |
| Microcontrôleur | STM32F405 (168 MHz, FPU), boîtier LQFP64, soudable au fer ou à l'air chaud |
| Batterie | LiPo 2S (6,0 à 8,4 V) |
| Rails | 5 V (RP1, capteurs) et 3,3 V |
| UART | 4 |
| Ports libres | 5 (GPIO sur pastilles) |
| Capteurs | sur une carte séparée, plus tard, non traités ici |
| Sortie pyro | 1 voie d'éjection : **simple connecteur** vers une petite carte MOSFET séparée (à faire plus tard) |
| Couches | **4** (plan de masse continu, routage plus facile, un peu plus cher) |
| Débogage | LED |
| Mémoire | Flash SPI 128 Mbit |
| Programmation | USB-C, mode DFU (sans programmateur) |
| Outillage | air chaud, alimentation de labo, multimètre |

## Blocs

| Bloc | Contenu | Remarques |
|---|---|---|
| Entrée batterie | Connecteur, protection contre l'inversion (MOSFET P), TVS, fusible ou PTC | 2S monte à 8,4 V : tous les composants de l'entrée ≥ 12 V |
| Rail 5 V | Buck 5 V ≥ 1 A (candidat : TPS54202, 4,5-28 V) | Alimente le RP1 et les futurs capteurs |
| Rail 3,3 V | LDO depuis le 5 V (candidat : AP2112K-3.3 ou un LDO 1 A) | LDO choisi pour le silence ; échauffement faible |
| Priorité USB / batterie | OR par diodes Schottky ou diode idéale | L'USB seul doit alimenter la carte pour programmer ; à valider en revue |
| Mesure batterie | Pont diviseur vers une entrée ADC | Utile aussi pour la télémétrie |
| MCU | STM32F405RGT6, quartz 8 MHz (obligatoire pour l'USB), découplage 100 nF par broche + 4,7 µF | Boot0 sur bouton ou pastille |
| USB-C | Connecteur USB 2.0, 2 × 5,1 kΩ sur CC1/CC2, protection ESD (candidat : USBLC6-2SC6) | D+/D− sur PA11/PA12, paire courte |
| Flash | W25Q128JV sur SPI | Journal de vol, découplage au plus près |
| UART | 4 × (TX, RX) sur pastilles ou connecteurs | Un pour le RP1 (CRSF, 420 000 bauds), un GPS plus tard, un debug |
| Ports libres | 5 GPIO sur pastilles | Garder aussi SPI et I²C accessibles pour la carte capteurs |
| Connecteur éjection | JST-GH 5 broches vers la carte MOSFET : GND, FIRE, ARM (état), CONT (mesure de continuité), 1 réserve | Signaux seulement, aucun courant d'allumeur. Voir ci-dessous |
| Débogage | 3 ou 4 LED avec résistances, SWD en pastilles, bouton BOOT, bouton RESET | |

## Sortie d'éjection : connecteur vers une carte MOSFET séparée

La carte cerveau ne commute **aucun courant d'allumeur**. Elle envoie seulement des signaux logiques 3,3 V à la carte d'éjection, qui portera le MOSFET et l'allumeur électrique (à concevoir plus tard). Un allumeur par charge pyro.

Côté carte cerveau :
- **FIRE** : sortie du MCU avec résistance série et **pull-down de 10 kΩ** : la ligne reste à zéro si le MCU redémarre, plante, ou si le connecteur est débranché. Broche en entrée au démarrage.
- **ARM** : entrée qui lit l'état de l'armement matériel (cavalier ou interrupteur sur la carte d'éjection).
- **CONT** : entrée ADC qui lit la continuité de l'allumeur, mesurée par la carte d'éjection à très faible courant, sans déclencher.
- **Pas de VBAT sur ce connecteur** : un allumeur électrique demande en général de l'ordre de 1 à 3 A (à confirmer sur sa fiche), trop pour un connecteur de signal. La carte d'éjection est alimentée **directement par la batterie** (fil en Y ou connecteur de puissance dédié, pas par la carte cerveau).
- Protection ESD sur les lignes du connecteur.

Principes pour la future carte d'éjection : sortie coupée par défaut, armement matériel séparé du logiciel (cavalier retiré = aucun tir possible), pull-down de grille, courant de l'allumeur à confirmer sur sa fiche, découplage pour qu'un tir ne redémarre pas le MCU.

Sécurité : essais **uniquement avec une LED ou une résistance**. Jamais de vraie charge sans encadrement d'un club agréé (Argos en Suisse ; en France : Planète Sciences).

## Empilement 4 couches (proposition)

Signal / masse / alimentations / signal. Plan de masse continu sous le MCU, la flash et l'USB, paire D+/D− courte et sur la couche voisine de la masse.

## Carte d'éjection : cahier des charges (séparée, à faire plus tard)

- **Dimensionnée large : 12 V / 5 A**, avec de la marge, sur une carte à part où la place ne manque pas. Allumeur électrique, **un par charge pyro**, modèle non encore choisi.
- **Alimentation réelle : la batterie 2S** (6 à 8,4 V). Une 2S ne délivre pas 12 V : le chiffre 12 V/5 A est une **tenue** des composants (MOSFET ≥ 30 V et plusieurs dizaines d'ampères en impulsion, pistes larges en cuivre épais, fusible), pas une tension d'alimentation. Si un allumeur demandait vraiment 12 V, il faudrait une batterie 3S ou un convertisseur élévateur : à décider avec le modèle d'allumeur.
- Plus de courant ne rend pas le tir « meilleur » : l'allumeur est un fil résistif. La marge sert à ne rien faire chauffer ni lâcher.
- **Durée d'impulsion limitée** (de l'ordre de la seconde, à ajuster) pour ne pas vider la batterie ni griller un allumeur en court-circuit.
- Le tir fait chuter la tension de la batterie : découplage sur la carte cerveau pour qu'elle ne redémarre pas.
- Sortie coupée par défaut, armement matériel (cavalier retiré = aucun tir), pull-down de grille, courant de test de continuité de quelques mA seulement.

## Choix des connecteurs

| Usage | Connecteur | Raison |
|---|---|---|
| Éjection (signaux) | JST-GH 1,25 mm, 5 broches | Standard des contrôleurs de vol, verrouillé, courant faible suffisant |
| UART du RP1 (5 V, GND, TX, RX) | JST-GH 1,25 mm, 4 broches | Même famille, facile à trouver en câble |
| Autres UART | Pastilles à souder (ou JST-GH 4 broches si la place le permet) | Gain de place |
| Batterie 2S | Grosses pastilles de soudure pour le fil batterie, avec un point d'accroche du câble | Standard FC, aucune pièce de puissance à commander |
| USB-C | Prise USB-C 16 broches (données + alimentation) | Une prise « alim seule » à 6 broches ne permet pas la programmation |
| SWD, 5 GPIO | Pastilles à souder | Demandé |

Les connecteurs sont à prendre dans la bibliothèque LCSC/JLCPCB pour tout commander au même endroit. La soudure à la main reste possible (air chaud) : pas besoin de l'assemblage JLCPCB, plus cher.

## Brochage provisoire (à vérifier sur datasheet)

| Fonction | Broche proposée |
|---|---|
| USB D− / D+ | PA11 / PA12 |
| SWD SWDIO / SWCLK | PA13 / PA14 |
| UART1 | PA9 / PA10 |
| UART2 | PA2 / PA3 |
| UART3 | PB10 / PB11 |
| UART6 | PC6 / PC7 |
| SPI2 (flash) | PB12 à PB15 |
| SPI1 + I²C1 (futurs capteurs) | libres, sur pastilles |
| ADC batterie | PC0 ou PA4 |
| FIRE / ARM / CONT | une sortie, une entrée, une entrée ADC (GPIO sans fonction au boot) |
| LED | 3 à 4 GPIO |

## Plan de travail

1. Relire cette fiche et trancher les points ouverts.
2. Choisir les composants définitifs et vérifier les datasheets.
3. Schéma, revue ligne par ligne (USB, alimentation, découplage, boot, sortie pyro) **avant** toute commande.
4. Placement et routage avec la chaîne scripts + Freerouting de l'auteur.
5. Commande de 5 cartes nues, soudure à la main, test par étapes : alimentation seule, USB/DFU, LED, flash, UART, sortie éjection avec LED.

## Points ouverts

- Brochage définitif du JST-GH éjection (ordre des 5 broches).
- **Modèle d'allumeur électrique** (courant, tension, résistance, courant de test sûr) : détermine la future carte d'éjection. Ce sera le même allumeur pour chaque charge pyro.
- Hauteur maximale de la pile de cartes dans la fusée (plus tard).
- Fabricant et empilement exact des 4 couches (JLCPCB ou autre).
