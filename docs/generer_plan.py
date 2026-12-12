#!/usr/bin/env python3
"""Génère PLAN-PROJET.pdf (reportlab). Usage : <python-documents> generer_plan.py"""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, KeepTogether, ListFlowable, ListItem, Preformatted)

F = "/usr/share/fonts/truetype/dejavu/"
for n, f in [("D", "DejaVuSans.ttf"), ("D-B", "DejaVuSans-Bold.ttf"), ("D-I", "DejaVuSans-Oblique.ttf"),
             ("M", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(n, F + f))
pdfmetrics.registerFontFamily("D", normal="D", bold="D-B", italic="D-I", boldItalic="D-B")

ACC, DARK, SOFT = colors.HexColor("#c2410c"), colors.HexColor("#1f2937"), colors.HexColor("#f3f4f6")
WARN = colors.HexColor("#fef3c7")
S = dict(
    body=ParagraphStyle("b", fontName="D", fontSize=9.2, leading=13.2, textColor=DARK, spaceAfter=4),
    h1=ParagraphStyle("h1", fontName="D-B", fontSize=16, leading=20, textColor=ACC, spaceBefore=10, spaceAfter=6),
    h2=ParagraphStyle("h2", fontName="D-B", fontSize=11.5, leading=15, textColor=DARK, spaceBefore=8, spaceAfter=3),
    small=ParagraphStyle("s", fontName="D", fontSize=8, leading=11, textColor=colors.HexColor("#4b5563")),
    cell=ParagraphStyle("c", fontName="D", fontSize=8.2, leading=11, textColor=DARK),
    cellb=ParagraphStyle("cb", fontName="D-B", fontSize=8.2, leading=11, textColor=colors.white),
    title=ParagraphStyle("t", fontName="D-B", fontSize=26, leading=31, textColor=ACC),
    sub=ParagraphStyle("st", fontName="D", fontSize=12, leading=17, textColor=DARK),
)
P = lambda t, s="body": Paragraph(t, S[s])
H1, H2 = (lambda t: P(t, "h1")), (lambda t: P(t, "h2"))


def bullets(items, style="body"):
    return ListFlowable([ListItem(P(i, style), leftIndent=12) for i in items], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontName="D", bulletFontSize=9)


def checks(items):
    return ListFlowable([ListItem(P(i), leftIndent=14, bulletText="☐") for i in items], bulletType="bullet",
                        leftIndent=14, bulletFontName="D", bulletFontSize=9)


def table(rows, widths, head=True):
    data = [[P(c, "cellb" if (head and r == 0) else "cell") if isinstance(c, str) else c for c in row]
            for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if head else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if head:
        st += [("BACKGROUND", (0, 0), (-1, 0), ACC)]
    st += [("BACKGROUND", (0, r), (-1, r), SOFT) for r in range(2 if head else 1, len(rows), 2)]
    t.setStyle(TableStyle(st))
    return t


def box(text, color=WARN):
    t = Table([[P(text, "cell")]], colWidths=[178 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("BOX", (0, 0), (-1, -1), 0.6, ACC),
                           ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return t


def code(txt):
    return Preformatted(txt, ParagraphStyle("m", fontName="M", fontSize=7.8, leading=10, backColor=SOFT,
                                            borderPadding=4, leftIndent=4, spaceAfter=6))


def schema():
    d = Drawing(178 * mm, 78 * mm)

    def blk(x, y, w, h, t1, t2, c):
        d.add(Rect(x, y, w, h, rx=4, ry=4, fillColor=c, strokeColor=DARK, strokeWidth=0.8))
        d.add(String(x + w / 2, y + h - 11, t1, fontName="D-B", fontSize=8, textAnchor="middle", fillColor=DARK))
        for i, l in enumerate(t2):
            d.add(String(x + w / 2, y + h - 22 - i * 9, l, fontName="D", fontSize=6.6, textAnchor="middle",
                         fillColor=DARK))

    def arrow(x1, y1, x2, y2, lab=""):
        d.add(Line(x1, y1, x2, y2, strokeColor=ACC, strokeWidth=1.3))
        if lab:
            d.add(String((x1 + x2) / 2, (y1 + y2) / 2 + 3, lab, fontName="D", fontSize=6.3, textAnchor="middle",
                         fillColor=ACC))

    ca, cb, cc = colors.HexColor("#dbeafe"), colors.HexColor("#dcfce7"), colors.HexColor("#fee2e2")
    blk(0, 165, 140, 52, "CARTE CAPTEURS", ["baro + accéléro/IMU", "récepteur ELRS (RP1)"], cb)
    blk(182, 165, 140, 52, "CARTE CERVEAU 30×30", ["MCU + USB-C + alim", "UART + flash SPI"], ca)
    blk(364, 165, 140, 52, "CARTE ÉJECTION", ["MOSFET + charge pyro", "armement + continuité"], cc)
    blk(182, 85, 140, 52, "PC (USB-C)", ["programmation et", "récupération du journal"], SOFT)
    blk(0, 2, 140, 52, "STATION SOL", ["Micro TX BetaFPV (≤ 100 mW)", "+ Raspberry Pi 2"], ca)
    blk(182, 2, 140, 52, "PC (SSH)", ["terminal, graphiques,", "journal CSV"], SOFT)
    arrow(140, 191, 182, 191, "SPI/UART")
    arrow(322, 191, 364, 191, "GPIO")
    arrow(252, 165, 252, 137, "USB")
    arrow(70, 165, 70, 54, "")
    d.add(String(76, 105, "radio 2,4 GHz", fontName="D-B", fontSize=7, fillColor=ACC))
    d.add(String(76, 95, "(ELRS / CRSF)", fontName="D", fontSize=6.5, fillColor=ACC))
    arrow(140, 28, 182, 28, "Wi-Fi")
    return d


def decor(c, doc):
    c.saveState()
    c.setFont("D", 7.5)
    c.setFillColor(colors.HexColor("#6b7280"))
    c.drawString(16 * mm, 9 * mm, "Projet télémétrie ELRS — plan de route")
    c.drawRightString(194 * mm, 9 * mm, f"Page {doc.page}")
    c.restoreState()


out = Path(__file__).resolve().parent.parent / "PLAN-PROJET.pdf"
doc = BaseDocTemplate(str(out), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=15 * mm,
                      bottomMargin=16 * mm, title="Projet télémétrie ELRS — plan de route", author="Hermes pour Desmond")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)],
                                   onPage=decor)])
E = []

# ---------------------------------------------------------------- couverture
E += [Spacer(1, 40 * mm), P("Télémétrie ELRS<br/>et électronique de vol", "title"), Spacer(1, 6),
      P("Plan de route complet — de la liaison radio à la carte d'éjection", "sub"), Spacer(1, 10 * mm),
      table([["Projet", "Nouveau projet, indépendant d'avionique-v2 / v3 (dossier <b>telemetrie-elrs</b>)"],
             ["Étape de départ", "<b>Phase 1 : la télémétrie</b> (Raspberry Pi 2 + Micro TX BetaFPV + RP1 RadioMaster)"],
             ["Ensuite", "Carte cerveau 30×30, carte capteurs, carte d'éjection, le tout en CMS"],
             ["Langage", "C++ côté vol, Python côté sol"],
             ["Date", "11 décembre 2026"]], [38, 140], head=False),
      Spacer(1, 10 * mm),
      box("<b>Comment lire ce document.</b> Les phases sont dans l'ordre à suivre. Chaque phase a un objectif, "
          "des étapes, un critère de réussite (« c'est fini quand… ») et un budget indicatif. Les prix et "
          "les durées sont des <b>ordres de grandeur</b>, à vérifier avant d'acheter. Les points marqués "
          "« à vérifier » sont des choses que je n'ai pas pu confirmer avec certitude."),
      PageBreak()]

# ---------------------------------------------------------------- 1 vision
E += [H1("1. Vision et architecture"),
      P("Tu veux construire ta propre chaîne complète : un système de télémétrie bon marché basé sur ExpressLRS, "
        "puis tes propres cartes électroniques de vol. Le projet compte <b>quatre éléments</b>, et on commence "
        "par la liaison radio parce que c'est la partie qui conditionne le reste."),
      schema(), Spacer(1, 4),
      table([["Élément", "Rôle", "Contenu prévu"],
             ["Station sol", "Reçoit et affiche la télémétrie",
              "Micro TX BetaFPV (ELRS) piloté par un Raspberry Pi 2 ; le PC s'y connecte en SSH"],
             ["Carte cerveau (30×30)", "Calcule, enregistre, transmet",
              "Microcontrôleur, USB-C (alim, programmation, récupération des données), alimentation batterie, "
              "UART, flash SPI"],
             ["Carte capteurs", "Mesure", "Baromètre, accéléromètre (et gyroscope), récepteur ELRS"],
             ["Carte éjection", "Déclenche le parachute", "MOSFET qui commande la charge pyrotechnique, avec armement"]],
            [34, 42, 102]),
      Spacer(1, 4),
      H2("Ce que la télémétrie ELRS peut et ne peut pas faire"),
      bullets(["<b>Sens de la liaison :</b> le récepteur (RP1) est dans la fusée, le module TX est au sol. "
               "C'est le TX qui « pilote » la liaison, et le RP1 renvoie la télémétrie vers lui. "
               "Ton plan (RP1 en l'air, Micro TX + Pi au sol) est donc le bon sens.",
               "<b>Débit descendant faible :</b> de l'ordre de quelques centaines d'octets par seconde (estimation, "
               "à mesurer). Largement suffisant pour altitude, vitesse verticale, attitude, batterie, GPS à 5-10 Hz. "
               "Insuffisant pour un flux brut d'accéléromètre : celui-ci va dans la flash de la carte cerveau.",
               "<b>La flash est la vraie source de vérité.</b> La télémétrie est un bonus (suivi en direct, "
               "localisation) ; le vol ne doit jamais en dépendre."]),
      PageBreak()]

# ---------------------------------------------------------------- 2 points décisifs
E += [H1("2. Trois points à régler avant d'aller plus loin"),
      box("<b>① Une carte 30×30 mm ne rentre pas dans une fusée de 29 mm.</b> Un carré de 30 mm de côté a une "
          "diagonale de 42 mm. Il faut un tube d'au moins 45 mm de diamètre intérieur, ou alors une carte de "
          "forme différente (plus étroite et plus longue, ou ronde). C'est à décider <b>avant</b> de dessiner "
          "le PCB. Ta fusée G 29 mm actuelle demanderait donc une carte de ~22 mm de large au plus."),
      Spacer(1, 6),
      P("<b>② STM32 ou ESP32 ?</b> Oui, on peut coder un STM32 en C++, avec PlatformIO ou STM32CubeIDE, et "
        "tu gardes la même façon de travailler que sur l'ESP32."),
      table([["", "STM32 (ex. G431, F411)", "ESP32-S3"],
             ["Langage / outils", "C++ avec PlatformIO (framework Arduino-STM32 ou STM32Cube). Débogage SWD très bon.",
              "C++ avec PlatformIO, que tu connais déjà."],
             ["USB-C natif", "Oui, avec mode DFU intégré pour programmer sans programmateur externe",
              "Oui (USB natif, bootloader intégré)"],
             ["Radio intégrée", "Non (c'est déjà le rôle du RP1)", "Oui (Wi-Fi/BLE), inutile ici"],
             ["Bruit/consommation", "Plus calme, plus économe", "Plus bruyant et gourmand"],
             ["Soudure à la main", "LQFP48 ou QFN : faisable, quelques précautions", "Module : plus facile à souder"],
             ["Ressources", "Moins de RAM, largement assez pour ce projet", "Beaucoup de RAM/Flash"]],
            [32, 76, 70]),
      P("<b>Mon conseil :</b> développer d'abord le firmware sur une carte de développement bon marché "
        "(Nucleo ou « Black Pill » STM32, ou un ESP32-S3 DevKit), puis choisir le composant final seulement "
        "quand le logiciel marche. Si tu veux apprendre, le STM32 est plus formateur ; si tu veux aller vite, "
        "l'ESP32-S3 module est plus tolérant. Les deux conviennent."),
      Spacer(1, 4),
      P("<b>③ Le récepteur radio sur la carte capteurs.</b> Le RP1 est un module fini, pas un composant CMS. "
        "Deux options : le <b>brancher par 4 fils</b> (5 V, GND, TX, RX), ce qui est simple et sûr, ou "
        "<b>refaire un récepteur ELRS</b> sur ta carte avec la puce radio (SX1280) et un petit microcontrôleur. "
        "La deuxième option est possible car le matériel ELRS est ouvert, mais elle ajoute une grosse difficulté "
        "RF (antenne, adaptation d'impédance). Je recommande : <b>RP1 branché</b> pour la première version, "
        "récepteur intégré en option plus tard."),
      PageBreak()]

# ---------------------------------------------------------------- 3 phase 1
E += [H1("3. Phase 1 — La télémétrie (point de départ)"),
      P("<b>Objectif :</b> voir sur ton PC, via SSH, des données envoyées par un RP1 vers le Micro TX et lues par le "
        "Pi 2. Aucun capteur réel : une carte d'essai simule le vol."),
      P("<b>Matériel :</b> Raspberry Pi 2 (+ clé Wi-Fi USB, ou Ethernet), Micro TX BetaFPV, RP1 RadioMaster, "
        "une alimentation pour le module TX, un ESP32 ou autre carte 3,3 V qui joue le rôle de contrôleur de vol, "
        "fils, une diode 1N4148 ou résistance."),
      H2("Étape 1.1 — Préparer et flasher les deux modules"),
      bullets(["Installer <b>ExpressLRS Configurator</b> sur le PC.",
               "Choisir la <b>même version stable d'ELRS</b> pour le TX et le RX (une version 3.x récente). "
               "Les deux doivent être en <b>2,4 GHz</b>.",
               "Sélectionner la bonne cible pour chaque module (RadioMaster RP1 2.4 GHz ; BetaFPV Micro TX 2.4 GHz) "
               "et la bonne méthode de flash (indiquée sur la fiche constructeur : Wi-Fi, UART ou port USB).",
               "Définir la <b>même phrase d'association (binding phrase)</b> dans les deux firmwares. Elle remplace "
               "la procédure de « bind » avec une radio.",
               "Domaine réglementaire : <b>EU</b>. Puissance limitée à <b>100 mW</b> (limite en UE sur 2,4 GHz, "
               "à vérifier)."]),
      H2("Étape 1.2 — Premier contact radio"),
      bullets(["Alimenter le RP1 en 5 V (vérifier le brochage sur sa fiche) et le Micro TX avec son alimentation "
               "dédiée. <b>Ne jamais alimenter le module TX depuis le Pi</b> : la tension demandée et le courant "
               "à l'émission sont trop élevés (à vérifier sur ton modèle).",
               "Vérifier la LED du RP1 : elle doit passer en « lien établi ». Sans cela, rien ne sert d'aller plus loin.",
               "<b>Toujours une antenne branchée sur le module TX quand il est alimenté</b>, sinon on risque de l'abîmer."]),
      H2("Étape 1.3 — Préparer le Raspberry Pi 2"),
      bullets(["Raspberry Pi OS Lite, SSH activé, Wi-Fi USB ou Ethernet configuré, IP fixe.",
               "Activer l'UART matériel et <b>désactiver la console série</b> (raspi-config). Sur un Pi 2, "
               "l'UART PL011 est sur GPIO14 (TX) et GPIO15 (RX), accessible en /dev/serial0.",
               "Installer Python 3 et <b>pyserial</b>. Sous Linux, pyserial sait en principe régler un débit "
               "non standard comme 400 000 bauds (à vérifier à l'usage)."]),
      H2("Étape 1.4 — Câbler le Pi au module TX"),
      P("Le protocole CRSF circule sur <b>un seul fil en demi-duplex</b> : le Pi et le module partagent la même ligne. "
        "On relie GPIO14 (TX du Pi) à la ligne via une diode ou une résistance, GPIO15 (RX) directement à la ligne, "
        "et on met les masses en commun."),
      code("Pi GPIO14 (TX) ──►|── ┐          ┌── (module TX, broche CRSF/S.Port)\n"
           "                      ├──────────┤\n"
           "Pi GPIO15 (RX) ───────┘          └── masse commune avec le Pi\n"
           "(schéma indicatif : valider avec la fiche du module avant de câbler)"),
      bullets(["Le niveau logique est en <b>3,3 V</b> : compatible avec le Pi, sans adaptateur.",
               "Conséquence du fil unique : le Pi <b>reçoit aussi ses propres trames</b> (écho). Le script doit les ignorer.",
               "Polarité (signal inversé ou non) et débit : consulter la doc du module. C'est la cause numéro un d'échec."]),
      H2("Étape 1.5 — Le script Python du sol, par paliers"),
      table([["Palier", "Objectif", "Critère de réussite"],
             ["a", "Écouter la ligne et afficher les octets bruts", "Des octets arrivent, avec des motifs de trames"],
             ["b", "Envoyer des trames de canaux RC toutes les 20 ms", "Le module TX passe en lien établi avec le RP1"],
             ["c", "Décoder les trames (octet de synchro, longueur, type, charge, CRC8)", "0 erreur de CRC sur 10 min"],
             ["d", "Afficher altitude, vitesse verticale, attitude, batterie, qualité du lien", "Valeurs lisibles en SSH"],
             ["e", "Enregistrer en CSV avec horodatage", "Fichier relisible et graphiquable"],
             ["f", "Lancer au démarrage (service systemd)", "Rien à taper après le branchement"]],
            [14, 100, 64]),
      P("<b>Trames CRSF utiles :</b> canaux RC (type 0x16, à envoyer vers le module), statistiques du lien (0x14), "
        "GPS (0x02), vario (0x07), batterie (0x08), altitude baro (0x09), attitude (0x1E), mode de vol "
        "(0x21). Le CRC est un CRC-8 de polynôme 0xD5. Ces valeurs viennent de ma connaissance du protocole : "
        "<b>à recouper avec la spécification CRSF</b> avant de coder.", "small"),
      PageBreak(),
      H2("Étape 1.6 — Le faux contrôleur de vol"),
      bullets(["Sur un ESP32 (ou autre carte 3,3 V), un petit programme PlatformIO en C++ envoie au RP1, sur son "
               "UART, des trames CRSF de télémétrie à environ 10 Hz.",
               "Il simule un vol : rampe au sol, montée à ~680 m, apogée, descente sous parachute. "
               "Ça te donne des courbes crédibles et un profil connu pour vérifier le sol.",
               "Branchement : TX de l'ESP32 vers RX du RP1, GND commun, alimentation 5 V du RP1 séparée ou commune."]),
      H2("Étape 1.7 — Réglages de la liaison"),
      bullets(["<b>Cadence des paquets :</b> plus lente = plus de portée, plus rapide = moins de latence. "
               "Pour de la télémétrie de fusée, une cadence modérée suffit.",
               "<b>Ratio de télémétrie :</b> plus on laisse de paquets au retour, plus le débit descendant monte. "
               "C'est un réglage important pour toi, puisque l'essentiel du trafic va du RP1 vers le TX.",
               "<b>Attention :</b> ces réglages se font d'habitude avec un script Lua sur une radio EdgeTX. "
               "Sans radio, il faut les fixer à la compilation, ou passer par les paramètres CRSF depuis le Pi. "
               "<b>À vérifier</b> dans la doc de ta version avant d'investir du temps."]),
      H2("Étape 1.8 — Tests de portée"),
      checks(["Banc : liaison stable 30 min sans perte de lien.",
              "Extérieur à 100 m, 500 m puis 1 km en vue directe : noter qualité du lien (LQ) et RSSI dans le CSV.",
              "RP1 placé dans un tube en PETG, puis dans un tube carbone si tu en utilises un (le carbone bloque la radio).",
              "Antenne du RP1 verticale, hors de tout conducteur, loin de la batterie et des fils d'alimentation.",
              "Test avec la source de 5 V réelle de la fusée (le bruit d'alimentation dégrade la réception)."]),
      box("<b>Phase 1 terminée quand :</b> à 500 m en extérieur, tu vois en continu sur ton PC (SSH) l'altitude, "
          "la vitesse verticale et l'attitude simulées, avec un journal CSV exploitable et 0 erreur de CRC. "
          "<b>Budget :</b> RP1 ≈ 15 €, Micro TX ≈ 45-60 €, alim du module ≈ 10-20 €, clé Wi-Fi ≈ 10 €, "
          "fils/diode ≈ 5 € → <b>≈ 85-110 €</b> (le Pi 2 est déjà acquis). <b>Durée :</b> 2 à 4 week-ends."),
      PageBreak()]

# ---------------------------------------------------------------- 4 phase 2
E += [H1("4. Phase 2 — Firmware de vol sur carte de développement"),
      P("<b>Objectif :</b> avoir un vrai logiciel de vol qui marche <b>avant</b> de dessiner la moindre carte. "
        "Un bug logiciel se corrige en une minute, un bug de PCB coûte une semaine et quelques euros."),
      bullets(["<b>Matériel de test :</b> carte de dev (Nucleo/Black Pill ou ESP32-S3), baromètre et IMU sur "
               "cartes d'évaluation (breakout), mémoire flash SPI, le RP1 de la phase 1.",
               "<b>Structure :</b> un module par fonction (baro, IMU, flash, CRSF, machine d'états, éjection), "
               "tests sur PC en g++ pour la logique sans matériel (machine d'états, filtres, encodeur CRSF).",
               "<b>Machine d'états du vol :</b> sol (armé ou non) → poussée → montée libre → apogée → descente → atterri. "
               "Chaque transition a un critère mesurable et un temporisateur de secours.",
               "<b>Attitude et vitesse :</b> un accéléromètre seul ne donne pas l'attitude. Il faut un gyroscope "
               "(IMU) et un filtre (complémentaire ou Madgwick/Mahony). La vitesse verticale se déduit du baromètre filtré "
               "et de l'accélération.",
               "<b>Journalisation :</b> écriture en flash par blocs, à cadence fixe, avec un format simple que tu relis "
               "ensuite par USB. Prévoir un identifiant de vol et une somme de contrôle par bloc.",
               "<b>Télémétrie :</b> tâche d'envoi CRSF séparée de la boucle de vol, jamais bloquante."]),
      box("<b>Phase 2 terminée quand :</b> sur table, en secouant et en inclinant la carte, tu vois attitude, altitude et "
          "vitesse verticale cohérentes dans ton terminal SSH, et le journal se relit en entier après coupure. "
          "<b>Budget :</b> carte de dev ≈ 8-25 €, cartes d'évaluation capteurs ≈ 20-35 €, flash ≈ 3 € → "
          "<b>≈ 30-60 €</b>. <b>Durée :</b> 3 à 6 semaines selon le temps libre."),
      Spacer(1, 6),
      H1("5. Phase 3 — Carte cerveau (30×30, CMS)"),
      P("<b>Objectif :</b> la carte qui porte le microcontrôleur, l'alimentation, l'USB-C et la mémoire. "
        "On la dessine comme tu l'as décrite, avec les outils que tu connais déjà (KiCad piloté par scripts, "
        "Freerouting, fabrication JLCPCB ou équivalent)."),
      table([["Bloc", "Choix à faire / conseils"],
             ["Microcontrôleur", "STM32 ou ESP32 (voir le point ② ci-dessus). Prévoir pastilles SWD, bouton BOOT, LED d'état."],
             ["USB-C", "Résistances CC de 5,1 kΩ, protection ESD, D+/D− en paire courte. Sert à alimenter, programmer et "
              "récupérer le journal."],
             ["Alimentation", "Entrée batterie (LiPo 1S ou 2S : à décider), protection contre l'inversion de polarité, "
              "régulateur 3,3 V (buck pour l'efficacité ou LDO pour le silence), 5 V pour le RP1 si besoin. "
              "Choisir l'ordre de priorité USB / batterie sans retour de courant."],
             ["UART", "Au moins : un vers le RP1 (CRSF), un vers un GPS futur, un de debug. Brochage regroupé sur un connecteur."],
             ["Mémoire", "Flash SPI/QSPI de 128 Mbit (W25Q128), loin des sources de bruit."],
             ["Connecteurs", "Vers la carte capteurs (SPI + I²C + alim) et vers la carte éjection (signal d'armement + tir)."],
             ["Mécanique", "Trous de fixation, dimensions imposées par le diamètre du tube (voir point ①)."]],
            [30, 148]),
      box("<b>Phase 3 terminée quand :</b> la carte s'allume sur USB-C et sur batterie, se programme sans programmateur "
          "externe, relit la flash et parle sur tous les UART. <b>Budget :</b> PCB ≈ 10-30 € (avec port), "
          "composants ≈ 15-30 € → <b>≈ 40-60 € par itération</b> ; prévoir deux itérations. "
          "<b>Durée :</b> 4 à 8 semaines (conception, fabrication, soudure, test)."),
      PageBreak()]

# ---------------------------------------------------------------- 6 phase 4
E += [H1("6. Phase 4 — Carte capteurs"),
      P("<b>Objectif :</b> une carte indépendante qui porte les capteurs et le module radio, reliée à la carte cerveau."),
      table([["Fonction", "Pistes de composants", "Remarque"],
             ["Baromètre", "MS5607, MS5611, BMP388/390", "Un orifice de prise d'air dans le tube est obligatoire. "
              "Éviter la lumière directe et le flux d'air direct sur la puce."],
             ["Accéléromètre fort g", "ADXL375 (±200 g)", "Pour la poussée du moteur. Seul, il sature moins mais ne donne pas l'attitude."],
             ["IMU (gyro + accéléro)", "ICM-42688-P, BMI270, LSM6DSO", "Nécessaire pour l'attitude."],
             ["GPS (option)", "Module u-blox type MAX-M10", "Pour retrouver la fusée ; antenne à part, loin de l'ELRS."],
             ["Radio", "RP1 branché (version 1)", "Antenne dégagée, jamais contre la batterie ni le carbone."]],
            [32, 54, 92]),
      bullets(["Mettre l'<b>IMU près du centre de la carte</b>, loin des gros courants (vibrations et champs magnétiques).",
               "Découplage serré de chaque capteur, plan de masse continu, SPI plutôt qu'I²C pour la vitesse.",
               "Prévoir des <b>pastilles de test</b> sur chaque bus : ça sauve du temps de débogage."]),
      box("<b>Phase 4 terminée quand :</b> les trois capteurs répondent sur la carte et fournissent les mêmes valeurs "
          "que sur les cartes d'évaluation. <b>Budget :</b> capteurs ≈ 25-45 €, PCB ≈ 15-25 € → <b>≈ 45-70 €</b>. "
          "<b>Durée :</b> 3 à 6 semaines."),
      Spacer(1, 6),
      H1("7. Phase 5 — Carte d'éjection (pyro)"),
      box("<b>Sécurité d'abord.</b> Une charge pyrotechnique est dangereuse. Les fusées expérimentales "
          "relèvent de règles précises selon le pays (Argos en Suisse, Planète Sciences en France, clubs agréés) : <b>renseigne-toi auprès d'un club "
          "avant tout essai avec une vraie charge</b>. Sur le banc, utilise une LED ou une résistance de test, "
          "jamais une vraie charge connectée. Je ne remplace pas l'avis d'une personne qualifiée.", WARN),
      Spacer(1, 4),
      bullets(["<b>Un MOSFET N logic-level</b> commande la charge, avec une résistance de pull-down sur la grille pour que "
               "la sortie reste coupée même si le microcontrôleur redémarre ou plante.",
               "<b>Armement matériel séparé</b> (cavalier ou interrupteur à clé retirable), distinct du logiciel : "
               "tant qu'il est ouvert, rien ne peut tirer.",
               "<b>Test de continuité</b> de l'allumeur à très faible courant (sans le déclencher), signalé par LED "
               "ou par la télémétrie avant le vol.",
               "Alimentation capable de fournir le courant de l'allumeur ; vérifier la fiche de l'allumeur utilisé.",
               "États au démarrage : sortie coupée par défaut, deux conditions logicielles indépendantes pour tirer "
               "(par exemple apogée détecté <b>et</b> temporisateur dépassé), plus un temporisateur de secours.",
               "Découpler l'alimentation du tir de celle du microcontrôleur (condensateur, piste large) pour éviter "
               "un reset au moment du tir."]),
      box("<b>Phase 5 terminée quand :</b> le tir se déclenche uniquement dans les bonnes conditions sur banc "
          "(LED/résistance), et ne se déclenche jamais en cas de reset, de bruit ou de coupure. "
          "<b>Budget :</b> ≈ 20-35 €. <b>Durée :</b> 2 à 4 semaines."),
      PageBreak()]

# ---------------------------------------------------------------- 8 intégration
E += [H1("8. Phase 6 — Intégration, mécanique et vol"),
      bullets(["<b>Mécanique :</b> support imprimé en 3D (PETG, OrcaSlicer) pour l'empilement des cartes, la batterie, "
               "l'antenne du RP1 et l'orifice du baromètre. Isolation contre les vibrations (mousse, silent-blocs).",
               "<b>Alimentation :</b> une seule batterie qui alimente la carte cerveau ; l'USB-C ne sert qu'au sol. "
               "Interrupteur d'alimentation accessible depuis l'extérieur.",
               "<b>Tests au sol :</b> vibration (secouer fort), chute légère, test d'éjection <b>sans charge</b> avec "
               "le parachute, test de portée avec la carte dans le tube fermé.",
               "<b>Procédure de rampe :</b> alimentation → attente du lien ELRS → vérification des capteurs sur le PC → "
               "continuité de l'allumeur → armement en dernier.",
               "<b>Premier vol :</b> petit moteur, trajectoire courte, journal et télémétrie comparés au vol réel.",
               "<b>Après le vol :</b> récupération du journal par USB-C, courbes, comparaison avec la télémétrie reçue."]),
      H1("9. Récapitulatif : phases, durées, budget"),
      table([["Phase", "Contenu", "Durée indicative", "Budget indicatif"],
             ["1", "Télémétrie (Pi + Micro TX + RP1)", "2-4 week-ends", "85-110 €"],
             ["2", "Firmware sur carte de dev", "3-6 semaines", "30-60 €"],
             ["3", "Carte cerveau 30×30", "4-8 semaines", "40-60 € ×2 itérations"],
             ["4", "Carte capteurs", "3-6 semaines", "45-70 €"],
             ["5", "Carte d'éjection", "2-4 semaines", "20-35 €"],
             ["6", "Intégration, mécanique, vol", "3-6 semaines", "20-50 €"],
             ["<b>Total</b>", "Première version complète", "<b>≈ 5 à 8 mois à rythme loisir</b>",
              "<b>≈ 300-450 €</b> (hors outillage)"]],
            [14, 70, 50, 44]),
      P("Hors outillage : fer ou station à air chaud, flux, pâte à braser, loupe ou microscope, multimètre, "
        "éventuellement analyseur logique (≈ 10-15 €, très utile pour la phase 1). Estimations indicatives.", "small"),
      H1("10. Outils et logiciels"),
      table([["Usage", "Outil"],
             ["Flash des modules ELRS", "ExpressLRS Configurator"],
             ["Sol", "Python 3 + pyserial sur Raspberry Pi OS Lite"],
             ["Firmware", "PlatformIO (venv ~/Applications/pio-venv), C++, tests PC en g++"],
             ["PCB", "KiCad piloté par scripts Python (comme avionique-v2), Freerouting, Gerbers pour fabrication"],
             ["Mécanique", "Conception 3D au choix, tranchage OrcaSlicer pour l'Ender-3 S1 Pro"],
             ["Mesure", "Multimètre, oscilloscope ou analyseur logique si possible"]],
            [50, 128]),
      H1("11. Risques principaux"),
      table([["Risque", "Probabilité", "Parade"],
             ["Le Pi n'arrive pas à parler CRSF demi-duplex", "Moyenne",
              "Plan B : un ESP32 au sol fait le pilote CRSF et envoie les données en USB au Pi"],
             ["Impossible de régler le ratio de télémétrie sans radio", "Moyenne",
              "Fixer à la compilation, ou emprunter une radio EdgeTX pour la configuration initiale"],
             ["Carte 30×30 trop grande pour le tube", "Certaine si tube de 29 mm", "Décider le gabarit avant le PCB"],
             ["Radio bloquée par carbone ou métal", "Moyenne", "Tube en PETG ou fibre de verre, antenne dégagée"],
             ["Erreur de PCB (alim, USB, brochage)", "Élevée la première fois", "Revue systématique, plan de test, deux itérations budgétées"],
             ["Tir pyro intempestif", "Faible mais grave", "Armement matériel séparé, pull-down, double condition, essais sans charge"],
             ["Perte de lien au décollage", "Moyenne", "La flash garde tout ; le vol ne dépend jamais de la liaison"]],
            [60, 36, 82]),
      Spacer(1, 6),
      H1("12. Décisions à prendre et prochaines actions"),
      checks(["Diamètre de la fusée cible (détermine la forme de la carte).",
              "STM32 ou ESP32 (peut attendre la fin de la phase 2).",
              "Modèle exact du Micro TX BetaFPV (version, bande, tension d'alimentation, brochage).",
              "Alimentation du Micro TX au sol (batterie, boîtier secteur).",
              "Clé Wi-Fi USB pour le Pi 2, ou câble Ethernet.",
              "Contacter un club (Argos en Suisse) avant la phase 5.",
              "Phase 1 : flasher les deux modules avec la même phrase d'association et vérifier la liaison."]),
      Spacer(1, 4),
      box("<b>Prochaine action concrète :</b> étape 1.1 (flasher le RP1 et le Micro TX), puis 1.2 (premier contact radio). "
          "Quand tu as le matériel en main, donne-moi le modèle exact du Micro TX et je prépare le câblage précis "
          "et le premier script Python (palier a).", SOFT)]

doc.build(E)
print(out)
