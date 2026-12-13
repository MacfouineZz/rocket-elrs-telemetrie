"""Lecture des symboles des bibliothèques KiCad système : texte aplati (extends résolu), broches, positions des propriétés."""
import os, re

SYM_DIR = "/usr/share/kicad/symbols"
if not os.path.isdir(SYM_DIR):  # macOS : KiCad de l'app
    SYM_DIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
_cache = {}


def _lib(lib):
    if lib not in _cache:
        _cache[lib] = open(f"{SYM_DIR}/{lib}.kicad_sym", encoding="utf-8").read()
    return _cache[lib]


def _block(t, name):
    i = t.find(f'\n\t(symbol "{name}"')
    if i < 0:
        raise KeyError(name)
    j = t.find('\n\t(symbol "', i + 5)
    return t[i:j if j > 0 else len(t)].rstrip().rstrip(")") + ")" if False else t[i:j if j > 0 else len(t)]


def _props(txt):
    """Propriétés (blocs multi-lignes) d'un symbole : {nom: texte du bloc}."""
    out, cur, nom = {}, None, None
    for ln in txt.split("\n"):
        m = re.match(r'\t\t\(property "([^"]+)"', ln)
        if m and cur is None:
            nom, cur = m.group(1), [ln]
            if ln.rstrip().endswith("))") and ln.count("(") == ln.count(")"):
                out[nom], cur = "\n".join(cur), None
            continue
        if cur is not None:
            cur.append(ln)
            if ln == "\t\t)":
                out[nom], cur = "\n".join(cur), None
    return out


def flat(lib, name):
    """Texte du symbole avec extends résolu (propriétés de l'enfant reprises) et sous-symboles renommés <name>_u_s."""
    b = _block(_lib(lib), name)
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if not m:
        return b
    parent = m.group(1)
    pb = flat(lib, parent)
    pb = pb.replace(f'(symbol "{parent}"', f'(symbol "{name}"', 1).replace(f'(symbol "{parent}_', f'(symbol "{name}_')
    pp, cp = _props(pb), _props(b)
    for k, bloc in cp.items():
        if k in pp:
            pb = pb.replace(pp[k], bloc, 1)
        else:
            i = pb.index("\n\t\t(symbol ") if "\n\t\t(symbol " in pb else len(pb)
            pb = pb[:i] + "\n" + bloc + pb[i:]
    return pb


def pins(lib, name):
    """Liste de dicts {num, name, x, y, ang, hide} (coordonnées bibliothèque, Y vers le haut)."""
    txt = flat(lib, name)
    out = []
    for ch in txt.split("(pin ")[1:]:
        at = re.search(r"\(at ([\-\d.]+) ([\-\d.]+) (\d+)\)", ch)
        nm = re.search(r'\(name "([^"]*)"', ch)
        nu = re.search(r'\(number "([^"]*)"', ch)
        if not (at and nm and nu):
            continue
        head = ch[:ch.index("(name")]
        out.append(dict(num=nu.group(1), name=nm.group(1), x=float(at.group(1)), y=float(at.group(2)),
                        ang=int(at.group(3)), hide=("hide" in head)))
    return out


def prop_pos(lib, name, prop):
    """Position/justification/hide de la propriété dans la bibliothèque : (x, y, rot, justify, hide)."""
    txt = flat(lib, name)
    m = re.search(r'\(property "%s" "[^"]*"\s*\(at ([\-\d.]+) ([\-\d.]+) (\d+)\)(.*?)\n\t\t\)' % prop, txt, re.S)
    if not m:
        return (0, 0, 0, None, True)
    rest = m.group(4)
    j = re.search(r"\(justify ([\w ]+)\)", rest)
    return (float(m.group(1)), float(m.group(2)), int(m.group(3)), j.group(1) if j else None, "hide" in rest)
