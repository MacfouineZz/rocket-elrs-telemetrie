# Installation du Raspberry Pi 2

## OS
Raspberry Pi OS Lite 32 bits, flashé avec Raspberry Pi Imager. Réglages avancés : nom d'hôte `telemetrie`, SSH activé, utilisateur `telemetrie`, mot de passe en lettres (voir pièges), fuseau horaire.

Connexion : `ssh telemetrie@IP_DU_PI` (remplace `IP_DU_PI` par l'adresse de ton Pi).

## UART
```bash
sudo apt update && sudo apt install -y python3-serial
sudo raspi-config     # Interface Options → Serial Port : console NON, matériel OUI
sudo reboot
ls -l /dev/serial0    # doit pointer vers ttyAMA0
```
Test boucle (broches 8 et 10 reliées, module débranché) :
```bash
python3 -c "import serial;s=serial.Serial('/dev/serial0',400000,timeout=1);s.write(b'test');print(s.read(4))"
```
Doit afficher `b'test'`.

## Scripts
Dans `sol/` : `crsf_test.py` (trames brutes) et `crsf_lien.py` (qualité du lien en une ligne). Copie sur le Pi par `scp sol/*.py telemetrie@IP_DU_PI:~/`.

## Pièges rencontrés
- **« REMOTE HOST IDENTIFICATION HAS CHANGED »** après un reflash : `ssh-keygen -R IP_DU_PI`.
- **« Permission denied »** : nom d'utilisateur à préciser (`ssh telemetrie@…`, sinon SSH envoie le nom du compte local) ; sur clavier AZERTY, les chiffres de la rangée du haut demandent Maj (mot de passe `1234` mal saisi). Mot de passe en lettres seulement pour éviter ça.
- Sous macOS, impossible de modifier la partition ext4 de la carte SD : reflasher plutôt.
- Le Pi 2 n'a pas de Wi-Fi intégré : Ethernet ou clé USB Wi-Fi.
