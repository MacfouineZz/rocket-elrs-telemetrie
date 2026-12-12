# Flash des modules ELRS (fait le 11.12.2026)

Outil : ExpressLRS Configurator (expresslrs.org), onglet Official Releases, version 3.x stable.

## Points communs
- Même version ELRS sur le TX et le RP1, bande 2.4 GHz.
- **Même Binding Phrase** (lettres et chiffres) dans les deux firmwares. Elle remplace la procédure de bind avec une radio.
- Regulatory Domain : UE (EU_CE2400 ou ISM2G4 selon la version proposée).

## RP1 RadioMaster (par Wi-Fi)
1. Configurator : Category `RadioMaster 2.4 GHz`, Device `RadioMaster RP1 2.4GHz RX`, méthode `WiFi`, **Build** → `firmware.bin.gz` (ne pas décompresser).
2. Alimenter le RP1 en 5 V, TX éteint, attendre ~60 s : LED en clignotement rapide = mode Wi-Fi.
3. Se connecter au réseau `ExpressLRS RX` (mot de passe `expresslrs`), ouvrir `http://10.0.0.1/`, onglet Update, envoyer le fichier.
4. Attendre le retour du clignotement lent avant de couper.

## Micro TX BetaFPV
Flashé par son port USB-C avec le même Configurator (cible BETAFPV Micro 2.4GHz TX, même version et même phrase).

## État de la LED du RP1
- Clignotement lent : attend un TX.
- Clignotement très rapide : mode Wi-Fi (arrive après ~60 s sans TX). Couper et rallumer une fois le TX en ligne.
- Fixe : lien établi.

## Écran du module TX
« No handset » = le module ne reçoit pas de trames RC sur sa ligne CRSF (script du Pi non lancé, ou câblage). Il passe à la connexion dès que `crsf_test.py` tourne.
