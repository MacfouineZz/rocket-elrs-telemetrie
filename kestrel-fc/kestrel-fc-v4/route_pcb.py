#!/usr/bin/env python3
"""Routage 4 couches par Freerouting : export DSN -> freerouting-cli -> import SES -> plans de masse -> sauvegarde.
Usage : python3 route_pcb.py [passes]"""
import os, subprocess, sys
import pcbnew

ICI = os.path.dirname(os.path.abspath(__file__))
NOM = "kestrel-fc"
passes = next((a for a in sys.argv[1:] if a.isdigit()), "12")
pcb = f"{ICI}/{NOM}.kicad_pcb"
os.makedirs(f"{ICI}/routage", exist_ok=True)
dsn, ses = f"{ICI}/routage/{NOM}.dsn", f"{ICI}/routage/{NOM}.ses"
cli = os.path.expanduser("~/Applications/freerouting/cli/freerouting-cli")
MM = pcbnew.FromMM
W = H = 33.0

if "--import-only" not in sys.argv:
    board = pcbnew.LoadBoard(pcb)
    for t in list(board.GetTracks()):
        board.Remove(t)
    pcbnew.SaveBoard(pcb, board)
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        sys.exit("échec export DSN")
    if os.path.exists(ses):
        os.remove(ses)
    r = subprocess.run([cli, "-de", dsn, "-do", ses, "-mp", passes, "-l", "en"], capture_output=True, text=True, timeout=3300)
    print(r.stdout[-1200:])
if not os.path.exists(ses):
    sys.exit("pas de .ses : lancer freerouting-cli à la main (routage/fr.log)")
board = pcbnew.LoadBoard(pcb)
if not pcbnew.ImportSpecctraSES(board, ses):
    sys.exit("échec import SES")
# plans de masse : In1.Cu déjà posé par le générateur ; on ajoute GND sur F.Cu et B.Cu pour la couture
gnd = board.FindNet("GND")
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(gnd)
    po = z.Outline()
    po.NewOutline()
    for (px, py) in [(-W/2 + 0.2, -H/2 + 0.2), (W/2 - 0.2, -H/2 + 0.2), (W/2 - 0.2, H/2 - 0.2), (-W/2 + 0.2, H/2 - 0.2)]:
        po.Append(MM(px), MM(py))
    z.SetMinThickness(MM(0.15))
    z.SetLocalClearance(MM(0.15))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    board.Add(z)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
pcbnew.SaveBoard(pcb, board)
print("OK ->", pcb)
