# Journal

## 11.12.2026
- Idée : télémétrie ELRS bon marché. RP1 dans la fusée, Micro TX au sol, lu par un Pi 2 (SSH).
- Décisions : projet séparé d'avionique-v2/v3 ; plan en 6 phases dans `PLAN-PROJET.pdf`.
- Points ouverts du plan : carte 30×30 trop grande pour un tube de 29 mm ; STM32 ou ESP32 ; gyroscope nécessaire pour l'attitude ; consulter un club avant tout essai pyro.
- Pi 2 installé (Raspberry Pi OS Lite), UART activé, scripts de test lancés : **lien TX ↔ RP1 établi**, trames reçues.
- Découvert : l'écran OLED + bouton du Micro TX permettent de régler bind, puissance et cadence sans radio EdgeTX. Le module n'émet qu'une fois que le Pi lui envoie des trames RC (« No handset » sinon).
- Valeurs de qualité du lien (`crsf_lien.py`) vérifiées : cohérentes.
- Pièges SSH (clé d'hôte, utilisateur, clavier AZERTY) : voir `installation-pi.md`.

## 13.12.2026
- Boîtier 3D de la station sol imprimé (case cochée).
- `crsf_lien.py` : RSSI converti en dBm réels (ELRS émet 234 = -22 dBm) + estimation de distance (100 mW, 2,4 GHz, vue directe).
- Re-vérification KESTREL-FC sur Mac (KiCad 10.0.7) : ERC 0 ; DRC 0 erreur, 0 non-connecté (81 avertissements sérigraphie connus) ; netlist = intentions (81 nets, 0 écart) ; 273 pastilles PCB comparées aux broches du schéma : 0 écart ; boîtiers et valeurs conformes à la fiche (LQFP-64, SOIC-8 5,3 mm, buck 5,18 V, diviseur 8,4 V→2,7 V, CC 5,1 kΩ, pull-ups, éjection 330 Ω + 10 kΩ).
- Quartz figé (8 MHz CL 12 pF, ±20 ppm → C24/C25 = 16 pF), L1 = NR4018T100M, **contour à coins arrondis R1,5 mm** (concentrique aux trous M2, look FC de drone). Chaîne complète relancée sur le Mac (python pcbnew de l'app KiCad + kicad-cli) : ERC 0, DRC 0 erreur (81 avertissements sérigraphie inchangés), netlist avant/après identique (81 nets), Gerbers/PDF/SVG régénérés. La chaîne est désormais portable (chemins Mac ajoutés aux générateurs) et inclut `verif_pads.py` (contrôle pastille par pastille schéma = PCB).
- **Dossier du projet déplacé** : `projet-fusee/telemetrie-elrs` → `projet/fusée/Telemetrie ELRS/` (réorganisation de l'auteur). La carte vit dans `kestrel-fc/kestrel-fc-vN` (v4 = version courante, une nouvelle version à chaque étape marquante ; v1-v3 = états figés antérieurs). Le dépôt local ayant été supprimé avant un push, le travail du 13.12 a été reconstruit : clone GitHub + rejoue de la chaîne + `crsf_lien.py` récupéré du Pi. **Leçon : pousser sur GitHub plus souvent.**
- **Simulation du buck** (`kestrel-fc-v4/sim_buck.py`) : Vout = 5,18 V sur toute la plage (6,6-8,4 V × 0,15-0,5 A), démarrage propre ~4 ms, courant d'inductance ≤ 1,15 A (Isat NR4018T100M 1,5 A, limite TPS54202 2 A). Ondulation simulée pessimiste (cycle limite du PI idéalisé) ; en régime établi l'ondulation théorique est ~2 mV. Règles JLCPCB relues : piste/isolation/via/perçage tous OK ; seule la marge fine des trous M2 (0,4 mm, tolérance de routage ±0,2 mm) reste le risque connu, repli M3 documenté.

## À faire ensuite
1. Tester le lien en éloignant le RP1 (RSSI corrigé le 13.12 ; à recouper : le champ d[8] lu comme « LQ descendant » pourrait être la puissance d'émission).
2. Source de télémétrie côté fusée (ESP32 ou adaptateur USB-série) avec altitude simulée.
3. Journal CSV sur le Pi, puis tests de portée à 100 m / 500 m / 1 km.
4. **Pousser le dépôt local sur GitHub** (il est en avance de plusieurs commits).
