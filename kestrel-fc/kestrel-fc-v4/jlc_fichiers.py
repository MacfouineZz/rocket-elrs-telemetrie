#!/usr/bin/env python3
"""Génère les fichiers BOM et CPL au format JLCPCB (CSV à virgules, sans TP/pastilles)."""
import csv, re
from collections import defaultdict

# --- BOM JLC : Designator,Value,Quantity (une ligne par valeur, refs regroupées) ---
bom = list(csv.DictReader(open("bom.csv", encoding="utf-8"), delimiter=";"))
agg = defaultdict(list)
for r in bom:
    if not r["empreinte"] or "TestPoint" in r["empreinte"] or "SolderWirePad" in r["empreinte"]:
        continue
    agg[r["valeur"]].append(r["ref"])

with open("../commande/jlc-bom.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Value", "Quantity"])
    for val, refs in sorted(agg.items(), key=lambda x: (x[0].split()[-1], x[0])):
        w.writerow([",".join(refs), val, len(refs)])
print(f"BOM JLC : {len(agg)} lignes")

# --- CPL JLC : Designator, Mid X, Mid Y, Layer, Rotation ---
pos = list(csv.DictReader(open("fabrication/kestrel-fc-pos.csv", encoding="utf-8")))
with open("../commande/jlc-cpl.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    n = 0
    for p in pos:
        if "TestPoint" in (p.get("Package") or "") or "SolderWirePad" in (p.get("Package") or ""):
            continue
        w.writerow([p["Ref"], p["PosX"], p["PosY"], p["Side"], p["Rot"]])
        n += 1
print(f"CPL JLC : {n} composants")
