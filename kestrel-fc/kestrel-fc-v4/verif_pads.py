#!/usr/bin/env python3
"""Vérifie pastille par pastille que le PCB et le schéma sont d'accord (contrôle que le DRC ne fait pas).
Sortie : 0 écart attendu. Les PWR_FLAG (schéma seul) et les broches « unconnected- » n'ont pas de pastille : normal."""
import re, subprocess, sys, tempfile

subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                "--output", f"{tempfile.gettempdir()}/kfc_pads.net", "kestrel-fc.kicad_sch"], check=True, capture_output=True)

# netlist du schéma
t = open(f"{tempfile.gettempdir()}/kfc_pads.net", encoding="utf-8").read()
t = t[t.index("(nets"):]
sch = {}
for blk in re.split(r"\n\t\t\(net\n", t)[1:]:
    nom = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    for ref, pin in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk):
        sch[(ref, pin)] = nom

# pastilles du PCB, ligne par ligne (net écrit « (net "NOM") » dans les fichiers générés)
pcb = open("kestrel-fc.kicad_pcb", encoding="utf-8").read()
pads = {}
cur_fp = cur_pad = None
for line in pcb.splitlines():
    if line.startswith("\t(footprint "):
        cur_fp = cur_pad = None
    elif line.startswith('\t\t(property "Reference" '):
        cur_fp = re.search(r'"([^"]+)"$', line.strip()).group(1)
    elif line.startswith('\t\t(pad "'):
        m = re.search(r'"([^"]+)"', line.split("(pad ", 1)[1])
        cur_pad = m.group(1) if m else None          # trou de fixation : nom vide
    elif line.startswith("\t\t)") or line.startswith("\t("):
        cur_pad = None
    elif line.startswith("\t\t\t(net ") and cur_fp and cur_pad:
        m = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', line)
        if m:
            pads[(cur_fp, cur_pad)] = m.group(1)
            cur_pad = None

ecarts = 0
for k, net in sorted(sch.items()):
    if k[0].startswith("FLG") or net.startswith("unconnected-"):
        continue
    if pads.get(k) != net:
        ecarts += 1
        print("  ECART", k[0], "pastille", k[1], ": schéma", net, "≠ PCB", pads.get(k))
print(f"{len(sch)} broches au schéma, {len(pads)} pastilles au PCB, écarts : {ecarts}")
sys.exit(1 if ecarts else 0)
