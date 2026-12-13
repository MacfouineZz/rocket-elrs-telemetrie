# Carte cerveau « KESTREL-FC » : fiche de conception V0.1

Statut : **brouillon avant schéma.** Rien n'est dessiné ni commandé. Légende : **[V]** vérifié dans une source consultée pendant la conception (datasheet ou symbole KiCad issu des données ST) ; **[C]** candidat de l'auteur, à vérifier sur datasheet avant d'acheter.

## 0. Schéma

`kestrel-fc/` : `kestrel-fc.kicad_sch` (**une feuille A3**, zones bleues avec titres : ALIMENTATION, USB-C, MEMOIRE, STATUS LED, PUCE, CONNECTEURS, EJECTION, PROGRAMMATION), `kestrel-fc.pdf`, `bom.csv`. Généré par `gen_sch.py` (symboles réels des bibliothèques KiCad, connexions par étiquettes globales). Contrôles : ERC KiCad à 0 violation ; `verif_netlist.py` compare la netlist exportée aux intentions (0 écart) ; `verif_pads.py` compare les pastilles du PCB aux broches du schéma (0 écart) ; le brochage du MCU du schéma est identique à la table du §3. 92 symboles, 81 nets. Valeurs des composants affichées sous la forme « boîtier valeur » (0603 100nF). Les 13 broches inutilisées du MCU portent une croix « non connecté ».

## 0 bis. PCB

`kestrel-fc/kestrel-fc.kicad_pcb` : **33 × 33 mm, 4 couches** (F.Cu signal + masse, In1.Cu plan de masse, In2.Cu signal, B.Cu signal + masse), **contour à coins arrondis (R1,5 mm, concentrique aux trous M2 — style carte FC de drone)**, 88 empreintes, 819 pistes, 136 vias, 4 trous M2 à 30 × 30 mm. Généré par `gen_pcb.py` depuis la netlist du schéma, routé par Freerouting (`routage/`), fabrication dans `fabrication/` (Gerbers + perçage zippés, aperçus SVG). Chaîne complète : `./chaine_pcb.sh`.

- **DRC KiCad : 0 erreur, 0 pastille non reliée**, 81 avertissements de sérigraphie (textes qui se touchent ou passent sur le cuivre, cosmétiques). Je n'ai pas relu les Gerbers dans une visionneuse.
- **Règles** : piste 0,15 mm et isolation 0,127 mm, via 0,45/0,2 mm ; rails d'alimentation (VBAT, +5V, +3V3, VBUS, buck) en 0,25 mm. **À confirmer sur la page des capacités JLCPCB 4 couches avant de commander** (je n'ai pas relu leur page ; ce sont les valeurs standard que je connais).
- **Disposition** : face avant = connecteurs sur les bords (USB-C à gauche, CAPTEURS en haut, RP1 et GPS à droite, EJECTION et pastilles batterie en bas), STM32 au centre, boutons, LED ; face arrière = tous les passifs, la flash, le buck et le LDO. Le blindage de l'USB-C dépasse de 1,1 mm du bord gauche.
- **Densité** : environ 60 % de la surface des deux faces est occupée. Avec les règles à 0,2 mm / 0,15 mm, Freerouting laissait 1 à 5 liaisons non routées dans toutes les variantes ; à 0,15 / 0,127 il termine à 0.
- **Défauts connus** : (1) trous M2 à 30 × 30 mm : 0,4 mm de matière entre trou et bord (fragile, voir §2) ; (2) 4 avertissements de distance trou/pastille de l'USB-C sont tolérés à 0,19 mm (limite de l'empreinte GCT, 0,194 mm) ; (3) les noms des pastilles de test sont à 1 mm de haut et se chevauchent par endroits ; (4) 19 pastilles de test de 1 mm, dont une partie sur la face avant ; (5) pas de plan d'alimentation : les rails sont routés en pistes ; (6) le LDO TLV75533PDBV est en SOT-23-5 sans pastille thermique.
- **Pas encore fait** : relecture du PCB dans KiCad par l'utilisateur, vérification des Gerbers, choix définitif des références (USB-C, JST-GH, quartz), commande.

## 1. Décisions (12.12.2026)

| Sujet | Choix |
|---|---|
| Nom / version | KESTREL-FC, V0.1 (nom provisoire) |
| Format | Carte de contrôleur de vol de drone, **33 × 33 mm** (côté maximum 33 mm) |
| Fixations | **4 trous à 30 × 30 mm d'entraxe, en M2 (trou 2,2 mm)** : voir §2 pour le risque |
| MCU | STM32F405RGT6, LQFP64 |
| Batterie | LiPo 2S uniquement (6 à 8,4 V) |
| 5 V | RP1 : **4,5 à 5,5 V** (confirmé par l'auteur) ; buck réglé à ≈ 5,17 V pour garder de la marge après le Schottky |
| UART | 4 : UART1 = RP1 (JST-GH 4), UART2 = GPS futur (JST-GH 4), UART3 et UART4 = pastilles |
| GPIO libres | 5 pastilles, toutes avec ADC (capteurs de pression, accéléromètre analogique, etc.) |
| Capteurs | carte séparée reliée par **un connecteur JST-GH 12 broches** (le même connecteur sera sur l'autre carte) |
| LED | 2 : une d'alimentation/état (matérielle) et une programmable |
| Buzzer | non |
| Boutons | 2 : RESET et BOOT |
| SWD | 4 pastilles + RESET (choix de l'auteur, voir §6) |
| Éjection | JST-GH 5 broches, signaux seulement (voir §5) |
| Couches | 4 |
| Composants | 0603 minimum, des deux côtés, soudure à l'air chaud |
| Marquage | nom, version, polarité batterie, noms des pastilles |

## 2. Fixations : 30 × 30 mm dans une carte de 33 mm (risque assumé)

Choix de l'auteur : carte 33 × 33 mm, trous à 30 × 30 mm. Géométrie : centre des trous à **1,5 mm du bord**. Un trou M3 (3,2 mm) sortirait de la carte, donc on prend du **M2 (trou de 2,2 mm)** : il reste **0,4 mm de matière** entre le trou et le bord.

- C'est **fragile** : le FR4 peut se fendre au serrage ou aux vibrations. Mettre des entretoises M2 en nylon, serrer à la main, ne pas mettre de cuivre ni de composant à moins de 1,5 mm du trou.
- Les entretoises (≈ 4 mm de diamètre) dépassent de 0,5 mm du bord de la carte : à prévoir pour le diamètre du tube.
- À vérifier dans les règles de fabrication JLCPCB (distance trou-bord pour 4 couches) avant de commander.
- **Repli si ça ne tient pas :** 4 trous M3 à 20 × 20 mm (à 6,5 mm des bords), plus robustes.

## 3. Brochage du STM32F405RGT6 (LQFP64) — [V] numéros et fonctions alternatives d'après le symbole KiCad de ST

| Fonction | Broche (n°) | Remarque |
|---|---|---|
| Quartz 8 MHz | PH0 (5), PH1 (6) | Obligatoire pour l'USB |
| NRST | 7 | Bouton RESET + 100 nF |
| BOOT0 | 60 | Pull-down 10 kΩ, bouton BOOT vers 3,3 V |
| BOOT1 = PB2 | 28 | **Pull-down 10 kΩ, ne pas utiliser** : BOOT1 = 0 et BOOT0 = 1 au reset donne le bootloader (DFU USB) |
| USB D− / D+ | PA11 (44), PA12 (45) | DFU par ces broches [V datasheet] |
| SWDIO / SWCLK | PA13 (46), PA14 (49) | |
| UART1 (RP1) | USART2 TX PA2 (16), RX PA3 (17) | CRSF 420 000 bauds |
| UART2 (GPS) | USART3 TX PB10 (29), RX PB11 (30) | |
| UART3 (pastilles) | USART6 TX PC6 (37), RX PC7 (38) | |
| UART4 (pastilles) | UART4 TX PC10 (51), RX PC11 (52) | |
| Flash SPI2 | SCK PB13 (34), MISO PB14 (35), MOSI PB15 (36), CS PB12 (33) | |
| Capteurs I²C | I2C1 SCL PB6 (58), SDA PB7 (59) | |
| Capteurs SPI | SPI1 SCK PA5 (21), MISO PA6 (22), MOSI PA7 (23) | |
| Capteurs CS1 / CS2 / INT | PA4 (20), PC4 (24), PC12 (53) | INT était PC5 (25) : déplacée sur PC12, plus proche du connecteur capteurs, pour le routage |
| 5 GPIO libres (pastilles) | PA0 (14), PA1 (15), PB0 (26), PB1 (27), PC1 (9) | Tous ADC ; PA0/PA1 aussi TIM2/TIM5, PB0/PB1 aussi TIM3 |
| Mesure batterie | PC0 (8), ADC1_IN10 | Pont diviseur |
| LED programmable | PA8 (41) | |
| Éjection FIRE / ARM / CONT / réserve | PC8 (39) / PC9 (40) / PC3 (11, ADC) / PC2 (10, ADC) | |
| Alimentation | VDD 19, 32, 48, 64 ; VDDA 13 ; VSSA 12 ; VSS 18, 63 ; VBAT 1 ; VCAP_1 31 ; VCAP_2 47 | |
| Non utilisées | PC13, PC14, PC15, PC5, PA15, PB3, PB4, PB5, PB8, PB9, PD2 | PA15, PB3, PB4 servent au JTAG au démarrage : à éviter |

Découplage [V] (ST AN4488) : 100 nF par broche VDD, au moins 4,7 µF (10 µF typique) pour le boîtier, VDDA : 100 nF + 1 µF, VCAP_1 et VCAP_2 : 2,2 µF chacun à faible ESR (< 2 Ω), VBAT : 100 nF vers VDD.

## 4. Alimentation

```
Batterie 2S ─ PTC ─ TVS ─ MOSFET P (inversion) ─ buck 5 V ─ Schottky ─┬─ 5V_SYS ─ RP1, connecteur capteurs
                                              USB-C VBUS ─ Schottky ─┘       └─ LDO 3,3 V ─ MCU, flash, capteurs
```

| Étage | Composant | Statut |
|---|---|---|
| Buck 5 V | TPS54202, SOT-23-6 : entrée 4,5 à 28 V, 2 A, 500 kHz, fonctionne à 100 % de rapport cyclique, Vref 0,596 V | **[V]** |
| Retour du buck | Schéma de référence TI (fig. 7-1) : R2 = 100 kΩ (haut), R3 = 13 kΩ (bas, 13,3 kΩ chez TI pour 5 V), R1 = 49,9 Ω de test de boucle, C 75 pF en parallèle de R2 → Vout = 0,596 × (1 + 100/13) ≈ **5,18 V** ; avec Vref 0,581 à 0,611 V : 5,05 à 5,31 V. Après le Schottky (≈ 0,25 à 0,4 V) : **≈ 4,65 à 5,05 V au RP1**, dans sa plage 4,5-5,5 V. LDO : entrée max 5,5 V, donc 5,31 V est accepté | **[V]** schéma TI + calcul |
| LDO 3,3 V | TLV755P-3.3, 500 mA, entrée 1,45 à 5,5 V, stable avec 1 µF céramique, dropout ≤ 238 mV à 500 mA. SOT-23-5 : 60,3 °C/W seulement pour la version DYD (avec pastille thermique) | **[V]** |
| Inversion de polarité | **AO3401A** (SOT-23) : Vds −30 V, **Vgs ±12 V** (la batterie met 8,4 V sur la grille : OK), Id −4 A, Rds(on) < 50 mΩ à −10 V (< 85 mΩ à −2,5 V) | **[V]** |
| TVS | **SMAJ9.0A** : tenue 9 V, claquage 10 à 11,1 V, écrêtage 15,4 V (batterie 8,4 V max : OK) | **[V]** |
| Fusible | PTC ≈ 1 A de tenue (carte seule ≈ 0,5 A) | [C] |
| OU USB / batterie | 2 Schottky (SS14 ou équivalent en SOD-123FL) | [C] |
| Inductance du buck | **10 µH**, référence choisie : **Taiyo-Yuden NR4018T100M** (4×4 mm, Isat 1,5 A ≥ 2 × courant de crête calculé ≈ 0,7 A ; TI : 15 µH pour 28 V ; avec 8,4 V maximum, L min = 5,18 × (8,4 − 5,18) / (8,4 × 0,3 × 2 × 500 kHz) ≈ 6,6 µH). Condensateurs TI : entrée 10 µF + 0,1 µF, BOOT 0,1 µF, sortie 2 × 22 µF | **[V]** TI §7.2 + calcul ; disponibilité NR4018T100M à confirmer au moment de la commande |

Bilan de courant (estimation à mesurer) : MCU ≈ 100 mA, flash et LED ≈ 30 mA, RP1 ≈ 100-200 mA sur le 5 V, capteurs ≈ 50 mA, soit ≈ 0,3 à 0,5 A. Le LDO dissipe (4,7 − 3,3) V × courant 3,3 V : ≈ 0,2 W à 150 mA. **Le schéma utilise le TLV75533PDBV (SOT-23-5 sans pastille thermique)** : le 60,3 °C/W de TI est celui de la version DYD ; la résistance thermique du DBV n'a pas été lue. Du cuivre dessous, et si l'échauffement est trop élevé : version DYD (empreinte à créer) ou deuxième buck.

## 5. Connecteurs (tous JST-GH 1,25 mm, SMD, à vérifier sur LCSC) [C]

| Nom | Broches | Contenu |
|---|---|---|
| RP1 (UART1) | 4 | 5 V, GND, TX, RX |
| GPS (UART2) | 4 | 5 V, GND, TX, RX |
| Capteurs | 12 | 5 V, 3,3 V, GND, GND, SCL, SDA, SCK, MISO, MOSI, CS1, CS2, INT |
| Éjection | 5 | GND, FIRE, ARM, CONT, réserve |

- Éjection : **signaux 3,3 V seulement**. FIRE a une résistance série et un pull-down de 10 kΩ, protection ESD sur les lignes. La carte d'éjection est alimentée directement par la batterie (fiche à part : `carte-ejection.md`).
- Batterie : grosses pastilles de soudure BAT+ et BAT− avec point d'accroche du câble, polarité en sérigraphie.
- USB-C : prise à 16 broches (données + alimentation), 5,1 kΩ sur CC1 et CC2, protection ESD (**USBLC6-2SC6** [V], SOT-23-6 : broches 1 et 6 = I/O1, 3 et 4 = I/O2, 2 = GND, 5 = VBUS ; D+/D− passent par ses broches, composant au plus près du connecteur).
- Pastilles : UART3, UART4, SWD (3V3, SWDIO, SWCLK, GND, RST), IO1 à IO5, avec noms en sérigraphie.

## 6. Pourquoi des pastilles SWD

SWD est un port de programmation et de débogage à 2 fils. Il sert de **secours** si l'USB ne marche pas (carte neuve ou firmware planté) : on y branche un ST-Link (≈ 5 €). Quatre pastilles ne coûtent presque rien.

## 7. Mémoire

**W25Q128JV** (128 Mbit) en SOIC-8 208 mil **[V]**. Brochage : 1 /CS, 2 DO, 3 /WP, 4 GND, 5 DI, 6 CLK, 7 /HOLD, 8 VCC. Pour une flash à QE = 0 (code « IM »), la broche /HOLD est active : la **tirer à 3,3 V** par 10 kΩ, comme /WP, sinon elle peut figer la flash. Avec le code « IQ » (QE = 1), elles deviennent IO2/IO3 : tirage toujours sans danger. 100 nF au plus près.

## 8. Marquage de la carte (sérigraphie)

`KESTREL-FC V0.1 · 12-2026`, `BAT+` / `BAT-` avec le sens, et les noms de chaque pastille ou connecteur (RP1, GPS, SENS, EJEC, U3-TX/RX, U4-TX/RX, IO1 à IO5, SWD, USB, RST, BOOT, LED).

## 9. Implantation proposée (33 × 33 mm)

- **Bord haut :** connecteurs EJEC (5 broches) et SENS (12 broches).
- **Bord droit :** connecteurs RP1 et GPS (4 broches chacun).
- **Bord gauche :** USB-C au centre.
- **Bord bas :** pastilles batterie, protections et buck au plus près.
- **Centre :** STM32 ; quartz à moins de 5 mm ; condensateurs de découplage au dos, sous les broches.
- **Flash** près du MCU, côté SPI2 ; **LDO** entre le buck et le MCU, sur du cuivre.
- **Au dos :** pastilles UART3, UART4, SWD, IO1-IO5, LED et boutons BOOT/RST accessibles.
- **Trous M2 :** zone d'exclusion de 1,5 mm autour de chaque trou, rien dans les coins.
- **Couches :** signal / masse / alimentations / signal ; plan de masse continu sous le MCU, la flash et l'USB.

## 10. Points ouverts

1. Fixations M2 à 30 × 30 : vérifier la règle trou-bord de JLCPCB ; repli en M3 20 × 20.
2. ~~Valeur des condensateurs du quartz~~ **Réglé le 13.12** : quartz choisi CL = 12 pF, ±20 ppm → C24/C25 = **16 pF** (CL = C²/2C + parasité ≈ 8 + 4 pF). Si le quartz acheté a un autre CL : C = 2 × (CL − 4) pF.
3. Version exacte du LDO et du connecteur USB-C (disponibilité LCSC).
4. Consommation du RP1 (la plage 4,5-5,5 V est confirmée).
