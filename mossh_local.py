"""MOSSH local controller. Python 3.8+, trusted private LAN only."""
import argparse
import mossh_accounts as accounts
import hmac
import json
import mimetypes
import secrets
import socket
import tempfile
import threading
import time
import uuid
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(32)
PAIR_TOKEN = secrets.token_urlsafe(24)
LOCK = threading.RLock()
QUEUE = deque()
FILES = {}
STATE = {"items": [], "active": "", "name": "", "settings": None}
RESULT = "Sin acciones todavía"
ACKS = deque(maxlen=50)
LAST_PC = 0
PREVIEW_UNTIL = 0
PREVIEW = b""
MAX = 150 * 1024 * 1024
ALLOWED = {".jpg":"image/jpeg", ".jpeg":"image/jpeg", ".png":"image/png", ".webp":"image/webp", ".mp4":"video/mp4", ".webm":"video/webm"}
TMP = tempfile.TemporaryDirectory(prefix="mossh-")
URL = ""
STATIC = {"index.html","app.js","media.js","perf.js","shows.js","vendor/qrcode.min.js","vendor/LICENSE-QR.txt","sw.js","manifest.webmanifest","icon.svg","vendor/LICENSES.txt","vendor/butterchurn-2.6.7.min.js","vendor/butterchurnPresets-2.4.7.min.js","vendor/butterchurnPresetsExtra-2.4.7.min.js","vendor/butterchurnPresetsExtra2-2.4.7.min.js","vendor/butterchurnPresetsMD1-2.4.7.min.js"}
def local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 80))
            return s.getsockname()[0]
    except OSError:
        return socket.gethostbyname(socket.gethostname())

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(60)
    def log_message(self, fmt, *args):
        pass
    def reply(self, status, body, mime="application/json", headers=None):
        if isinstance(body, (dict, list)) or body is None:
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        for key,value in (headers or {}).items(): self.send_header(key,value)
        self.end_headers()
        self.wfile.write(body)
    def pc_control(self):
        return self.pc() and hmac.compare_digest(self.headers.get("X-Mossh-Key",""),TOKEN)
    def actor(self):
        return accounts.store().session(accounts.cookie_token(self.headers)) if accounts.cookie_token(self.headers) else None
    def authorized(self):
        return self.pc_control() or bool(self.actor())
    def account_post(self,path):
        if self.headers.get("X-Mossh-Request")!="1":
            return self.reply(403,{"error":"Solicitud no autorizada"})
        if self.headers.get("Origin") and self.headers.get("Origin")!="http://"+self.headers.get("Host",""):
            return self.reply(403,{"error":"Origen no autorizado"})
        action=path.rsplit("/",1)[-1]
        if action in ("invite","active","cancel") and not self.pc_control():
            return self.reply(403,{"error":"Solo administración local"})
        try:
            data=self.read_json()
            if action in ("login","register"):
                if not accounts.allow_attempt(self.client_address[0]):
                    return self.reply(429,{"error":"Demasiados intentos. Espera un minuto."})
                if action=="register":
                    accounts.store().register(data.get("invite"),data.get("name"),data.get("password"))
                raw=accounts.store().login(data.get("name"),data.get("password"))
                return self.reply(200,{"ok":True},headers={"Set-Cookie":accounts.cookie(raw,accounts.SESSION_SECONDS)})
            if action=="logout":
                accounts.store().logout(accounts.cookie_token(self.headers))
                return self.reply(200,{"ok":True},headers={"Set-Cookie":accounts.cookie()})
            if action=="invite":
                if not URL: raise ValueError("Abre el estudio antes de crear invitaciones.")
                raw=accounts.store().invite()
                return self.reply(200,{"url":URL.split("/remote",1)[0]+"/remote#invite="+raw})
            if action=="active":
                with LOCK:
                    accounts.store().set_active(data.get("name"),data.get("active"))
                    if data.get("active") is False:
                        name=accounts.username(data.get("name"))
                        for cmd in list(QUEUE):
                            if cmd.get("actor")==name:
                                QUEUE.remove(cmd)
                                entry=FILES.pop(cmd["id"],None)
                                if entry: entry[0].unlink(missing_ok=True)
                return self.reply(200,{"ok":True})
            if action=="cancel":
                accounts.store().cancel_invites()
                return self.reply(200,{"ok":True})
            return self.reply(404,{})
        except (ValueError,TypeError,AttributeError) as exc:
            return self.reply(400,{"error":str(exc)[:180]})
        except (OSError,accounts.sqlite3.Error):
            return self.reply(503,{"error":"No se pudo abrir el registro local."})
    def pc(self):
        return self.client_address[0] in ("127.0.0.1", "::1")
    def read_json(self):
        n = int(self.headers.get("Content-Length", "0"))
        if not 0 < n <= 128000:
            raise ValueError("JSON inválido")
        data = json.loads(self.rfile.read(n))
        if not isinstance(data, dict):
            raise ValueError("JSON inválido")
        return data
    def do_GET(self):
        path = urlsplit(self.path).path
        if path=="/accounts":
            return self.reply(200,accounts.ADMIN_HTML,"text/html; charset=utf-8") if self.pc() else self.reply(403,{"error":"Solo administración local"})
        if path=="/api/accounts/users":
            return self.reply(200,{"users":accounts.store().users()}) if self.pc_control() else self.reply(403,{"error":"Solo administración local"})
        if path.startswith("/api/"):
            if not self.authorized():
                return self.reply(403, {"error":"Clave incorrecta"})
            with LOCK:
                if path == "/api/info" and self.pc_control():
                    return self.reply(200, {"url":URL})
                if path == "/api/preview":
                    return self.reply(200, PREVIEW, "image/jpeg") if PREVIEW and time.monotonic()<PREVIEW_UNTIL else self.reply(404,{})
                if path == "/api/status":
                    return self.reply(200, {"state":STATE, "result":RESULT, "pending":len(QUEUE), "acks":list(ACKS), "connected":time.monotonic()-LAST_PC<10})
                if path == "/api/next" and self.pc_control():
                    return self.reply(200, {"command":QUEUE[0] if QUEUE else None,"preview":time.monotonic()<PREVIEW_UNTIL})
                data = FILES.get(path.rsplit("/",1)[-1]) if path.startswith("/api/file/") and self.pc_control() else None
            if data is not None:
                file, mime = data
                with file.open("rb") as source:
                    self.send_response(200)
                    self.send_header("Content-Type",mime)
                    self.send_header("Content-Length",str(file.stat().st_size))
                    self.send_header("Cache-Control","no-store")
                    self.end_headers()
                    while True:
                        chunk=source.read(1024*1024)
                        if not chunk: break
                        self.wfile.write(chunk)
                return
            return self.reply(404,{})
        if path in ("/remote", "/remote.html"):
            page=(ROOT/"remote.html").read_bytes() if self.authorized() else accounts.LOGIN_HTML
            return self.reply(200,page,"text/html; charset=utf-8")
        if not self.pc():
            return self.reply(403,"Abre /remote desde el celular.","text/plain; charset=utf-8")
        name = path.lstrip("/") or "index.html"
        if name not in STATIC:
            return self.reply(404,{})
        file=ROOT/name
        if not file.is_file(): return self.reply(404,{})
        mime="application/javascript" if name.endswith(".js") else mimetypes.guess_type(name)[0] or "application/octet-stream"
        return self.reply(200,file.read_bytes(),mime)
    def do_POST(self):
        global RESULT, LAST_PC, PREVIEW_UNTIL, PREVIEW
        path=urlsplit(self.path).path
        if path.startswith("/api/accounts/"): return self.account_post(path)
        actor=self.actor() if not self.pc_control() else "owner"
        if not actor or (not self.pc_control() and self.headers.get("X-Mossh-Request")!="1"):
            return self.reply(403,{"error":"Inicia sesión para controlar MOSSH"})
        if not self.pc_control() and self.headers.get("Origin") and self.headers.get("Origin")!="http://"+self.headers.get("Host",""):
            return self.reply(403,{"error":"Origen no autorizado"})
        try:
            if path=="/api/preview-request":
                with LOCK:
                    if time.monotonic()>=PREVIEW_UNTIL: PREVIEW=b""
                    PREVIEW_UNTIL=time.monotonic()+7
                return self.reply(200,{"ok":True})
            if path=="/api/preview-frame" and self.pc_control():
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=100000: return self.reply(400,{})
                data=self.rfile.read(n)
                if len(data)!=n or not data.startswith(b"\xff\xd8"): return self.reply(400,{})
                with LOCK: PREVIEW=data
                return self.reply(200,{"ok":True})
            if path=="/api/upload":
                name=Path(unquote(self.headers.get("X-File-Name",""))).name[:200]
                mime=ALLOWED.get(Path(name).suffix.lower())
                n=int(self.headers.get("Content-Length","0"))
                if not mime or not 0<n<=MAX: return self.reply(400,{"error":"Formato o tamaño no admitido"})
                with LOCK:
                    if len(FILES)>=4 or len(QUEUE)>=30: return self.reply(429,{"error":"Cola llena. Intenta después."})
                    ident=uuid.uuid4().hex
                    file=Path(TMP.name)/ident
                    FILES[ident]=(file,mime)
                try:
                    with file.open("wb") as out:
                        left=n
                        while left:
                            chunk=self.rfile.read(min(left,1024*1024))
                            if not chunk: raise ValueError("Carga incompleta")
                            out.write(chunk); left-=len(chunk)
                    with LOCK: QUEUE.append({"id":ident,"action":"upload","name":name,"type":mime,"actor":actor})
                except Exception:
                    with LOCK: FILES.pop(ident,None)
                    file.unlink(missing_ok=True)
                    raise
                return self.reply(202,{"message":"Recibido; esperando importación en el PC","id":ident})
            data=self.read_json()
            if path=="/api/command":
                action=data.get("action")
                if action not in ("play","next","milk","text","adjust","control"): raise ValueError("Acción inválida")
                value=data.get("value")
                if action in ("play","text") and not isinstance(value,str): raise ValueError("Texto inválido")
                if action=="control" and (not isinstance(value,dict) or value.get("key") not in ("mode","black","rotation","brightness","perf","mediaSeconds","preset","favOnly","logo","announce","playlistStart","playlistHold","playlistStop","showLoad","test","gain","blend","quality","palette","favorite","brandConfig","brandMessages","playlistEdit","showSave","rotationPaused","audioConnect","audioStop")): raise ValueError("Control inválido")
                if action=="adjust" and (not isinstance(value,dict) or not isinstance(value.get("id"),str) or not isinstance(value.get("settings"),dict)): raise ValueError("Ajuste inválido")
                with LOCK:
                    if len(QUEUE)>=30: return self.reply(429,{"error":"Cola llena"})
                    ident=uuid.uuid4().hex
                    QUEUE.append({"id":ident,"action":action,"value":value,"actor":actor})
                return self.reply(202,{"message":"Enviado al PC","id":ident})
            if path=="/api/state" and self.pc_control():
                with LOCK:
                    STATE.update({k:data[k] for k in ("items","active","name","settings","mode","black","rotation","brightness","perf","mediaSeconds","brandText","brandMode","projection","audio","levels","fps","adaptive","favOnly","presets","favorites","playlistPlaying","playlistHeld","playlistCount","shows","test","quality","gain","blend","palette","brandConfig","playlist","playlistIndex","rotationPaused","audioRunning","audioLabel","audioInputs","audioSelected","audioStatus") if k in data})
                    LAST_PC=time.monotonic()
                return self.reply(200,{"ok":True})
            if path=="/api/ack" and self.pc_control():
                with LOCK:
                    if QUEUE and QUEUE[0]["id"]==data.get("id"):
                        cmd=QUEUE.popleft(); RESULT=str(data.get("result",""))[:500]
                        ACKS.append({"id":cmd["id"],"result":RESULT})
                        entry=FILES.pop(cmd["id"],None)
                        if entry: entry[0].unlink(missing_ok=True)
                return self.reply(200,{"ok":True})
            return self.reply(404,{})
        except (ValueError, OSError, TypeError, AttributeError) as e:
            return self.reply(400,{"error":str(e)[:200]})
def main():
    global URL
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8080)
    parser.add_argument("--ip",default=None,help="Dirección LAN del PC, si la detección no coincide")
    args=parser.parse_args()
    ip=args.ip or local_ip()
    URL=f"http://{ip}:{args.port}/remote#key={PAIR_TOKEN}"
    pc=f"http://localhost:{args.port}/#key={TOKEN}"
    server=ThreadingHTTPServer(("0.0.0.0",args.port),Handler)
    print("MOSSH Visual Studio — red local privada")
    print("PC:",pc)
    print("CELULAR:",URL)
    print("ADMIN:",f"http://localhost:{args.port}/accounts#key={TOKEN}")
    print("No habilites acceso desde internet. Ctrl+C para cerrar.")
    webbrowser.open(pc)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close(); TMP.cleanup()
if __name__=="__main__": main()
