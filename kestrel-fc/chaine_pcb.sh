#!/bin/bash
# Chaîne complète : schéma -> contrôles -> PCB -> import du routage (routage/kestrel-fc.ses) -> DRC -> Gerbers.
# Pour refaire le routage : python3 gen_pcb.py, exporter le DSN, lancer freerouting-cli (voir LISEZMOI.md), puis relancer ce script.
set -e
cd "$(dirname "$0")"
# macOS : python de l'app KiCad (pcbnew) + kicad-cli dans le PATH ; Linux : python3/kicad-cli système
KIPY="/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9"
[ -x "$KIPY" ] && PY="$KIPY" || PY=python3
if [ -d "/Applications/KiCad/KiCad.app/Contents/MacOS" ]; then
  export PATH="/Applications/KiCad/KiCad.app/Contents/MacOS:$PATH"
  export KICAD10_SYMBOL_DIR="/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
fi
python3 gen_sch.py
kicad-cli sch erc --severity-all --format report --output rapports/erc.rpt kestrel-fc.kicad_sch > /dev/null 2>&1 || true
python3 verif_netlist.py | tail -1
python3 verif_pads.py
"$PY" gen_pcb.py | tail -2
"$PY" route_pcb.py --import-only | tail -1
kicad-cli pcb drc --severity-all --format report --output rapports/drc.rpt kestrel-fc.kicad_pcb > /dev/null 2>&1 || true
grep -E "^\*\* Found" rapports/drc.rpt
rm -rf fabrication/gerbers; mkdir -p fabrication/gerbers
kicad-cli pcb export gerbers --output fabrication/gerbers/ --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts" kestrel-fc.kicad_pcb > /dev/null 2>&1
kicad-cli pcb export drill --output fabrication/gerbers/ --format excellon --drill-origin absolute --excellon-units mm kestrel-fc.kicad_pcb > /dev/null 2>&1
(cd fabrication && rm -f kestrel-fc_gerbers.zip && zip -q -r kestrel-fc_gerbers.zip gerbers && ls -la kestrel-fc_gerbers.zip)
kicad-cli pcb export svg --output fabrication/dessus.svg --layers "F.Cu,F.Silkscreen,Edge.Cuts" --page-size-mode 2 --exclude-drawing-sheet kestrel-fc.kicad_pcb > /dev/null 2>&1
kicad-cli pcb export svg --output fabrication/dessous.svg --layers "B.Cu,B.Silkscreen,Edge.Cuts" --mirror --page-size-mode 2 --exclude-drawing-sheet kestrel-fc.kicad_pcb > /dev/null 2>&1
echo FINI
