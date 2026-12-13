#!/usr/bin/env python3
"""Agrège le BOM de KESTREL-FC pour N cartes, avec quantités minimales de commande (MOQ).
Sortie : commande/bom-3-cartes.csv (une ligne par type de pièce)."""
import csv, re
from collections import defaultdict

N = 3
bom = list(csv.DictReader(open("bom.csv", encoding="utf-8"), delimiter=";"))
agg = defaultdict(lambda: {"refs": [], "fp": "", "val": "", "desc": ""})
for r in bom:
    val, fp = r["valeur"], r["empreinte"]
    if not fp:          # PWR_FLAG : pas de composant
        continue
    k = (val, fp)
    agg[k]["refs"].append(r["ref"])
    agg[k].update(fp=fp, val=val, desc=r["description"])

# MOQ par catégorie (règles LCSC usuelles, à vérifier sur le site)
def moq(val, fp):
    v = val.split()
    if fp.startswith("Resistor"):
        return 100, 100
    if fp.startswith("Capacitor"):
        return 20, 20
    if "TestPoint" in fp:
        return None, None          # pas de composant à acheter
    if "SolderWirePad" in fp or "MountingHole" in fp:
        return None, None
    if fp.startswith("LED"):
        return 10, 10
    if "Crystal" in fp:
        return 10, 10
    if "Fuse" in fp or "Diode" in fp or "TO_SOT" in fp or "Inductor" in fp or "Button" in fp:
        return 10, 10
    return 5, 5                     # connecteurs, MCU, flash…

lignes = []
for (val, fp), d in sorted(agg.items(), key=lambda x: x[1]["fp"]):
    m, mult = moq(val, fp)
    if m is None:
        print(f"  (sans achat) {val} : {', '.join(d['refs'])}")
        continue
    q = max(len(d["refs"]) * N, m)
    q = -(-q // mult) * mult
    lignes.append({"quantite": q, "valeur": val, "empreinte": fp,
                   "nb_sur_carte": len(d["refs"]), "refs": " ".join(d["refs"])})

with open("../commande/bom-3-cartes.csv", "w", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["quantite", "valeur", "empreinte", "nb_sur_carte", "refs"], delimiter=";")
    w.writeheader()
    w.writerows(lignes)

tot = sum(int(l["quantite"]) for l in lignes)
print(f"{len(lignes)} lignes, {tot} composants commandés pour {N} cartes (MOQ inclus)")
