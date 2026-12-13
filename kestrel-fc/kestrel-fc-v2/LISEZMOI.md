# KESTREL-FC : schéma de la carte cerveau

- `kestrel-fc.kicad_sch` / `.kicad_pro` : à ouvrir dans KiCad 10 (une feuille A3, zones fonctionnelles).
- `kestrel-fc.pdf` : export du schéma.
- `bom.csv` : liste des composants (référence ; valeur ; empreinte ; description).
- `gen_sch.py` : génère le schéma (`python3 gen_sch.py`). `symlib.py` lit les symboles KiCad. `verif_netlist.py` compare la netlist KiCad aux intentions.
- Les connexions sont des étiquettes de net : deux broches portant le même nom sont reliées.
- Pas encore de PCB : prochaine étape après relecture du schéma.
