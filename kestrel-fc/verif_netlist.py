#!/usr/bin/env python3
"""Vérifie la netlist exportée par KiCad contre les intentions du générateur (refs_nets) : 0 écart attendu."""
import re, subprocess, sys
sys.argv = ["x"]
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "--output", "/tmp/kfc.net", "kestrel-fc.kicad_sch"],
               check=True, capture_output=True)
t = open("/tmp/kfc.net", encoding="utf-8").read()
t = t[t.index("(nets"):]
nets = {}
for blk in re.split(r"\n\t\t\(net\n", t)[1:]:
    nom = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    nets[nom] = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk)
print(len(nets), "nets")
for n, nd in sorted(nets.items()):
    if len(nd) < 2:
        print("  un seul noeud :", n, nd)
exec(open("gen_sch.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ sortie")[0])
pin2net = {(r, p): n for n, nd in nets.items() for r, p in nd}
ecarts = 0
for ref, pp in S.refs_nets.items():
    for pin, net in pp.items():
        if net is None:
            continue
        got = pin2net.get((ref, pin))
        if got != net:
            ecarts += 1
            print("  ECART", ref, pin, "attendu", net, "obtenu", got)
print("écarts :", ecarts)
