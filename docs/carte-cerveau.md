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
| Sortie pyro | 1 voie d'éjection |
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
| Sortie éjection | MOSFET N logic-level, pull-down de grille 10 kΩ, vers connecteur | Voir ci-dessous |
| Débogage | 3 ou 4 LED avec résistances, SWD en pastilles, bouton BOOT, bouton RESET | |

## Sortie d'éjection (principes)

- La sortie est **coupée par défaut** : pull-down de grille, broche du MCU en entrée au démarrage.
- **Armement matériel** séparé du logiciel : cavalier ou interrupteur sur l'alimentation de la charge. Cavalier retiré = aucun tir possible.
- **Test de continuité** de l'allumeur à très faible courant, sans le déclencher. Courant maximal à confirmer sur la fiche de l'allumeur utilisé.
- Capacité ou piste large pour que le tir ne fasse pas redémarrer le MCU.
- Essais **uniquement avec une LED ou une résistance**. Jamais de vraie charge sans encadrement d'un club agréé (en France : Planète Sciences).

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
| Sortie éjection | une GPIO à choisir (sans fonction au boot) |
| LED | 3 à 4 GPIO |

## Plan de travail

1. Relire cette fiche et trancher les points ouverts.
2. Choisir les composants définitifs et vérifier les datasheets.
3. Schéma, revue ligne par ligne (USB, alimentation, découplage, boot, sortie pyro) **avant** toute commande.
4. Placement et routage avec la chaîne scripts + Freerouting de l'auteur.
5. Commande de 5 cartes nues, soudure à la main, test par étapes : alimentation seule, USB/DFU, LED, flash, UART, sortie éjection avec LED.

## Points ouverts

- La sortie éjection est-elle un MOSFET **sur cette carte** ou un simple signal vers la carte d'éjection séparée ?
- « 5 ports libres » : 5 GPIO, ou 5 connecteurs ? (hypothèse retenue : 5 GPIO)
- Courant de l'allumeur visé.
- Hauteur maximale de la pile de cartes dans la fusée.
- Nombre de couches : 2 (moins cher) ou 4 (routage plus facile).
