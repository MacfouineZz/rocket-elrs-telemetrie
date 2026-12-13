# Télémétrie ELRS pour fusée expérimentale

**EN —** Low-cost rocket telemetry built on ExpressLRS (the hobby-drone radio link). A receiver in the rocket sends sensor data back to a ground TX module read by a Raspberry Pi (over SSH). Later phases: custom flight-computer boards (STM32/ESP32, SMD) and a parachute-ejection board. Docs are in French; contributions and translations welcome.

## But du projet

Construire de bout en bout, avec du matériel de drone peu cher, un système de télémétrie pour fusée expérimentale, puis ses propres cartes électroniques de vol :

1. **Télémétrie** : un récepteur ExpressLRS (RadioMaster RP1) dans la fusée renvoie des données vers un module émetteur au sol (BetaFPV Micro TX), lu par un Raspberry Pi 2 auquel on se connecte en SSH. On y lit altitude, vitesse verticale, attitude, batterie, qualité du lien.
2. **Carte cerveau** (~30×30 mm, CMS) : microcontrôleur (STM32 ou ESP32, en C++), USB-C pour alimenter, programmer et récupérer le journal, alimentation batterie, UART, mémoire flash SPI.
3. **Carte capteurs** : baromètre, accéléromètre, gyroscope, et le récepteur radio.
4. **Carte d'éjection** : un MOSFET qui déclenche la charge pyrotechnique d'éjection du parachute.
5. **Station sol**, 3D imprimée : Pi + module TX.

Le journal en mémoire flash reste la source de vérité : la télémétrie est un bonus et le vol n'en dépend jamais.

```
Capteurs ─> carte cerveau ─UART CRSF─> RP1 ~~2,4 GHz~~> Micro TX ─CRSF─> Raspberry Pi 2 ─SSH─> PC
```

## Avancement

- [ ] **Phase 1 : télémétrie**
  - [x] Pi 2 sous Raspberry Pi OS Lite, SSH, UART activé
  - [x] RP1 et Micro TX flashés (même version ELRS 3.x, même phrase d'association)
  - [x] Câblage Pi ↔ module, lien établi, trames reçues
  - [x] Valeurs de qualité du lien vérifiées (`sol/crsf_lien.py`)
  - [x] Boîtier 3D
  - [ ] Source de données côté fusée (ESP32 ou adaptateur USB-série 3,3 V), vol simulé
  - [ ] Journal CSV, tests de portée
- [ ] Phase 2 : firmware de vol sur carte de développement
- [ ] Phase 3 : carte cerveau
  - [x] Fiche de conception, schéma KiCad (ERC 0), PCB 4 couches 33 × 33 mm routé (DRC 0 erreur), Gerbers générés
  - [ ] Relecture par l'auteur, vérification JLCPCB, choix des références, commande
- [ ] Phase 4 : carte capteurs
- [ ] Phase 5 : carte d'éjection
- [ ] Phase 6 : intégration et vol

Le plan détaillé (phases, budget ≈ 300-450 €, risques, décisions à prendre) est dans [`PLAN-PROJET.pdf`](PLAN-PROJET.pdf).

## Contenu du dépôt

| Dossier | Contenu |
|---|---|
| `sol/` | Scripts Python du Pi : `crsf_test.py` (trames brutes), `crsf_lien.py` (qualité du lien), `site_telemetrie.py` (page web auto-rafraîchie, port 8080), `lien.sh` (lance crsf_lien.py sur le Pi depuis un autre PC) |
| `docs/` | `cablage.md`, `installation-pi.md`, `flash-modules.md`, `carte-cerveau.md` (fiche de conception de la carte), `journal.md`, `generer_plan.py` (génère le PDF) |
| `modeles-3d/` | Modèles à imprimer : `sol.stl` (socle de la station sol) |
| `kestrel-fc/` | Carte cerveau, **rangée par versions figées** : `kestrel-fc-v1`…`-v4` (la plus haute = version courante). Chaque étape marquante = une nouvelle version (copie du dossier). Contenu : schéma et PCB KiCad, PDF, BOM, Gerbers (`fabrication/`), scripts générateurs |
| `vol/`, `tests/` | À venir : firmware, tests |

## Démarrer (phase 1)

Matériel : Raspberry Pi 2 (+ Ethernet ou clé Wi-Fi USB), BetaFPV Micro TX 2.4 GHz, RadioMaster RP1 2.4 GHz, alimentation 5-12 V pour le module TX (**2S maximum**), une résistance de 1 kΩ, des fils.

1. [`docs/installation-pi.md`](docs/installation-pi.md) : OS, SSH, UART.
2. [`docs/flash-modules.md`](docs/flash-modules.md) : flasher le RP1 et le TX avec la même version et la même phrase d'association.
3. [`docs/cablage.md`](docs/cablage.md) : relier le Pi au module (3 fils).
4. Copier `sol/*.py` sur le Pi, lancer `python3 crsf_test.py` puis `python3 crsf_lien.py`.

### Voir la télémétrie sur un écran (téléphone, PC — aucun matériel en plus)

```bash
scp sol/site_telemetrie.py telemtrie@192.168.1.152:~/
ssh telemtrie@192.168.1.152 "pkill -f 'crsf_[l]ien'"      # libère le port série si crsf_lien.py tourne
ssh telemtrie@192.168.1.152 "nohup python3 site_telemetrie.py > /tmp/site.log 2>&1 &"
```

Puis ouvrir **`http://192.168.1.152:8080`** depuis n'importe quel appareil sur le même réseau (téléphone, PC, tablette). La page affiche RSSI/LQ/SNR/distance et se rafraîchit toute seule 2×/seconde ; elle passe en rouge si le lien est perdu depuis plus de 3 secondes. Un seul script à la fois sur le port série (`crsf_lien.py` ou `site_telemetrie.py`, jamais les deux).

### Démarrage automatique (le Pi lance tout seul le site à la mise sous tension)

Service `systemd` installé (`sol/telemetrie.service`) : dès que le Pi est branché, `site_telemetrie.py` démarre tout seul, sans rien taper, et redémarre automatiquement s'il plante. Installé le 13.12, testé par un redémarrage complet du Pi : le site était de retour en ~40 secondes sans aucune intervention.

```bash
scp sol/telemetrie.service telemtrie@192.168.1.152:/tmp/
ssh telemtrie@192.168.1.152 "sudo cp /tmp/telemetrie.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now telemetrie.service"
```

Commandes utiles : `sudo systemctl status telemetrie` (état), `sudo systemctl restart telemetrie` (relancer après une modif du script), `sudo systemctl disable telemetrie` (désactiver le démarrage auto).

### Réglages ELRS (puissance, cadence, télémétrie) depuis la page

La colonne gauche a maintenant 3 menus déroulants (**Packet Rate**, **Telem Ratio**, **Max Power**) qui lisent et écrivent directement les réglages du module, par le protocole CRSF « paramètres étendus » — exactement ce que fait le script Lua d'une vraie radio EdgeTX. Un changement s'applique tout de suite au module (pas besoin de lien RF actif), mais **changer Packet Rate ou Telem Ratio casse le lien tant que tu n'as pas re-bindé** : utilise le bouton **🔗 BIND** du site en même temps que le bouton physique du RP1.

⚠️ La puissance max légale en Suisse sur 2,4 GHz est **100 mW** — ne monte pas plus haut sans vérifier la réglementation.

### Terminal web (exécuter des commandes sur le Pi depuis la page)

La page est en deux colonnes : télémétrie à gauche, une vraie fenêtre de terminal à droite (barre de titre, invite `telemtrie@Telemtrie:~$`, scrollback). Tape ta commande, Entrée. Sans mot de passe. Limite de 15 secondes par commande.

### Lire la qualité du lien et la distance (`crsf_lien.py`)

Sur le Pi (ou depuis le Mac, sans mot de passe — clé SSH installée) :

```bash
python3 crsf_lien.py                    # sur le Pi, dans une session SSH
PI=telemtrie@192.168.1.152 ./sol/lien.sh   # depuis le Mac : copie et lance
```

Affichage en continu, une ligne rafraîchie en place (Ctrl-C pour arrêter) :

```
RSSI -33 dBm  LQ montant 100%  SNR 12 dB  LQ descendant 96%  dist≈4.4 m
```

- **RSSI** en dBm réels (ELRS l'émet en non signé : 234 = −22 dBm), **LQ** = qualité du lien en %, **SNR** en dB.
- **dist** = estimation de distance par path loss (100 mW, 2,4 GHz, vue directe) : `d = 10^((20 − RSSI − 40)/20)` m. Ordre de grandeur **en extérieur en vue directe seulement** (± un facteur 2) ; en intérieur les réflexions la rendent indicative. La vraie calibration se fera lors des tests de portée (100 m / 500 m / 1 km), et la mesure exacte viendra du GPS en phase 4.
- Le module TX n'émet que lorsque le script tourne (il lui envoie les trames RC) : sans script, l'écran affiche « No handset ». Un seul script à la fois sur le port série.

## Limites connues et points à vérifier

- Le débit descendant d'ELRS est faible (quelques centaines d'octets par seconde, estimation non mesurée) : suffisant pour un suivi à 5-10 Hz, pas pour des données brutes à haute fréquence.
- Brochage de la prise du module, débit CRSF (400 000 bauds) et types de trames viennent de la documentation constructeur et de la mémoire de l'auteur : à recouper avec la spécification CRSF et la fiche de ton module.
- Une carte de 30×30 mm a une diagonale de 42 mm : elle demande un tube d'au moins 45 mm de diamètre intérieur.
- Puissance d'émission réglée à 100 mW (limite en UE sur 2,4 GHz, à vérifier pour ton pays).

## Sécurité

Projet expérimental, fourni **sans aucune garantie**. La partie éjection pyrotechnique est dangereuse : renseigne-toi auprès d'un club agréé (par exemple Argos en Suisse, Planète Sciences en France) avant tout essai avec une vraie charge, et teste sur banc avec une LED ou une résistance. Respecte la réglementation de ton pays sur les fusées et sur les émissions radio.

## Contribuer

Issues et pull requests bienvenues : corrections de câblage, mesures de portée, firmware de vol, cartes, boîtiers pour d'autres modules, traductions. Indique le matériel exact et la version d'ELRS utilisés.

## Licence

[MIT](LICENSE).
