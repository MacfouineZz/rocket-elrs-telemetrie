# Journal

## 11.12.2026
- Idée : télémétrie ELRS bon marché. RP1 dans la fusée, Micro TX au sol, lu par un Pi 2 (SSH).
- Décisions : projet séparé d'avionique-v2/v3 ; plan en 6 phases dans `PLAN-PROJET.pdf`.
- Points ouverts du plan : carte 30×30 trop grande pour un tube de 29 mm ; STM32 ou ESP32 ; gyroscope nécessaire pour l'attitude ; consulter un club avant tout essai pyro.
- Pi 2 installé (Raspberry Pi OS Lite), UART activé, scripts de test lancés : **lien TX ↔ RP1 établi**, trames reçues.
- Découvert : l'écran OLED + bouton du Micro TX permettent de régler bind, puissance et cadence sans radio EdgeTX. Le module n'émet qu'une fois que le Pi lui envoie des trames RC (« No handset » sinon).
- Valeurs de qualité du lien (`crsf_lien.py`) vérifiées : cohérentes.
- Pièges SSH (clé d'hôte, utilisateur, clavier AZERTY) : voir `installation-pi.md`.

## À faire ensuite
1. Vérifier le décodage de `crsf_lien.py` (RSSI, LQ, SNR) et tester en éloignant le RP1.
2. Boîtier 3D : mesurer le module (dimensions, position des ports, ventilateur), choisir une ou deux boîtes.
3. Source de télémétrie côté fusée (ESP32 ou adaptateur USB-série) avec altitude simulée.
4. Journal CSV sur le Pi, puis tests de portée à 100 m / 500 m / 1 km.
