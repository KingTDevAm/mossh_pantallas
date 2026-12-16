"""Private, offline accounts for the MOSSH controller (trusted staff LAN only)."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from http.cookies import SimpleCookie
from collections import deque

ROUNDS = 600_000
SESSION_SECONDS = 12 * 3600
INVITE_SECONDS = 24 * 3600
COOKIE = "mossh_session"
def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ROUNDS).hex()
def username(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", value.strip()):
        raise ValueError("Usuario: 3 a 32 letras, números, puntos, guiones o guion bajo.")
    return value.strip().lower()
def password_ok(value):
    if not isinstance(value, str) or not 12 <= len(value) <= 128:
        raise ValueError("Usa una contraseña de 12 a 128 caracteres.")
    return value

class Accounts:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt TEXT NOT NULL, password TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS invites (token TEXT PRIMARY KEY, expires INTEGER NOT NULL, used INTEGER);
                CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, name TEXT NOT NULL REFERENCES users(name), expires INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, at INTEGER NOT NULL, action TEXT NOT NULL, subject TEXT NOT NULL);
            """)
    @contextmanager
    def db(self):
        db = sqlite3.connect(str(self.path), timeout=8)
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()
    def invite(self):
        raw = secrets.token_urlsafe(32)
        now = int(time.time())
        with self.lock, self.db() as db:
            db.execute("DELETE FROM invites WHERE expires <= ? OR used IS NOT NULL", (now,))
            db.execute("INSERT INTO invites(token,expires) VALUES(?,?)", (digest(raw), now+INVITE_SECONDS))
            db.execute("INSERT INTO audit(at,action,subject) VALUES(?,?,?)",(now,"invite","owner"))
        return raw
    def register(self, invite, name, password):
        name, password = username(name), password_ok(password)
        if not isinstance(invite,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",invite):
            raise ValueError("Invitación inválida o vencida.")
        salt = secrets.token_bytes(16)
        hashed = password_hash(password,salt)
        now = int(time.time())
        with self.lock, self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT expires,used FROM invites WHERE token=?",(digest(invite),)).fetchone()
            if not row or row[0] <= now or row[1] is not None:
                raise ValueError("Invitación inválida o vencida.")
            if db.execute("SELECT 1 FROM users WHERE name=?",(name,)).fetchone():
                raise ValueError("Ese usuario ya existe.")
            db.execute("INSERT INTO users(name,salt,password,created) VALUES(?,?,?,?)",(name,salt.hex(),hashed,now))
            db.execute("UPDATE invites SET used=? WHERE token=?",(now,digest(invite)))
            db.execute("INSERT INTO audit(at,action,subject) VALUES(?,?,?)",(now,"register",name))
        return name
    def login(self,name,password):
        try:
            name,password = username(name),password_ok(password)
        except ValueError:
            raise ValueError("Usuario o contraseña incorrectos.")
        with self.lock, self.db() as db:
            row = db.execute("SELECT salt,password,active FROM users WHERE name=?",(name,)).fetchone()
            actual = password_hash(password,bytes.fromhex(row[0]) if row else bytes(16))
            if not row or not hmac.compare_digest(actual,row[1]) or not row[2]:
                raise ValueError("Usuario o contraseña incorrectos.")
            now = int(time.time())
            raw = secrets.token_urlsafe(32)
            db.execute("DELETE FROM sessions WHERE expires <= ?",(now,))
            db.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(raw),name,now+SESSION_SECONDS))
            db.execute("INSERT INTO audit(at,action,subject) VALUES(?,?,?)",(now,"login",name))
        return raw
    def session(self,raw):
        if not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):
            return None
        with self.lock, self.db() as db:
            row = db.execute("SELECT u.name FROM sessions s JOIN users u ON u.name=s.name WHERE s.token=? AND s.expires>? AND u.active=1",(digest(raw),int(time.time()))).fetchone()
        return row[0] if row else None
    def logout(self,raw):
        if raw:
            with self.lock,self.db() as db:
                db.execute("DELETE FROM sessions WHERE token=?",(digest(raw),))
    def users(self):
        with self.lock,self.db() as db:
            return [{"name":r[0],"active":bool(r[1]),"created":r[2]} for r in db.execute("SELECT name,active,created FROM users ORDER BY name")]
    def set_active(self,name,active):
        name=username(name)
        if type(active) is not bool:
            raise ValueError("Estado inválido.")
        with self.lock,self.db() as db:
            if db.execute("UPDATE users SET active=? WHERE name=?",(int(active),name)).rowcount!=1:
                raise ValueError("Usuario no encontrado.")
            db.execute("DELETE FROM sessions WHERE name=?",(name,))
            db.execute("INSERT INTO audit(at,action,subject) VALUES(?,?,?)",(int(time.time()),"enable" if active else "disable",name))
    def cancel_invites(self):
        with self.lock,self.db() as db:
            db.execute("DELETE FROM invites")
            db.execute("INSERT INTO audit(at,action,subject) VALUES(?,?,?)",(int(time.time()),"cancel_invites","owner"))

_store = None
_store_lock = threading.Lock()
def store():
    global _store
    with _store_lock:
        if _store is None:
            default = Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"KingTdev"/"MOSSH"/"accounts.sqlite3"
            _store = Accounts(os.environ.get("MOSSH_AUTH_DB",str(default)))
        return _store
def cookie_token(headers):
    try:
        c=SimpleCookie(); c.load(headers.get("Cookie",""))
        return c[COOKIE].value if COOKIE in c else ""
    except Exception:
        return ""
def cookie(raw="",seconds=0):
    # HTTP LAN only. Secure requires HTTPS; never forward this port to the Internet.
    return f"{COOKIE}={raw}; Path=/; HttpOnly; SameSite=Strict; Max-Age={seconds}"
_rate_lock=threading.Lock()
_attempts=deque()
def allow_attempt(ip):
    now=time.monotonic()
    with _rate_lock:
        while _attempts and _attempts[0][0]<now-60:
            _attempts.popleft()
        if len(_attempts)>=50 or sum(1 for _,addr in _attempts if addr==ip)>=5:
            return False
        _attempts.append((now,ip))
        return True

STYLE="""<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><title>MOSSH · Acceso privado</title><style>*{box-sizing:border-box}body{background:#111113;color:#f3f0ee;font:16px system-ui,sans-serif;margin:0;min-height:100vh;display:grid;place-items:center;padding:24px}main{width:min(100%,520px);background:#18181b;border:1px solid #38383d;padding:28px;border-radius:18px}h1{font-size:32px;line-height:1;margin:14px 0}small,p{color:#b9b9c0;line-height:1.5}label{display:block;margin:16px 0 6px}input,button{width:100%;padding:13px;border-radius:9px;border:1px solid #48484d;font:inherit}input{background:#101012;color:white}button{background:#e83a2c;color:white;font-weight:700;cursor:pointer;margin-top:12px}button.secondary{background:#29292e}#msg{min-height:24px;color:#ffb4a9}li{margin:12px 0;overflow-wrap:anywhere}footer{margin-top:24px;font-size:12px;color:#aaa}a{color:#fff}</style>"""
LOGIN_HTML = '<!doctype html><html lang="es"><head>'+STYLE+'</head><body><main><small>KINGTDEV / PRIVATE ACCESS</small><h1>MOSSH VISUAL STUDIO</h1><p id="intro">Accede a la consola del DJ.</p><form id="form"><label for="user">Usuario</label><input id="user" required minlength="3" maxlength="32" autocomplete="username" autocapitalize="none"><label for="password">Contraseña</label><input id="password" type="password" required minlength="12" maxlength="128" autocomplete="current-password"><button id="submit">Iniciar sesión</button></form><p id="msg" role="status"></p><footer>Uso exclusivo del equipo autorizado · red privada MOSSH</footer></main><script>'+r"""
const $=id=>document.getElementById(id);
const invite=new URLSearchParams(location.hash.slice(1)).get('invite');
if(invite){$('intro').textContent='Crea tu cuenta con esta invitación de un solo uso.';$('submit').textContent='Crear mi cuenta';$('password').autocomplete='new-password'}
$('form').onsubmit=async e=>{e.preventDefault();$('submit').disabled=true;$('msg').textContent='Validando…';try{
 const payload={name:$('user').value,password:$('password').value};
 if(invite)payload.invite=invite;
 const r=await fetch('/api/accounts/'+(invite?'register':'login'),{method:'POST',headers:{'Content-Type':'application/json','X-Mossh-Request':'1'},body:JSON.stringify(payload),cache:'no-store'});
 const d=await r.json();if(!r.ok)throw Error(d.error||'No se pudo acceder.');
 location.replace('/remote');
 }catch(e){$('msg').textContent=e.message;$('submit').disabled=false}};
"""+'</script></body></html>'
ADMIN_HTML = '<!doctype html><html lang="es"><head>'+STYLE+'</head><body><main><small>KINGTDEV / ADMINISTRACIÓN LOCAL</small><h1>Accesos MOSSH</h1><p>Genera un enlace individual. Comparte solo con el DJ autorizado. La invitación vence en 24 horas y funciona en la red privada.</p><button id="invite">Generar invitación DJ</button><label for="url">Enlace privado</label><input id="url" readonly><button id="copy" class="secondary">Copiar enlace</button><button id="cancel" class="secondary">Cancelar invitaciones pendientes</button><h2>Usuarios</h2><ul id="users"></ul><p id="msg" role="status"></p><footer>Administración desde el computador MOSSH · KingTDev</footer></main><script>'+r"""
const $=id=>document.getElementById(id), key=new URLSearchParams(location.hash.slice(1)).get('key');
async function api(path,data){if(!key)throw Error('Abre Accesos desde el computador MOSSH.');const opt={headers:{'X-Mossh-Key':key,'X-Mossh-Request':'1','Content-Type':'application/json'},cache:'no-store'};if(data!==undefined){opt.method='POST';opt.body=JSON.stringify(data)}const r=await fetch('/api/accounts/'+path,opt);const d=await r.json();if(!r.ok)throw Error(d.error||'Acceso denegado');return d}
function say(t){$('msg').textContent=t}
async function list(){try{const d=await api('users');$('users').replaceChildren();for(const u of d.users){const li=document.createElement('li'),b=document.createElement('button');li.textContent=u.name+' · '+(u.active?'Activo':'Suspendido');b.className='secondary';b.textContent=u.active?'Suspender y cerrar sesiones':'Reactivar';b.onclick=async()=>{try{await api('active',{name:u.name,active:!u.active});await list();say('Estado actualizado.')}catch(e){say(e.message)}};li.append(b);$('users').append(li)}if(!d.users.length)$('users').textContent='Aún no hay usuarios.'}catch(e){say(e.message)}}
$('invite').onclick=async()=>{try{$('url').value=(await api('invite',{})).url;say('Invitación lista para compartir.')}catch(e){say(e.message)}};
$('copy').onclick=async()=>{try{if(!$('url').value)throw Error('Genera primero un enlace.');await navigator.clipboard.writeText($('url').value);say('Enlace copiado.')}catch(e){$('url').select();say('Selecciona y copia el enlace.')}};
$('cancel').onclick=async()=>{try{await api('cancel',{});$('url').value='';say('Invitaciones pendientes canceladas.')}catch(e){say(e.message)}};
list();
"""+'</script></body></html>'
