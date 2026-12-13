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
*{box-sizing:border-box}
body{font-family:-apple-system,sans-serif;background:#111;color:#eee;margin:0;padding:20px;}
h1{font-size:1.2em;color:#7fd;margin:0 0 14px}
.page{display:flex;gap:20px;align-items:flex-start;flex-wrap:wrap}
.colonne{flex:1;min-width:320px}
.carte{background:#1c1c1c;border-radius:12px;padding:20px;margin-bottom:14px;
       display:flex;justify-content:space-between;align-items:center}
.val{font-size:2em;font-weight:bold}
.unite{font-size:0.9em;color:#888;margin-left:6px}
.label{color:#aaa;font-size:0.95em}
#statut{margin-top:10px;font-size:0.9em;color:#888}
.perdu .val{color:#e55}
.bon .val{color:#6e6}

/* --- fenêtre de terminal --- */
.terminal{background:#0c0c0c;border-radius:10px;overflow:hidden;
          box-shadow:0 8px 24px rgba(0,0,0,.5);display:flex;flex-direction:column;height:520px}
.barre{background:#2a2a2a;padding:9px 12px;display:flex;align-items:center;gap:8px}
.rond{width:11px;height:11px;border-radius:50%}
.rouge{background:#ff5f56}.jaune{background:#ffbd2e}.vert{background:#27c93f}
.titre-terminal{color:#999;font-size:0.8em;margin-left:8px;font-family:monospace;flex:1}
.btn-effacer{background:#333;color:#ccc;border:none;border-radius:5px;padding:3px 10px;
             font-size:0.75em;cursor:pointer;font-family:inherit}
.btn-effacer:hover{background:#444}
#sortie{flex:1;overflow-y:auto;padding:12px 14px;margin:0;white-space:pre-wrap;
        font-family:"SF Mono",Menlo,Consolas,monospace;font-size:0.85em;color:#4f4;background:#0c0c0c}
.ligne-prompt{display:flex;align-items:center;padding:0 14px 12px;font-family:monospace;font-size:0.85em}
.prompt-signe{color:#6e6;margin-right:6px;white-space:nowrap}
#cmd{flex:1;background:transparent;border:none;outline:none;color:#eee;font-family:inherit;font-size:1em}
</style></head>
<body>
<h1>📡 Télémétrie ELRS — station sol</h1>
<div class="page">
  <div class="colonne">
    <div class="carte" id="c-rssi"><span class="label">RSSI</span><span><span class="val" id="rssi">--</span><span class="unite">dBm</span></span></div>
    <div class="carte" id="c-lqm"><span class="label">LQ montant</span><span><span class="val" id="lqm">--</span><span class="unite">%</span></span></div>
    <div class="carte" id="c-snr"><span class="label">SNR</span><span><span class="val" id="snr">--</span><span class="unite">dB</span></span></div>
    <div class="carte" id="c-lqd"><span class="label">LQ descendant</span><span><span class="val" id="lqd">--</span><span class="unite">%</span></span></div>
    <div class="carte" id="c-dist"><span class="label">Distance estimée</span><span><span class="val" id="dist">--</span><span class="unite">m</span></span></div>
    <div id="statut">en attente...</div>
  </div>
  <div class="colonne">
    <div class="terminal">
      <div class="barre">
        <span class="rond rouge"></span><span class="rond jaune"></span><span class="rond vert"></span>
        <span class="titre-terminal">telemtrie@Telemtrie</span>
        <button class="btn-effacer" onclick="effacer()">Effacer</button>
      </div>
      <pre id="sortie"></pre>
      <div class="ligne-prompt">
        <span class="prompt-signe">telemtrie@Telemtrie:~$</span>
        <input id="cmd" type="text" autocomplete="off" autofocus
               onkeydown="if(event.key==='Enter')envoyer()">
      </div>
    </div>
  </div>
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

async function envoyer(){
  const champ = document.getElementById('cmd');
  const cmd = champ.value;
  if(!cmd) return;
  const sortie = document.getElementById('sortie');
  sortie.textContent += 'telemtrie@Telemtrie:~$ ' + cmd + '\\n';
  champ.value = '';
  try{
    const r = await fetch('/shell', {method:'POST', body: JSON.stringify({cmd})});
    const d = await r.json();
    sortie.textContent += (d.erreur ? '⚠️ ' + d.erreur : d.sortie);
  }catch(e){ sortie.textContent += '⚠️ site injoignable\\n'; }
  sortie.scrollTop = sortie.scrollHeight;
  champ.focus();
}
document.getElementById('cmd').focus();
function effacer(){
  document.getElementById('sortie').textContent = '';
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
        cmd = str(data.get("cmd", ""))[:500]
        try:
            r = subprocess.run(cmd, shell=True, timeout=15, capture_output=True,
                                text=True, cwd="/home/telemtrie")
            reponse = {"sortie": (r.stdout + r.stderr) or "(aucune sortie)\n"}
        except subprocess.TimeoutExpired:
            reponse = {"sortie": "(commande interrompue après 15 s)\n"}
        body = json.dumps(reponse).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    threading.Thread(target=lecture_crsf, daemon=True).start()
    print(f"Site de télémétrie sur http://0.0.0.0:{PORT} — Ctrl-C pour arrêter")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
