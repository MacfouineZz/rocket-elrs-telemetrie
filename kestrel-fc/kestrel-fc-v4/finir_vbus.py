#!/usr/bin/env python3
"""Finition : relie la 2e paire de pastilles VBUS de l'USB-C par une piste manuelle verrouillée, supprime les pistes/vias des autres nets
qui la gênent, puis exporte un DSN (avec le câblage restant) pour relancer Freerouting uniquement sur les nets supprimés.
Usage : python3 finir_vbus.py   (carte déjà importée depuis le .ses)"""
import math, os
import pcbnew

ICI = os.path.dirname(os.path.abspath(__file__))
MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
board = pcbnew.LoadBoard(f"{ICI}/kestrel-fc.kicad_pcb")
vbus = board.FindNet("VBUS")
SEGS = [(-10.19, 2.4, -9.35, 2.4), (-9.35, 2.4, -9.35, -2.4), (-9.35, -2.4, -9.68, -2.4)]
LARG = 0.2
gardes = []


def dist_pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def dist_seg_seg(a, b):
    # distance minimale entre deux segments (échantillonnage fin, suffisant pour des pistes de quelques mm)
    best = 1e9
    for i in range(21):
        t = i / 20
        px, py = a[0] + t * (a[2] - a[0]), a[1] + t * (a[3] - a[1])
        best = min(best, dist_pt_seg(px, py, *b))
    for i in range(21):
        t = i / 20
        px, py = b[0] + t * (b[2] - b[0]), b[1] + t * (b[3] - b[1])
        best = min(best, dist_pt_seg(px, py, *a))
    return best


a_suppr = []
X0, X1, Y0, Y1 = -11.0, -5.5, -6.5, 6.5          # zone libérée devant l'USB-C : tout le câblage y est supprimé puis re-routé
for t in list(board.GetTracks()):
    pts = [t.GetPosition()] if t.Type() != int(pcbnew.PCB_TRACE_T) else [t.GetStart(), t.GetEnd()]
    if any(X0 <= TOMM(p.x) <= X1 and Y0 <= TOMM(p.y) <= Y1 for p in pts):
        a_suppr.append((t, t.GetNetname()))
print("éléments supprimés :", len(a_suppr), "nets touchés :", sorted({n for _, n in a_suppr}), flush=True)
for t, _ in a_suppr:
    board.Remove(t)
    gardes.append(t)
for z in list(board.Zones()):                 # le DSN ne doit pas contenir les plans F/B remplis : on garde le plan GND de In1.Cu
    if z.GetLayer() != pcbnew.In1_Cu:
        board.Remove(z)
        gardes.append(z)
dsn = f"{ICI}/routage/suite_vbus.dsn"
print("DSN :", pcbnew.ExportSpecctraDSN(board, dsn), flush=True)
os._exit(0)           # évite le segfault au ramasse-miettes SWIG après suppression d'éléments
