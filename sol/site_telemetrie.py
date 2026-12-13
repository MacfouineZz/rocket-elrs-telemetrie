#!/usr/bin/env python3
"""Site web de télémétrie + réglages ELRS (protocole CRSF des paramètres, comme le script Lua
d'une radio) + terminal. Un seul thread lit/écrit le port série (sinon conflit) ; les requêtes
web « parlent » à ce thread via une file (file_a_envoyer / reponses).
À lancer sur le Pi : python3 site_telemetrie.py, puis ouvrir http://IP_DU_PI:8080."""
import json
import queue
import serial
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
ADR_RADIO, ADR_TX = 0xEA, 0xEE  # adresses CRSF : nous (radio) / le module TX au sol

etat = {"rssi": None, "lq_montant": None, "snr": None, "lq_descendant": None,
        "distance": None, "derniere_maj": 0}
verrou = threading.Lock()
file_a_envoyer = queue.Queue()      # (id_requete, trame_a_envoyer)
reponses = {}                        # id_requete -> liste de trames 0x2B/0x32 reçues
verrou_reponses = threading.Lock()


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


def etendue(type_, payload=b""):
    """Trame CRSF « étendue » adressée au module TX (dest=ADR_TX, orig=ADR_RADIO)."""
    p = bytes([type_, ADR_TX, ADR_RADIO]) + payload
    return bytes([ADR_TX, len(p) + 1]) + p + bytes([crc8(p)])


def s8(b):
    return b - 256 if b > 127 else b


def lecture_crsf():
    """Seul thread à toucher le port série : télémétrie + protocole de paramètres ELRS."""
    s = serial.Serial('/dev/serial0', 400000, timeout=0)
    buf, nxt = b'', 0
    while True:
        try:
            id_req, trame = file_a_envoyer.get_nowait()
            s.write(trame)
        except queue.Empty:
            pass
        if time.time() >= nxt:
            s.write(rc_frame([992] * 16))
            nxt = time.time() + 0.02
        buf += s.read(256)
        while len(buf) >= 4:
            n = buf[1]
            if buf[0] not in (0x00, 0xC8, 0xEA, 0xEC, 0xEE) or not 2 <= n <= 62:
                buf = buf[1:]
                continue
            if len(buf) < n + 2:
                break
            f, buf = buf[:n + 2], buf[n + 2:]
            if crc8(f[2:-1]) != f[-1]:
                continue
            if f[0] != 0xEE and f[2] == 0x14:  # trame télémétrie habituelle
                d = f[3:-1]
                rssi = s8(d[0])
                dist = 10 ** ((20 - rssi - 40.05) / 20)
                with verrou:
                    etat.update(rssi=rssi, lq_montant=d[2], snr=s8(d[3]),
                                lq_descendant=d[8], distance=round(dist, 1),
                                derniere_maj=round(time.time(), 3))
            elif f[2] in (0x2B, 0x32):  # réponse paramètre / commande
                with verrou_reponses:
                    for lst in reponses.values():
                        lst.append(f)
        time.sleep(0.001)


def _attendre_reponses(id_req, trame, filtre, duree=0.7, tentatives=3):
    """Envoie une trame et récupère les réponses qui passent `filtre(f)`."""
    for _ in range(tentatives):
        with verrou_reponses:
            reponses[id_req] = []
        file_a_envoyer.put((id_req, trame))
        fin = time.time() + duree
        while time.time() < fin:
            with verrou_reponses:
                trouve = [f for f in reponses[id_req] if filtre(f)]
            if trouve:
                with verrou_reponses:
                    del reponses[id_req]
                return trouve
            time.sleep(0.02)
    with verrou_reponses:
        reponses.pop(id_req, None)
    return []


def lire_parametre(num):
    """Lit un paramètre (tous les chunks) et renvoie un dict décodé, ou None."""
    id_req = f"lire{num}-{time.time()}"
    morceaux, chunk, type_champ, nom, parent = [], 0, None, None, None
    while True:
        trame = etendue(0x2C, bytes([num, chunk]))
        r = _attendre_reponses(id_req + str(chunk), trame,
                                lambda f: f[2] == 0x2B and f[5] == num)
        if not r:
            return None
        payload = r[-1][5:-1]
        if chunk == 0:
            parent, type_champ = payload[2], payload[3]
            morceaux.append(payload[4:])
        else:
            morceaux.append(payload[2:])
        chunks_restants = payload[1]
        if chunks_restants == 0:
            break
        chunk += 1
    data = b"".join(morceaux)
    i = data.find(b"\x00")
    nom = data[:i].decode("ascii", "replace")
    reste = data[i + 1:]
    if type_champ in (0x09, 0x89):  # TEXT_SELECTION
        j = reste.find(b"\x00")
        options = reste[:j].decode("ascii", "replace").split(";")
        valeur, mini, maxi, defaut = reste[j + 1], reste[j + 2], reste[j + 3], reste[j + 4]
        return {"num": num, "parent": parent, "type": "choix", "nom": nom,
                "options": options, "valeur": valeur, "min": mini, "max": maxi}
    if type_champ == 0x0D:  # COMMAND (ex : Bind)
        return {"num": num, "parent": parent, "type": "commande", "nom": nom}
    return {"num": num, "parent": parent, "type": "autre", "nom": nom}


def ecrire_parametre(num, valeur):
    id_req = f"ecrire{num}-{time.time()}"
    trame = bytes([0x2D, ADR_TX, ADR_RADIO, num, valeur])
    trame = bytes([ADR_TX, len(trame) + 1]) + trame + bytes([crc8(trame)])
    _attendre_reponses(id_req, trame, lambda f: False, duree=0.3, tentatives=1)
    return True


def declencher_bind():
    """Déclenche le bind : même mécanisme que l'écriture d'un paramètre (0x2D),
    valeur 1 = « Start » pour un paramètre de type COMMAND (num 30 = Bind)."""
    id_req = f"bind-{time.time()}"
    trame = bytes([0x2D, ADR_TX, ADR_RADIO, 30, 1])
    trame = bytes([ADR_TX, len(trame) + 1]) + trame + bytes([crc8(trame)])
    r = _attendre_reponses(id_req, trame, lambda f: f[2] == 0x2B and f[5] == 30, duree=0.7, tentatives=2)
    if r:
        payload = r[-1][5:-1]
        reste = payload[4:]
        i = reste.find(b"\x00")
        statut = reste[i + 1]
        info = reste[i + 3:reste.find(b"\x00", i + 3)].decode("ascii", "replace")
        return {"ok": True, "statut": statut, "info": info}
    return {"ok": True, "statut": None, "info": ""}


PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Télémétrie ELRS</title>
<style>
*{box-sizing:border-box}
body{font-family:-apple-system,sans-serif;background:#111;color:#eee;margin:0;padding:20px;}
h1{font-size:1.2em;color:#7fd;margin:0 0 14px}
h2{font-size:1em;color:#7fd;margin:22px 0 10px}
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

.reglage{background:#1c1c1c;border-radius:12px;padding:16px;margin-bottom:12px}
.reglage .label{display:block;margin-bottom:8px}
.reglage select{width:100%;padding:8px;background:#000;color:#eee;border:1px solid #444;
                border-radius:6px;font-size:1em}
.btn{padding:10px 16px;border-radius:8px;border:none;font-weight:bold;cursor:pointer;width:100%}
.btn-bind{background:#e74;color:#fff;font-size:1em}
.btn-maj{background:#333;color:#ccc;font-size:0.85em;margin-top:6px}
#reglages-statut{font-size:0.85em;color:#888;margin-top:8px}

/* --- fenêtre de terminal --- */
.terminal{background:#0c0c0c;border-radius:10px;overflow:hidden;
          box-shadow:0 8px 24px rgba(0,0,0,.5);display:flex;flex-direction:column;height:400px}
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

/* --- graphique historique --- */
.graphe-carte{background:#1c1c1c;border-radius:12px;padding:16px;margin-top:14px}
.graphe-carte h2{margin:0 0 10px;font-size:1em}
.graphe-carte canvas{width:100%;display:block}
.legende{display:flex;gap:16px;font-size:0.8em;color:#aaa;margin-top:8px}
.legende span{display:flex;align-items:center;gap:5px}
.puce{width:10px;height:10px;border-radius:50%;display:inline-block}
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

    <h2>⚙️ Réglages ELRS</h2>
    <div class="reglage"><span class="label">Packet Rate</span>
      <select id="sel-1" onchange="changerParam(1, this.value)"><option>chargement...</option></select></div>
    <div class="reglage"><span class="label">Telem Ratio</span>
      <select id="sel-2" onchange="changerParam(2, this.value)"><option>chargement...</option></select></div>
    <div class="reglage"><span class="label">Max Power</span>
      <select id="sel-7" onchange="changerParam(7, this.value)"><option>chargement...</option></select></div>
    <button class="btn btn-maj" onclick="chargerReglages()">🔄 Recharger les réglages</button>
    <button class="btn btn-bind" onclick="bind()" style="margin-top:10px">🔗 BIND</button>
    <div id="reglages-statut"></div>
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
    <div class="graphe-carte">
      <h2>📈 Historique du lien (60 s)</h2>
      <canvas id="graphe" height="340"></canvas>
      <div class="legende">
        <span><i class="puce" style="background:#6e6"></i>RSSI (dBm)</span>
        <span><i class="puce" style="background:#5af"></i>LQ montant (%)</span>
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
    if (vivant) historique.push({t: Date.now(), rssi: d.rssi, lqm: d.lq_montant});
    const seuil = Date.now() - 60000;
    while (historique.length && historique[0].t < seuil) historique.shift();
    dessinerGraphe();
  }catch(e){ document.getElementById('statut').textContent = 'site injoignable'; }
}
setInterval(maj, 500); maj();

const historique = [];
function dessinerGraphe(){
  const cv = document.getElementById('graphe');
  const ctx = cv.getContext('2d');
  const w = cv.clientWidth || 300, h = cv.height;
  cv.width = w;
  ctx.clearRect(0, 0, w, h);
  ctx.strokeStyle = '#333'; ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++){
    const y = (h / 4) * i;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }
  if (historique.length < 2) return;
  const maintenant = Date.now();
  const x = t => w - ((maintenant - t) / 60000) * w;
  const tracer = (champ, min, max, couleur) => {
    ctx.strokeStyle = couleur; ctx.lineWidth = 2; ctx.beginPath();
    let premier = true;
    for (const p of historique){
      if (p[champ] == null) continue;
      const y = h - ((p[champ] - min) / (max - min)) * h;
      if (premier){ ctx.moveTo(x(p.t), y); premier = false; } else { ctx.lineTo(x(p.t), y); }
    }
    ctx.stroke();
  };
  tracer('rssi', -130, -20, '#6e6');
  tracer('lqm', 0, 100, '#5af');
}
window.addEventListener('resize', dessinerGraphe);

async function chargerReglages(){
  const st = document.getElementById('reglages-statut');
  st.textContent = 'lecture des paramètres du module...';
  for (const num of [1, 2, 7]){
    try{
      const r = await fetch('/elrs/param?num=' + num);
      const d = await r.json();
      const sel = document.getElementById('sel-' + num);
      if(!d || !d.options){ sel.innerHTML = '<option>indisponible</option>'; continue; }
      sel.innerHTML = d.options.map((o,i) => '<option value="'+i+'"' + (i==d.valeur?' selected':'') + '>' + o + '</option>').join('');
    }catch(e){}
  }
  st.textContent = 'réglages à jour (' + new Date().toLocaleTimeString() + ')';
}
async function changerParam(num, valeur){
  const st = document.getElementById('reglages-statut');
  st.textContent = 'envoi...';
  try{
    await fetch('/elrs/set', {method:'POST', body: JSON.stringify({num: Number(num), valeur: Number(valeur)})});
    st.textContent = '✅ envoyé — si ça ne prend pas effet : re-bind nécessaire (bouton BIND + bouton du RP1)';
  }catch(e){ st.textContent = '⚠️ échec d\\'envoi'; }
}
async function bind(){
  const st = document.getElementById('reglages-statut');
  st.textContent = '🔗 bind en cours...';
  try{
    const r = await fetch('/elrs/bind', {method:'POST'});
    const d = await r.json();
    st.textContent = '🔗 ' + (d.info || 'commande envoyée') + ' — appuie aussi sur le bouton du RP1 maintenant';
  }catch(e){ st.textContent = '⚠️ échec du bind'; }
}
chargerReglages();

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

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/data":
            with verrou:
                self._json(etat)
        elif self.path.startswith("/elrs/param"):
            num = int(self.path.split("num=")[-1])
            self._json(lire_parametre(num) or {})
        else:
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def do_POST(self):
        longueur = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(longueur)) if longueur else {}
        except (ValueError, json.JSONDecodeError):
            data = {}

        if self.path == "/shell":
            cmd = str(data.get("cmd", ""))[:500]
            try:
                r = subprocess.run(cmd, shell=True, timeout=15, capture_output=True,
                                    text=True, cwd="/home/telemtrie")
                self._json({"sortie": (r.stdout + r.stderr) or "(aucune sortie)\n"})
            except subprocess.TimeoutExpired:
                self._json({"sortie": "(commande interrompue après 15 s)\n"})

        elif self.path == "/elrs/set":
            ecrire_parametre(int(data.get("num")), int(data.get("valeur")))
            self._json({"ok": True})

        elif self.path == "/elrs/bind":
            self._json(declencher_bind())

        else:
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    threading.Thread(target=lecture_crsf, daemon=True).start()
    print(f"Site de télémétrie sur http://0.0.0.0:{PORT} — Ctrl-C pour arrêter")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
