# KESTREL-FC : carte cerveau (schéma + PCB)

- `kestrel-fc.kicad_sch` / `.kicad_pcb` / `.kicad_pro` : projet KiCad 10 (schéma sur une feuille A3, PCB 33 × 33 mm 4 couches).
- `kestrel-fc.pdf` : export du schéma. `bom.csv` : liste des composants.
- `fabrication/` : `kestrel-fc_gerbers.zip` (Gerbers + perçage), aperçus SVG dessus/dessous.
- `rapports/` : ERC et DRC.
- `gen_sch.py` génère le schéma ; `gen_pcb.py` génère le PCB (placement) ; `route_pcb.py --import-only` importe le routage ; `chaine_pcb.sh` enchaîne tout (+ DRC + Gerbers). `symlib.py` lit les symboles KiCad ; `verif_netlist.py` compare la netlist KiCad aux intentions.

## Refaire le routage (Freerouting)
1. `python3 gen_pcb.py`, puis exporter le DSN (`pcbnew.ExportSpecctraDSN`) vers `routage/kestrel-fc.dsn`.
2. `FREEROUTING__ROUTER__OPTIMIZER__ENABLED=false freerouting-cli -de routage/kestrel-fc.dsn -do routage/kestrel-fc.ses -mp 12 -l en` (environ 5 minutes ; **sans cette variable l'optimiseur tourne plus de 30 minutes**).
3. `./chaine_pcb.sh`.

Les règles (piste 0,15 mm, isolation 0,127 mm, via 0,45/0,2 mm, classe « Puissance » 0,25 mm) sont dans `kestrel-fc.kicad_pro`, écrit par `gen_sch.py`.
