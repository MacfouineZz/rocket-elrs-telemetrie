#!/bin/bash
# Lance la mesure de qualité du lien depuis le Mac : copie le script sur le Pi puis l'exécute. Ctrl-C pour arrêter.
PI="${PI:?Indique le Pi : PI=utilisateur@IP ./lien.sh}"
cd "$(dirname "$0")" || exit 1
scp -q crsf_lien.py "$PI":~/ && ssh -t "$PI" python3 crsf_lien.py
