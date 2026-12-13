#!/usr/bin/env python3
"""Génère kestrel-fc.kicad_pcb (33 x 33 mm, 4 couches) depuis le schéma : netlist KiCad -> empreintes -> placement -> carte vierge à router.
Usage : python3 gen_pcb.py   (puis route_pcb.py)"""
import csv, math, os, re, subprocess, sys
import pcbnew

ICI = os.path.dirname(os.path.abspath(__file__))
NOM = "kestrel-fc"
FP_LIB = "/usr/share/kicad/footprints"
if not os.path.isdir(FP_LIB):  # macOS : KiCad de l'app
    FP_LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
W = H = 33.0
MM = pcbnew.FromMM


def VI(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


# ------------------------------------------------------------------ netlist du schéma (source de vérité)
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "--output", "/tmp/kfc.net", f"{ICI}/{NOM}.kicad_sch"],
               check=True, capture_output=True)
txt = open("/tmp/kfc.net", encoding="utf-8").read()
nets_txt = txt[txt.index("(nets"):]
NETS = {}
for blk in re.split(r"\n\t\t\(net\n", nets_txt)[1:]:
    nom = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    NETS[nom] = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk)
PADNET = {}
for n, nd in NETS.items():
    if n.startswith("unconnected-"):
        continue
    for r, p in nd:
        PADNET[(r, p)] = n

# uuid des symboles du schéma (pour lier empreintes <-> symboles)
sch = open(f"{ICI}/{NOM}.kicad_sch", encoding="utf-8").read()
UUID = {}
for m in re.finditer(r'\(symbol \(lib_id "[^"]+"\) \(at [^)]*\) \(unit 1\) .*?\(uuid "([0-9a-f\-]+)"\).*?\(instances \(project "[^"]+" \(path "[^"]+" \(reference "([^"]+)"\)', sch):
    UUID[m.group(2)] = m.group(1)

BOM = {}
for r in csv.DictReader(open(f"{ICI}/bom.csv", encoding="utf-8"), delimiter=";"):
    if r["empreinte"]:
        BOM[r["ref"]] = (r["valeur"], r["empreinte"], r["description"])

# ------------------------------------------------------------------ placement fixe, face avant : ref -> (x, y, rot)
FIXE_F = {
    "U5": (-2.0, 0.0, 0),            # STM32
    "J3": (-13.87, 0.0, 270),        # USB-C, bord gauche, ouverture vers -x (bord de carte à x = -16,5 : débord 1,1 mm)
    "J6": (0.0, -13.0, 0),           # CAPTEURS 12 broches, bord haut
    "J4": (13.0, -4.0, 270),         # RP1, bord droit
    "J5": (13.0, 6.0, 270),          # GPS, bord droit
    "J7": (-6.5, 13.0, 180),         # EJECTION, bord bas
    "J1": (3.5, 13.2, 0),            # BAT+
    "J2": (8.0, 13.2, 0),            # BAT-
    "SW1": (7.2, -2.9, 90),
    "SW2": (7.2, 3.0, 90),
    "LED1": (-14.0, -8.5, 0),
    "LED2": (-10.5, -8.5, 0),
}
TROUS = [(-15, -15), (15, -15), (-15, 15), (15, 15)]
KEEP_R = 2.9                         # rayon d'exclusion autour des trous M2 (trou 1,1 + 1,8 de marge)

# ------------------------------------------------------------------ carte
board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = MM(0.127)
ds.m_MinClearance = MM(0.127)
ds.m_ViasMinSize = MM(0.45)
ds.m_MinThroughDrill = MM(0.2)
ds.m_HoleClearance = MM(0.19)       # limite de l'empreinte USB-C GCT (0,194 mm entre languette NPTH et pastille)
ds.m_HoleToHoleMin = MM(0.25)
ds.m_CopperEdgeClearance = MM(0.3)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(MM(0.127))
nc.SetTrackWidth(MM(0.15))
nc.SetViaDiameter(MM(0.45))
nc.SetViaDrill(MM(0.2))
# classe « Puissance » : rails de l'alimentation en 0,25 mm
try:
    np_ = pcbnew.NETCLASS("Puissance")
    np_.SetClearance(MM(0.127)); np_.SetTrackWidth(MM(0.25)); np_.SetViaDiameter(MM(0.45)); np_.SetViaDrill(MM(0.2))
    ds.m_NetSettings.SetNetclass("Puissance", np_)
    for pat in ("VBAT", "BAT_IN", "BAT_F", "V_BUCK", "BUCK_SW", "+5V", "+3V3", "VBUS"):
        ds.m_NetSettings.SetNetclassPatternAssignment(pat, "Puissance")
    print("classe Puissance définie")
except Exception as e:
    print("classe Puissance non définie :", e)

netobj = {}
for n in NETS:
    if n.startswith("unconnected-"):
        continue
    ni = pcbnew.NETINFO_ITEM(board, n)
    board.Add(ni)
    netobj[n] = ni

# contour à coins arrondis (R1,5, concentrique aux trous M2 : style carte FC de drone)
RC = 1.5
c = W / 2 - RC
for (x1, y1, x2, y2) in [(c, -H / 2, -c, -H / 2), (W / 2, -c, W / 2, c), (-c, H / 2, c, H / 2), (-W / 2, c, -W / 2, -c)]:
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(VI(x1, y1)); s.SetEnd(VI(x2, y2)); s.SetWidth(MM(0.1))
    board.Add(s)
d45 = RC * math.sqrt(0.5)
for (s0, m0, e0) in [((-W / 2, -c), (-c - d45, -c - d45), (-c, -H / 2)),
                      ((c, -H / 2), (c + d45, -c - d45), (W / 2, -c)),
                      ((W / 2, c), (c + d45, c + d45), (c, H / 2)),
                      ((-c, H / 2), (-c - d45, c + d45), (-W / 2, c))]:
    a = pcbnew.PCB_SHAPE(board)
    a.SetShape(pcbnew.SHAPE_T_ARC)
    a.SetArcGeometry(VI(*s0), VI(*m0), VI(*e0))
    a.SetLayer(pcbnew.Edge_Cuts)
    a.SetWidth(MM(0.1))
    board.Add(a)

# trous de fixation M2 (entraxe 30 x 30)
for i, (x, y) in enumerate(TROUS):
    f = pcbnew.FootprintLoad(f"{FP_LIB}/MountingHole.pretty", "MountingHole_2.2mm_M2")
    f.SetReference(f"H{i+1}")
    board.Add(f)
    f.SetPosition(VI(x, y))
    f.Reference().SetVisible(False); f.Value().SetVisible(False)

# ------------------------------------------------------------------ chargement des empreintes
FPS = {}
for ref, (val, fpid, descr) in BOM.items():
    lib, nom = fpid.split(":")
    if ref.startswith("TP"):
        nom = "TestPoint_Pad_D1.0mm"          # pastilles de test de 1 mm : gain de place
    f = pcbnew.FootprintLoad(f"{FP_LIB}/{lib}.pretty", nom)
    if f is None:
        sys.exit(f"empreinte introuvable {lib}:{nom}")
    f.SetReference(ref)
    f.SetValue(val.split(" ", 1)[1] if re.match(r"^(0603|0805|1206) ", val) else val)
    FPS[ref] = f


def rect_cour(f, rot, marge=0.0):
    """Rectangle (w, h) du courtyard à rot 0 / 90 (+ marge de chaque côté)."""
    bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0:
        bb = f.GetBoundingBox(False, False)
    w, h = pcbnew.ToMM(bb.GetWidth()) + 2 * marge, pcbnew.ToMM(bb.GetHeight()) + 2 * marge
    cx = pcbnew.ToMM(bb.GetX() + bb.GetWidth() // 2) - pcbnew.ToMM(f.GetPosition().x)
    cy = pcbnew.ToMM(bb.GetY() + bb.GetHeight() // 2) - pcbnew.ToMM(f.GetPosition().y)
    return w, h, cx, cy


def poser(ref, x, y, rot, face):
    f = FPS[ref]
    board.Add(f)
    f.SetOrientationDegrees(rot)
    f.SetPosition(VI(x, y))
    if face == "B":
        f.Flip(f.GetPosition(), False)
    for p in f.Pads():
        net = PADNET.get((ref, p.GetPadName()))
        if net:
            p.SetNet(netobj[net])


OCC = {"F": [], "B": []}       # rectangles occupés (x0, y0, x1, y1)


def occuper(face, x0, y0, x1, y1):
    OCC[face].append((x0, y0, x1, y1))


def libre(face, r, m=0.0):
    x0, y0, x1, y1 = r
    for a in OCC[face]:
        if min(x1 + m, a[2]) - max(x0 - m, a[0]) > 0 and min(y1 + m, a[3]) - max(y0 - m, a[1]) > 0:
            return False
    return True


# trous : exclusion sur les deux faces
for (x, y) in TROUS:
    for face in "FB":
        occuper(face, x - KEEP_R, y - KEEP_R, x + KEEP_R, y + KEEP_R)

# pièces fixes (face avant) : rectangle exact du courtyard après pose
for ref, (x, y, rot) in FIXE_F.items():
    poser(ref, x, y, rot, "F")
    bb = FPS[ref].GetCourtyard(pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0:
        bb = FPS[ref].GetBoundingBox(False, False)
    occuper("F", pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
# le STM32 et les connecteurs occupent aussi leur zone côté B sous les pastilles traversantes seulement (USB-C : languettes du blindage)
occuper("B", -18.2, -5.9, -8.9, 5.9)      # languettes du blindage USB-C (traversantes) + bord

# position des pastilles de pièces déjà posées : net -> liste de (x, y)
def pads_xy(ref):
    return [(p.GetPadName(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in FPS[ref].Pads()]


GROS = {"GND", "+3V3", "+5V", "VBAT"}
POSEES = set(FIXE_F)


def pos_net(net, exclure=None):
    out = []
    for r in POSEES:
        if r == exclure:
            continue
        for (n, x, y) in pads_xy(r):
            if PADNET.get((r, n)) == net:
                out.append((x, y))
    return out


mcu = {n: (x, y) for (n, x, y) in pads_xy("U5")}
ANCRE_MANUELLE = {          # ref -> (x, y) quand les deux nets sont des rails
    "C13": mcu["64"], "C14": mcu["48"], "C15": mcu["32"], "C16": mcu["19"], "C17": mcu["13"], "C18": mcu["1"],
    "C19": mcu["19"], "C20": mcu["13"], "C21": mcu["31"], "C22": mcu["47"],
    "C1": (3.5, 11.0), "C2": (3.5, 11.0), "C3": (6.0, 8.0), "D1": (5.0, 11.0), "F1": (5.0, 11.0),
    "C8": (9.0, 8.0), "C9": (9.0, 8.0), "C10": (9.0, 8.0), "C11": (9.0, 8.0),
}
ORDRE = (["C21", "C22", "C13", "C14", "C15", "C16", "C17", "C18", "C19", "C20", "Y1", "C24", "C25", "C23", "R12", "R13"]
         + ["U4", "C12", "R9"] + ["U3", "C8" if False else "C23"] * 0
         + ["F1", "D1", "Q1", "R1", "C1", "C2", "U1", "C4", "L1", "C5", "C6", "R4", "R5", "R6", "C7", "D2", "D3", "C8", "C9", "U2", "C10", "C11",
            "R2", "R3", "C3", "R7", "R8", "U3", "R14", "R15", "R10", "R11", "R16", "R17", "R18", "R19", "R20", "R21"]
         + [f"TP{i}" for i in range(1, 20)])
vus, ORDRE2 = set(), []
for r in ORDRE:
    if r in FPS and r not in FIXE_F and r not in vus:
        vus.add(r)
        ORDRE2.append(r)
for r in FPS:
    if r not in FIXE_F and r not in vus:
        ORDRE2.append(r)

ZONE_B = (-16.0, -16.0, 16.0, 16.0)
PLACE = {}
non_places = []
for ref in ORDRE2:
    f = FPS[ref]
    nets_ref = {PADNET.get((ref, p.GetPadName())) for p in f.Pads()} - {None}
    pts = []
    for n in nets_ref - GROS:
        pts += pos_net(n, exclure=ref)
    if ref in ANCRE_MANUELLE:
        ax, ay = ANCRE_MANUELLE[ref]
    elif pts:
        ax, ay = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    else:
        ax, ay = (0.0, 0.0) if ref.startswith("TP") is False else (0.0, 11.0)
    best = None
    for face in (("B", "F") if ref.startswith("TP") else ("B",)):
      for rot in (0, 90):
          w, h, cx, cy = rect_cour(f, rot)
          if rot == 90:
              w, h, cx, cy = h, w, -cy, cx
          w2, h2 = w + 0.3, h + 0.3
          x = ZONE_B[0] + w2 / 2
          while x <= ZONE_B[2] - w2 / 2 + 1e-6:
              y = ZONE_B[1] + h2 / 2
              while y <= ZONE_B[3] - h2 / 2 + 1e-6:
                  r = (x + cx - w2 / 2, y + cy - h2 / 2, x + cx + w2 / 2, y + cy + h2 / 2)
                  d = math.hypot(x - ax, y - ay)
                  if (best is None or d < best[0]) and libre(face, r):
                      best = (d, x, y, rot, r, face)
                  y += 0.25
              x += 0.25
    if best is None:
        non_places.append(ref)
        continue
    d, x, y, rot, r, face = best
    poser(ref, x, y, rot, face)
    occuper(face, *r)
    POSEES.add(ref)
    PLACE[ref] = (round(x, 2), round(y, 2), rot, face)
print("non placés :", non_places)

# ------------------------------------------------------------------ textes / sérigraphie
for ref, f in FPS.items():
    f.Reference().SetVisible(False)
    garder = ref.startswith("TP") or ref in ("J6", "J7")
    f.Value().SetVisible(garder)
    if garder:
        f.Value().SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
        f.Value().SetTextThickness(MM(0.15))
        f.Value().SetLayer(pcbnew.B_SilkS if f.GetLayer() == pcbnew.B_Cu else pcbnew.F_SilkS)


def texte(t, x, y, taille, layer, rot=0, miroir=False):
    p = pcbnew.PCB_TEXT(board)
    p.SetText(t)
    p.SetPosition(VI(x, y))
    p.SetTextSize(pcbnew.VECTOR2I(MM(taille), MM(taille)))
    p.SetTextThickness(MM(0.15))
    p.SetLayer(layer)
    if miroir:
        p.SetMirrored(True)
    if rot:
        p.SetTextAngleDegrees(rot)
    board.Add(p)


texte("RP1", 13.0, -10.3, 0.9, pcbnew.F_SilkS)
texte("GPS", 13.0, 11.7, 0.9, pcbnew.F_SilkS)
texte("PWR", -14.0, -6.7, 0.8, pcbnew.F_SilkS)
texte("USER", -10.5, -6.7, 0.8, pcbnew.F_SilkS)
texte("BOOT", 9.4, -2.9, 0.8, pcbnew.F_SilkS, rot=90)
texte("RESET", 9.4, 3.0, 0.8, pcbnew.F_SilkS, rot=90)
texte("BAT+", 3.5, 10.2, 0.9, pcbnew.F_SilkS)
texte("BAT-", 8.0, 10.2, 0.9, pcbnew.F_SilkS)
texte("KESTREL-FC V0.1", -1.5, -9.0, 0.8, pcbnew.B_SilkS, miroir=True)

# ------------------------------------------------------------------ liens schéma <-> PCB
for ref, f in FPS.items():
    if ref in UUID:
        f.SetPath(pcbnew.KIID_PATH(f"/{UUID[ref]}"))
    lib, nom = BOM[ref][1].split(":")
    f.SetFPID(pcbnew.LIB_ID(lib, nom if not ref.startswith("TP") else "TestPoint_Pad_D1.0mm"))

# ------------------------------------------------------------------ plan de masse GND (couche In1.Cu), sans remplissage
gnd = netobj["GND"]
z = pcbnew.ZONE(board)
z.SetLayer(pcbnew.In1_Cu)
z.SetNet(gnd)
po = z.Outline()
po.NewOutline()
for (px, py) in [(-W/2 + 0.2, -H/2 + 0.2), (W/2 - 0.2, -H/2 + 0.2), (W/2 - 0.2, H/2 - 0.2), (-W/2 + 0.2, H/2 - 0.2)]:
    po.Append(MM(px), MM(py))
z.SetMinThickness(MM(0.15))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
board.Add(z)

pcbnew.SaveBoard(f"{ICI}/{NOM}.kicad_pcb", board)
print("écrit", f"{NOM}.kicad_pcb", "-", len(FPS), "empreintes,", len(PLACE), "placées en face B")
print("par face :", {f_: sum(1 for v in PLACE.values() if v[3] == f_) for f_ in "FB"})
