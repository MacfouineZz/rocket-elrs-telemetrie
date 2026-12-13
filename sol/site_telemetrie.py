#!/usr/bin/env python3
"""Site web de télémétrie : lit le lien CRSF et sert une page HTML qui se rafraîchit toute seule.
À lancer sur le Pi : python3 site_telemetrie.py (Ctrl-C pour arrêter), puis ouvrir
http://IP_DU_PI:8080 depuis un téléphone ou un PC sur le même réseau."""
import json
import serial
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
# Mot de passe du terminal web : CHANGE-LE si tu veux (reste local à ton WiFi, mais sans
# ce mot de passe n'importe qui sur le réseau pourrait exécuter des commandes sur le Pi).
MDP_TERMINAL = "Xg9Pq-hwhUx5"
etat = {"rssi": None, "lq_montant": None, "snr": None, "lq_descendant": None,
        "distance": None, "derniere_maj": 0}
verrou = threading.Lock()


def crc8(d):
    c = 0
    for b in d:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0xD5) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


def rc_frame(ch):
    bits = sum(v << (11 * i) for i, v in enumerate(ch))
    p = bytes([0x16]) + bits.to_bytes(22, 'little')
    return bytes([0xEE, len(p) + 1]) + p + bytes([crc8(p)])


def s8(b):
    return b - 256 if b > 127 else b


def lecture_crsf():
    """Tourne en tâche de fond : lit le port série, met à jour `etat`."""
    s = serial.Serial('/dev/serial0', 400000, timeout=0)
    buf, nxt = b'', 0
    while True:
        if time.time() >= nxt:
            s.write(rc_frame([992] * 16))
            nxt = time.time() + 0.02
        buf += s.read(256)
        while len(buf) >= 4:
            n = buf[1]
            if buf[0] not in (0xC8, 0xEA, 0xEE) or not 2 <= n <= 62:
                buf = buf[1:]
                continue
            if len(buf) < n + 2:
                break
            f, buf = buf[:n + 2], buf[n + 2:]
            if f[0] != 0xEE and crc8(f[2:-1]) == f[-1] and f[2] == 0x14:
                d = f[3:-1]
                rssi = s8(d[0])
                dist = 10 ** ((20 - rssi - 40.05) / 20)
                with verrou:
                    etat.update(rssi=rssi, lq_montant=d[2], snr=s8(d[3]),
                                lq_descendant=d[8], distance=round(dist, 1),
                                derniere_maj=round(time.time(), 3))
        time.sleep(0.001)


PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Télémétrie ELRS</title>
<style>
body{font-family:-apple-system,sans-serif;background:#111;color:#eee;margin:0;padding:24px;}
h1{font-size:1.3em;color:#7fd}
.carte{background:#1c1c1c;border-radius:12px;padding:20px;margin-bottom:14px;
       display:flex;justify-content:space-between;align-items:center}
.val{font-size:2em;font-weight:bold}
.unite{font-size:0.9em;color:#888;margin-left:6px}
.label{color:#aaa;font-size:0.95em}
#statut{margin-top:10px;font-size:0.9em;color:#888}
.perdu .val{color:#e55}
.bon .val{color:#6e6}
</style></head>
<body>
<h1>📡 Télémétrie ELRS — station sol</h1>
<div class="carte" id="c-rssi"><span class="label">RSSI</span><span><span class="val" id="rssi">--</span><span class="unite">dBm</span></span></div>
<div class="carte" id="c-lqm"><span class="label">LQ montant</span><span><span class="val" id="lqm">--</span><span class="unite">%</span></span></div>
<div class="carte" id="c-snr"><span class="label">SNR</span><span><span class="val" id="snr">--</span><span class="unite">dB</span></span></div>
<div class="carte" id="c-lqd"><span class="label">LQ descendant</span><span><span class="val" id="lqd">--</span><span class="unite">%</span></span></div>
<div class="carte" id="c-dist"><span class="label">Distance estimée</span><span><span class="val" id="dist">--</span><span class="unite">m</span></span></div>
<div id="statut">en attente...</div>

<h1 style="margin-top:36px">💻 Terminal (Pi)</h1>
<div class="carte" style="display:block">
  <input id="mdp" type="password" placeholder="mot de passe du terminal"
         style="width:100%;box-sizing:border-box;padding:8px;margin-bottom:10px;background:#000;color:#6f6;border:1px solid #444;border-radius:6px;font-family:monospace">
  <div style="display:flex;gap:8px">
    <input id="cmd" type="text" placeholder="commande (ex: ls, systemctl status telemetrie)"
           style="flex:1;padding:8px;background:#000;color:#6f6;border:1px solid #444;border-radius:6px;font-family:monospace"
           onkeydown="if(event.key==='Enter')envoyer()">
    <button onclick="envoyer()" style="padding:8px 16px;border-radius:6px;border:none;background:#2a7;color:#000;font-weight:bold">Envoyer</button>
  </div>
  <pre id="sortie" style="background:#000;color:#6f6;padding:12px;border-radius:6px;margin-top:10px;
       max-height:300px;overflow:auto;white-space:pre-wrap;font-size:0.85em"></pre>
</div>
<script>
async function maj(){
  try{
    const r = await fetch('/data'); const d = await r.json();
    const age = Date.now()/1000 - d.derniere_maj;
    const vivant = d.derniere_maj > 0 && age < 3;
    document.getElementById('rssi').textContent = d.rssi ?? '--';
    document.getElementById('lqm').textContent = d.lq_montant ?? '--';
    document.getElementById('snr').textContent = d.snr ?? '--';
    document.getElementById('lqd').textContent = d.lq_descendant ?? '--';
    document.getElementById('dist').textContent = d.distance ?? '--';
    document.querySelectorAll('.carte').forEach(c=>c.classList.toggle('perdu', !vivant));
    document.querySelectorAll('.carte').forEach(c=>c.classList.toggle('bon', vivant));
    document.getElementById('statut').textContent = vivant
      ? 'lien actif (maj il y a ' + age.toFixed(1) + ' s)'
      : (d.derniere_maj > 0 ? '⚠️ lien perdu depuis ' + age.toFixed(0) + ' s' : 'en attente du premier paquet...');
  }catch(e){ document.getElementById('statut').textContent = 'site injoignable'; }
}
setInterval(maj, 500); maj();

document.getElementById('mdp').value = localStorage.getItem('mdp_terminal') || '';
async function envoyer(){
  const mdp = document.getElementById('mdp').value;
  const cmd = document.getElementById('cmd').value;
  if(!cmd) return;
  localStorage.setItem('mdp_terminal', mdp);
  const sortie = document.getElementById('sortie');
  sortie.textContent += '\n$ ' + cmd + '\n';
  document.getElementById('cmd').value = '';
  try{
    const r = await fetch('/shell', {method:'POST', body: JSON.stringify({mdp, cmd})});
    const d = await r.json();
    sortie.textContent += (d.erreur ? '⚠️ ' + d.erreur : d.sortie);
  }catch(e){ sortie.textContent += '⚠️ site injoignable'; }
  sortie.scrollTop = sortie.scrollHeight;
}
</script>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass  # pas de bruit dans la console

    def do_GET(self):
        if self.path == "/data":
            with verrou:
                body = json.dumps(etat).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def do_POST(self):
        if self.path != "/shell":
            self.send_response(404)
            self.end_headers()
            return
        longueur = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(longueur))
        except (ValueError, json.JSONDecodeError):
            data = {}
        if data.get("mdp") != MDP_TERMINAL:
            reponse = {"erreur": "mot de passe incorrect"}
            code = 403
        else:
            cmd = str(data.get("cmd", ""))[:500]
            try:
                r = subprocess.run(cmd, shell=True, timeout=15, capture_output=True,
                                    text=True, cwd="/home/telemtrie")
                reponse = {"sortie": (r.stdout + r.stderr) or "(aucune sortie)"}
            except subprocess.TimeoutExpired:
                reponse = {"sortie": "(commande interrompue après 15 s)"}
            code = 200
        body = json.dumps(reponse).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    threading.Thread(target=lecture_crsf, daemon=True).start()
    print(f"Site de télémétrie sur http://0.0.0.0:{PORT} — Ctrl-C pour arrêter")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
