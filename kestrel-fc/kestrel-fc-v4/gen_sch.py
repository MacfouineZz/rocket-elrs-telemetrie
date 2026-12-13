#!/usr/bin/env python3
"""Génère kestrel-fc.kicad_sch (une seule feuille A3, zones fonctionnelles encadrées) + kestrel-fc.kicad_pro.
Symboles réels des bibliothèques KiCad. Connexions par étiquettes globales de net (stub de 2,54 mm sur chaque broche).
Usage : python3 gen_sch.py"""
import json, math, os, re, uuid
from symlib import flat, pins, prop_pos

NOM = "kestrel-fc"
ICI = os.path.dirname(os.path.abspath(__file__))
ROOT = str(uuid.uuid4())
BLEU = "(color 0 0 194 1)"
STUB = 2.54


def u():
    return str(uuid.uuid4())


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


class Feuille:
    def __init__(self):
        self.libs, self.symboles, self.fils, self.etiq, self.nc, self.textes, self.rects = {}, [], [], [], [], [], []
        self.cpt, self.bom, self.refs_nets = {}, [], {}
        self.occ = set()        # extrémités de broches déjà traitées (broches empilées)

    def ref(self, pre):
        self.cpt[pre] = self.cpt.get(pre, 0) + 1
        return f"{pre}{self.cpt[pre]}"

    def zone(self, x1, y1, x2, y2, titre, tx=None, ty=None, taille=5):
        self.rects.append(f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.254) (type default) {BLEU}) '
                          f'(fill (type none)) (uuid "{u()}"))')
        tx = x1 + 4 if tx is None else tx
        ty = y1 + 4 if ty is None else ty
        self.textes.append(f'(text "{esc(titre)}" (exclude_from_sim no) (at {f(tx)} {f(ty)} 0) '
                           f'(effects (font (size {taille} {taille}) {BLEU}) (justify left top)) (uuid "{u()}"))')

    def note(self, x, y, txt, taille=1.5, rot=0):
        self.textes.append(f'(text "{esc(txt)}" (exclude_from_sim no) (at {f(x)} {f(y)} {rot}) '
                           f'(effects (font (size {taille} {taille})) (justify left top)) (uuid "{u()}"))')

    def etiquette(self, net, x, y, rot):
        just = "left" if rot in (0, 90) else "right"
        self.etiq.append(f'(global_label "{esc(net)}" (shape passive) (at {f(x)} {f(y)} {rot}) (fields_autoplaced yes) '
                         f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid "{u()}") '
                         f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {f(x)} {f(y)} 0) '
                         f'(effects (font (size 1.27 1.27)) (hide yes))))')

    def placer(self, lib, nom, ref, valeur, fp, x, y, nets, descr="", pos_prop="lib", nc=True, rot=0):
        """nets : {numéro ou nom de broche: net}. pos_prop : 'lib' (positions de la bibliothèque) ou 'v2' (passif vertical)."""
        x, y = round(x / 1.27) * 1.27, round(y / 1.27) * 1.27
        lid = f"{lib}:{nom}"
        if lid not in self.libs:
            self.libs[lid] = flat(lib, nom).replace(f'(symbol "{nom}"', f'(symbol "{lid}"', 1)
        sid = u()
        lp = pins(lib, nom)
        t = math.radians(rot)
        ct, st = round(math.cos(t)), round(math.sin(t))

        def tourne(vx, vy):          # rotation anti-horaire à l'écran (Y vers le bas)
            return vx * ct + vy * st, -vx * st + vy * ct
        for p in lp:
            net = nets.get(p["num"], nets.get(p["name"]))
            dx, dy = tourne(p["x"], -p["y"])
            ex, ey = x + dx, y + dy
            self.refs_nets.setdefault(ref, {})[p["num"]] = net
            if p["hide"]:
                continue
            if (round(ex, 3), round(ey, 3)) in self.occ:
                continue
            self.occ.add((round(ex, 3), round(ey, 3)))
            a_ = p["ang"]
            ox, oy = tourne(-round(math.cos(math.radians(a_))), round(math.sin(math.radians(a_))))
            ox, oy = round(ox), round(oy)
            if net is None:
                if nc:
                    self.nc.append(f'(no_connect (at {f(ex)} {f(ey)}) (uuid "{u()}"))')
                continue
            sx, sy = ex + STUB * ox, ey + STUB * oy
            self.fils.append(f'(wire (pts (xy {f(ex)} {f(ey)}) (xy {f(sx)} {f(sy)})) (stroke (width 0) (type default)) (uuid "{u()}"))')
            lrot = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(ox, oy)]
            self.etiquette(net, sx, sy, lrot)

        def prop(nom_p, val, hide=False, pos=None):
            if pos is None:
                px, py, pr, pj, ph = prop_pos(lib, nom, nom_p) if nom_p in ("Reference", "Value") else (0, 0, 0, None, True)
                pos = (x + px, y - py, pr, pj)
                hide = hide or (ph and nom_p in ("Reference", "Value") and False)
            j = f" (justify {pos[3]})" if pos[3] else ""
            h = " (hide yes)" if hide else ""
            return (f'(property "{nom_p}" "{esc(val)}" (at {f(pos[0])} {f(pos[1])} {pos[2]}) (show_name no) (do_not_autoplace no) '
                    f'(effects (font (size 1.27 1.27)){j}{h}))')
        ang_t = 0 if rot in (0, 180) else (360 - rot) % 360     # angle du texte d'une propriété : s'ajoute à la rotation du symbole (quart de tour)
        if pos_prop == "v2":
            pr, pv = (x + 2.0, y - 1.3, ang_t, "left"), (x + 2.0, y + 1.3, ang_t, "left")
        elif pos_prop == "h2":
            pr, pv = (x, y - 3.2, ang_t, None), (x, y + 3.2, ang_t, None)
        elif pos_prop == "cache":
            pr, pv = (x, y, 0, None), (x, y, 0, None)
        else:
            pr = pv = None
        self.symboles.append(
            f'(symbol (lib_id "{lid}") (at {f(x)} {f(y)} {rot}) (unit 1) (body_style 1) (exclude_from_sim no) (in_bom yes) '
            f'(on_board yes) (in_pos_files yes) (dnp no) (uuid "{sid}") '
            f'{prop("Reference", ref, pos=pr, hide=(pos_prop == "cache"))} {prop("Value", valeur, pos=pv, hide=(pos_prop == "cache"))} {prop("Footprint", fp, True, (x, y, 0, None))} '
            f'{prop("Datasheet", "", True, (x, y, 0, None))} {prop("Description", descr, True, (x, y, 0, None))} '
            + " ".join(f'(pin "{esc(p["num"])}" (uuid "{u()}"))' for p in lp)
            + f' (instances (project "{NOM}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
        self.bom.append((ref, valeur, fp, descr))


S = Feuille()

# ------------------------------------------------------------------ helpers composants
C_FP = {"0603": "Capacitor_SMD:C_0603_1608Metric", "0805": "Capacitor_SMD:C_0805_2012Metric"}
R_FP = {"0603": "Resistor_SMD:R_0603_1608Metric", "0805": "Resistor_SMD:R_0805_2012Metric"}


def R(x, y, val, a, b, taille="0603", d=""):
    """Résistance horizontale : broche 1 à gauche (net a), broche 2 à droite (net b)."""
    S.placer("Device", "R", S.ref("R"), f"{taille} {val}", R_FP[taille], x, y, {"1": a, "2": b}, d, "h2", rot=90)


def C(x, y, val, a, b, taille="0603", d=""):
    S.placer("Device", "C", S.ref("C"), f"{taille} {val}", C_FP[taille], x, y, {"1": a, "2": b}, d, "h2", rot=90)


def TP(x, y, net, nom=None):
    S.placer("Connector", "TestPoint", S.ref("TP"), nom or net, "TestPoint:TestPoint_Pad_D1.5mm", x, y, {"1": net}, "Pastille de test")


def GH(x, y, n, nets, nom, d):
    S.placer("Connector_Generic", f"Conn_01x{n:02d}", S.ref("J"), nom,
             f"Connector_JST:JST_GH_BM{n:02d}B-GHS-TBT_1x{n:02d}-1MP_P1.25mm_Vertical", x, y, {str(i + 1): nets[i] for i in range(n)}, d)


# ================================================================== ZONES
S.zone(10, 10, 262, 112, "ALIMENTATION")
S.zone(262, 10, 330, 112, "USB-C")
S.zone(330, 10, 410, 75, "MEMOIRE")
S.zone(330, 75, 410, 112, "STATUS LED", taille=4)
S.zone(10, 112, 200, 252, "PUCE  STM32F405")
S.zone(200, 112, 322, 252, "CONNECTEURS")
S.zone(322, 112, 410, 190, "EJECTION")
S.zone(322, 190, 410, 252, "PROGRAMMATION")

# ================================================================== ALIMENTATION
# -- entrée : batterie, PTC, TVS, MOSFET d'inversion de polarité
S.placer("Connector_Generic", "Conn_01x01", "J1", "BAT+", "Connector_Wire:SolderWirePad_1x01_SMD_2x4mm", 32, 36, {"1": "BAT_IN"}, "Pastille fil batterie 2S, +")
S.placer("Connector_Generic", "Conn_01x01", "J2", "BAT-", "Connector_Wire:SolderWirePad_1x01_SMD_2x4mm", 32, 47, {"1": "GND"}, "Pastille fil batterie 2S, -")
S.cpt["J"] = 2
S.placer("Device", "Polyfuse", S.ref("F"), "1206 PTC 1A", "Fuse:Fuse_1206_3216Metric", 68, 36, {"1": "BAT_IN", "2": "BAT_F"}, "Fusible réarmable ~1 A", "h2", rot=90)
S.placer("Device", "D_Zener", S.ref("D"), "SMAJ9.0A", "Diode_SMD:D_SMA", 68, 47, {"K": "BAT_F", "A": "GND"}, "TVS unidirectionnelle 9 V (SMAJ9.0A)", "h2")
R(68, 58, "100k", "Q1_GATE", "GND")
S.placer("Transistor_FET", "AO3401A", S.ref("Q"), "AO3401A", "Package_TO_SOT_SMD:SOT-23", 112, 50,
         {"D": "BAT_F", "S": "VBAT", "G": "Q1_GATE"}, "MOSFET P : protection inversion de polarité")
# -- condensateurs d'entrée + mesure batterie
C(150, 36, "22uF 16V", "VBAT", "GND", "0805")
C(150, 47, "100nF", "VBAT", "GND")
R(150, 58, "100k", "VBAT", "VBAT_SENSE", d="Pont de mesure batterie (8,4 V -> 2,7 V)")
R(150, 69, "47k", "VBAT_SENSE", "GND")
C(150, 80, "100nF", "VBAT_SENSE", "GND")
# -- buck 5 V
S.placer("Regulator_Switching", "TPS54202DDC", S.ref("U"), "TPS54202", "Package_TO_SOT_SMD:SOT-23-6", 196, 52,
         {"VIN": "VBAT", "EN": None, "GND": "GND", "SW": "BUCK_SW", "FB": "BUCK_FB", "BOOT": "BUCK_BOOT"}, "Buck 5 V 2 A (EN flottant = activé)")
C(196, 76, "100nF", "BUCK_BOOT", "BUCK_SW")
S.placer("Device", "L", S.ref("L"), "10uH NR4018", "Inductor_SMD:L_Taiyo-Yuden_NR-40xx", 196, 87, {"1": "BUCK_SW", "2": "V_BUCK"}, "Inductance du buck (NR4018T100M ou équ. 4×4 mm, Isat ≥ 1,5 A ; crête calculée ≈ 0,7 A)", "h2", rot=90)
C(196, 98, "22uF 10V", "V_BUCK", "GND", "0805")
R(244, 36, "49.9", "V_BUCK", "FB_TOP", d="Résistance de test de boucle (TI fig. 7-1)")
R(244, 47, "100k", "FB_TOP", "BUCK_FB")
C(244, 58, "75pF", "FB_TOP", "BUCK_FB", d="Condensateur d'avance de phase (TI fig. 7-1)")
R(244, 69, "13k", "BUCK_FB", "GND", d="100k + 13k : Vout = 0,596 x (1 + 100/13) = 5,18 V")
C(244, 80, "22uF 10V", "V_BUCK", "GND", "0805")
# -- OU USB/buck, LDO 3,3 V
S.placer("Device", "D_Schottky", S.ref("D"), "SS14", "Diode_SMD:D_SMA", 40, 76, {"A": "VBUS", "K": "+5V"}, "OU : USB vers 5V", "h2", rot=180)
S.placer("Device", "D_Schottky", S.ref("D"), "SS14", "Diode_SMD:D_SMA", 40, 87, {"A": "V_BUCK", "K": "+5V"}, "OU : buck vers 5V", "h2", rot=180)
C(84, 76, "10uF 10V", "+5V", "GND", "0805")
C(84, 87, "1uF", "+5V", "GND")
S.placer("Regulator_Linear", "TLV75533PDBV", S.ref("U"), "TLV75533", "Package_TO_SOT_SMD:SOT-23-5", 118, 90,
         {"IN": "+5V", "EN": "+5V", "OUT": "+3V3", "GND": "GND"}, "LDO 3,3 V 500 mA")
C(84, 98, "1uF", "+3V3", "GND")
for i, n in enumerate(["VBAT", "+5V", "GND"]):
    S.placer("power", "PWR_FLAG", S.ref("FLG"), "PWR_FLAG", "", 16 + i * 11, 96, {"1": n}, "Drapeau d'alimentation (ERC)", "cache")

# ================================================================== USB-C
S.placer("Connector", "USB_C_Receptacle_USB2.0_16P", S.ref("J"), "USB-C 16P", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
         281, 48, {"VBUS": "VBUS", "GND": "GND", "SHIELD": "GND", "CC1": "USB_CC1", "CC2": "USB_CC2", "D+": "USB_DP", "D-": "USB_DM"},
         "Prise USB-C (candidat à vérifier au stock)")
R(282, 90, "5.1k", "USB_CC1", "GND")
R(282, 101, "5.1k", "USB_CC2", "GND")
S.placer("Power_Protection", "USBLC6-2SC6", S.ref("U"), "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", 312, 80,
         {"1": "USB_DP", "6": "USB_DP", "3": "USB_DM", "4": "USB_DM", "2": "GND", "5": "VBUS"}, "ESD USB")
C(312, 104, "10uF 10V", "VBUS", "GND", "0805")
S.placer("power", "PWR_FLAG", S.ref("FLG"), "PWR_FLAG", "", 322, 56, {"1": "VBUS"}, "Drapeau d'alimentation (ERC)", "cache")

# ================================================================== MEMOIRE
S.placer("Memory_Flash", "W25Q128JVS", S.ref("U"), "W25Q128JVS", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", 366, 46,
         {"1": "FLASH_CS", "2": "SPI2_MISO", "3": "WP_HOLD", "4": "GND", "5": "SPI2_MOSI", "6": "SPI2_SCK", "7": "WP_HOLD", "8": "+3V3"},
         "Flash SPI 128 Mbit")
C(394, 36, "100nF", "+3V3", "GND")
R(394, 58, "10k", "+3V3", "WP_HOLD", d="Tire /WP et /HOLD à 3,3 V")

# ================================================================== STATUS LED
S.placer("Device", "LED", S.ref("LED"), "0805 verte", "LED_SMD:LED_0805_2012Metric", 352, 88, {"A": "+3V3", "K": "LED_PWR_K"}, "LED alimentation 3,3 V", "h2", rot=180)
R(393, 88, "680", "LED_PWR_K", "GND")
S.placer("Device", "LED", S.ref("LED"), "0805 bleue", "LED_SMD:LED_0805_2012Metric", 352, 101, {"A": "LED_USER", "K": "LED_USER_K"}, "LED programmable (PA8)", "h2", rot=180)
R(393, 101, "680", "LED_USER_K", "GND")

# ================================================================== PUCE
nets_mcu = {
    "VDD": "+3V3", "VDDA": "+3V3", "VBAT": "+3V3", "VSS": "GND", "VSSA": "GND", "VCAP_1": "VCAP1", "VCAP_2": "VCAP2",
    "PH0": "OSC_IN", "PH1": "OSC_OUT", "NRST": "NRST", "BOOT0": "BOOT0", "PB2": "BOOT1",
    "PA11": "USB_DM", "PA12": "USB_DP", "PA13": "SWDIO", "PA14": "SWCLK",
    "PA2": "UART1_TX", "PA3": "UART1_RX", "PB10": "UART2_TX", "PB11": "UART2_RX",
    "PC6": "UART3_TX", "PC7": "UART3_RX", "PC10": "UART4_TX", "PC11": "UART4_RX",
    "PB13": "SPI2_SCK", "PB14": "SPI2_MISO", "PB15": "SPI2_MOSI", "PB12": "FLASH_CS",
    "PB6": "I2C1_SCL", "PB7": "I2C1_SDA", "PA5": "SPI1_SCK", "PA6": "SPI1_MISO", "PA7": "SPI1_MOSI",
    "PA4": "SENS_CS1", "PC4": "SENS_CS2", "PC12": "SENS_INT",
    "PA0": "IO1", "PA1": "IO2", "PB0": "IO3", "PB1": "IO4", "PC1": "IO5",
    "PC0": "VBAT_SENSE", "PA8": "LED_USER",
    "PC8": "FIRE_MCU", "PC9": "ARM_MCU", "PC3": "CONT_MCU", "PC2": "RES_MCU",
}
S.placer("MCU_ST_STM32F4", "STM32F405RGTx", S.ref("U"), "STM32F405RGT6", "Package_QFP:LQFP-64_10x10mm_P0.5mm", 100, 184, nets_mcu, "Microcontrôleur")
# découplage : une colonne à droite du MCU
for i, (v, n1, tl) in enumerate([("100nF", "+3V3", "0603")] * 6 + [("10uF 10V", "+3V3", "0805"), ("1uF", "+3V3", "0603"),
                                                                    ("2.2uF", "VCAP1", "0603"), ("2.2uF", "VCAP2", "0603")]):
    C(172, 134 + i * 11, v, n1, "GND", tl, d="Découplage selon ST AN4488")
# reset / boot / quartz : colonne à gauche
C(36, 140, "100nF", "NRST", "GND")
R(36, 151, "10k", "BOOT0", "GND")
R(36, 162, "10k", "BOOT1", "GND", d="PB2 = BOOT1 doit rester à 0 pour le DFU USB")
C(36, 180, "16pF", "OSC_IN", "GND", d="Charge quartz : CL 12 pF − parasité ~4 pF → 2×(12−4) = 16 pF")
C(36, 191, "16pF", "OSC_OUT", "GND", d="Charge quartz : CL 12 pF − parasité ~4 pF → 2×(12−4) = 16 pF")
S.placer("Device", "Crystal_GND24", S.ref("Y"), "8MHz CL=12pF", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", 36, 215, {"1": "OSC_IN", "3": "OSC_OUT", "2": "GND", "4": "GND"}, "Quartz 8 MHz ±20 ppm, 3225, 4 pastilles (2/4 = boîtier masse) ; si CL ≠ 12 pF : C = 2×(CL−4) pF", "h2")

# ================================================================== CONNECTEURS
GH(236, 134, 4, ["+5V", "GND", "UART1_TX", "UART1_RX"], "RP1 (UART1)", "Câble croisé : TX MCU vers RX du RP1")
GH(236, 160, 4, ["+5V", "GND", "UART2_TX", "UART2_RX"], "GPS (UART2)", "Câble croisé : TX MCU vers RX du GPS")
GH(290, 136, 12, ["+5V", "+3V3", "GND", "GND", "I2C1_SCL", "I2C1_SDA", "SPI1_SCK", "SPI1_MISO", "SPI1_MOSI", "SENS_CS1", "SENS_CS2", "SENS_INT"],
   "CAPTEURS", "Liaison vers la carte capteurs")
R(290, 178, "4.7k", "+3V3", "I2C1_SCL")
R(290, 189, "4.7k", "+3V3", "I2C1_SDA")
liste_tp = ["UART3_TX", "UART3_RX", "UART4_TX", "UART4_RX", "IO1", "IO2", "IO3", "IO4", "IO5", "+5V", "VBAT", "VBAT_SENSE", "EJEC_CONT", "GND"]
for i, n in enumerate(liste_tp):
    TP(212 + (i % 7) * 15, 204 + (i // 7) * 28, n, n)

# ================================================================== EJECTION
GH(346, 132, 5, ["GND", "EJEC_FIRE", "EJEC_ARM", "EJEC_CONT", "EJEC_RES"], "EJECTION", "Signaux vers la carte d'éjection : GND, FIRE, ARM, CONT, réserve")
R(384, 130, "330", "FIRE_MCU", "EJEC_FIRE")
R(384, 141, "10k", "EJEC_FIRE", "GND", d="Maintient FIRE à 0 si le MCU redémarre ou si le connecteur est débranché")
R(384, 152, "10k", "EJEC_ARM", "GND")
R(384, 163, "1k", "EJEC_ARM", "ARM_MCU")
R(384, 174, "1k", "EJEC_CONT", "CONT_MCU")
R(384, 185 - 0.0, "1k", "EJEC_RES", "RES_MCU")

# ================================================================== PROGRAMMATION
S.placer("Switch", "SW_Push", S.ref("SW"), "BOOT", "Button_Switch_SMD:SW_SPST_PTS810", 352, 208, {"1": "BOOT0", "2": "+3V3"}, "Bouton BOOT (maintenir au reset pour le DFU)", "h2")
S.placer("Switch", "SW_Push", S.ref("SW"), "RESET", "Button_Switch_SMD:SW_SPST_PTS810", 352, 222, {"1": "NRST", "2": "GND"}, "Bouton RESET", "h2")
for i, n in enumerate(["+3V3", "SWDIO", "SWCLK", "NRST", "GND"]):
    TP(338 + i * 14, 236, n, n)

# ------------------------------------------------------------------ textes de marquage
S.note(12, 255, "KESTREL-FC V0.1  -  contrôleur de vol  -  carte 33 x 33 mm  -  2S LiPo  -  USB-C / DFU", 1.8)
S.note(12, 260, "Polarité batterie : BAT+ = fil rouge, BAT- = fil noir (inscrit sur la sérigraphie à côté des pastilles)", 1.5)

# ------------------------------------------------------------------ sortie
doc = (f'(kicad_sch (version 20260101) (generator "eeschema") (generator_version "10.0") (uuid "{ROOT}") (paper "A3") '
       f'(title_block (title "KESTREL-FC V0.1") (date "2026-12-12") (rev "0.1") (company "Desmond") '
       f'(comment 1 "Carte cerveau STM32F405 - une feuille, zones fonctionnelles") '
       f'(comment 2 "Connexions par étiquettes de net")) '
       f'(lib_symbols {" ".join(S.libs.values())}) '
       f'{" ".join(S.rects)} {" ".join(S.textes)} {" ".join(S.fils)} {" ".join(S.etiq)} {" ".join(S.nc)} {" ".join(S.symboles)} '
       f'(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
open(f"{ICI}/{NOM}.kicad_sch", "w", encoding="utf-8").write(doc)
pro = {"meta": {"filename": f"{NOM}.kicad_pro", "version": 3},
       "board": {"design_settings": {"rules": {"min_clearance": 0.127, "min_track_width": 0.127, "min_through_hole_diameter": 0.2,
                 "min_hole_clearance": 0.19, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3,
                 "min_via_diameter": 0.45, "min_text_height": 0.8, "min_text_thickness": 0.12}}},
       "net_settings": {"classes": [
           {"name": "Default", "clearance": 0.127, "track_width": 0.15, "via_diameter": 0.45, "via_drill": 0.2, "microvia_diameter": 0.3,
            "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "pcb_color": "rgba(0, 0, 0, 0.000)",
            "schematic_color": "rgba(0, 0, 0, 0.000)", "tuning_profile": "", "priority": 2147483647, "wire_width": 6, "bus_width": 12, "line_style": 0},
           {"name": "Puissance", "clearance": 0.127, "track_width": 0.25, "via_diameter": 0.45, "via_drill": 0.2, "microvia_diameter": 0.3,
            "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "pcb_color": "rgba(0, 0, 0, 0.000)",
            "schematic_color": "rgba(0, 0, 0, 0.000)", "tuning_profile": "", "priority": 0, "wire_width": 6, "bus_width": 12, "line_style": 0}],
           "meta": {"version": 4}, "net_colors": None, "netclass_assignments": None,
           "netclass_patterns": [{"netclass": "Puissance", "pattern": p} for p in ("VBAT", "BAT_IN", "BAT_F", "V_BUCK", "BUCK_SW", "+5V", "+3V3", "VBUS")]},
       "schematic": {"drawing": {"default_text_size": 1.27}}, "sheets": [[ROOT, "Root"]], "text_variables": {}}
json.dump(pro, open(f"{ICI}/{NOM}.kicad_pro", "w"), indent=2)
with open(f"{ICI}/bom.csv", "w", encoding="utf-8") as fh:
    fh.write("ref;valeur;empreinte;description\n")
    for r_ in sorted(S.bom, key=lambda t: (re.match(r"[A-Z]+", t[0]).group(0), int(re.search(r"\d+", t[0]).group(0)))):
        fh.write(";".join(r_) + "\n")
print(f"{len(S.bom)} composants, {len(S.etiq)} étiquettes -> {NOM}.kicad_sch")
