"""MOSSH Studio desktop launcher: no console, one local server."""
import ipaddress
import os
import subprocess
import json
import sys
import threading
import urllib.request
import urllib.error
import webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer
import mossh_local as studio

PORT = 8080
VERSION = '3.7.0'
RELEASES = 'https://github.com/KingTDevAm/mossh_pantallas/releases/latest'
def self_test(output):
    server = ThreadingHTTPServer(("127.0.0.1",0),studio.Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    base=f"http://127.0.0.1:{server.server_port}"
    def request(path, data=None, auth=True):
        headers={"X-Mossh-Key":studio.TOKEN} if auth else {}
        if data is not None:
            headers["Content-Type"]="application/json"
            data=json.dumps(data).encode()
        with urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers=headers),timeout=5) as res:
            return res.read()
    try:
        for name in sorted(studio.STATIC | {"remote.html"}):
            assert len(request("/"+name))>0, name
        assert json.loads(request("/api/next"))["command"] is None
        try:
            request("/api/status",auth=False)
        except urllib.error.HTTPError as exc:
            assert exc.code==403
        else:
            raise AssertionError("API accepted anonymous request")
        request("/api/command",{"action":"control","value":{"key":"black","value":True}})
        cmd=json.loads(request("/api/next"))["command"]
        assert cmd["value"]=={"key":"black","value":True}
        request("/api/ack",{"id":cmd["id"],"result":"OK"})
        assert json.loads(request("/api/status"))["pending"]==0
        request("/api/command",{"action":"control","value":{"key":"mapping","value":{"op":"apply","slot":0,"config":{"id":"test","x":25,"y":0,"w":50,"h":50}}}})
        cmd=json.loads(request("/api/next"))["command"]
        assert cmd["value"]["key"]=="mapping"
        request("/api/ack",{"id":cmd["id"],"result":"OK"})
        request("/api/state",{"mapping":{"live":[None,None],"saved":[None,None],"aspect":1.777}})
        assert json.loads(request("/api/status"))["state"]["mapping"]["aspect"]==1.777
        Path(output).write_text("MOSSH SELF TEST OK",encoding="utf-8")
    finally:
        server.shutdown()
        server.server_close()

def main():
    import tkinter as tk
    from tkinter import messagebox
    root=tk.Tk()
    root.title("MOSSH BAR | Visual Studio")
    root.geometry("510x520")
    root.minsize(480,490)
    root.configure(bg="#141416")
    try:
        root.iconbitmap(str(studio.ROOT/"mossh.ico"))
    except tk.TclError:
        pass
    try:
        server=ThreadingHTTPServer(("0.0.0.0",PORT),studio.Handler)
    except OSError:
        messagebox.showerror("MOSSH BAR","El puerto 8080 ya está ocupado. Si MOSSH está abierto, usa esa ventana. Si no, cierra el otro programa que usa el puerto y vuelve a abrir MOSSH.")
        root.destroy()
        return
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    pc=f"http://localhost:{PORT}/#key={studio.TOKEN}"
    def detect():
        try:
            ip=studio.local_ip()
            return str(ipaddress.IPv4Address(ip))
        except (ValueError,OSError):
            return "127.0.0.1"
    ipvar=tk.StringVar(value=detect())
    status=tk.StringVar(value="Servidor activo")
    def refresh():
        try:
            ip=str(ipaddress.IPv4Address(ipvar.get().strip()))
        except ValueError:
            messagebox.showerror("MOSSH","Escribe una dirección IPv4 válida.")
            return
        studio.URL=f"http://{ip}:{PORT}/remote#key={studio.TOKEN}"
        status.set("Servidor activo · red privada" if not ip.startswith("127.") else "Modo local · conecta el PC a la red Wi-Fi")
    refresh()
    preferences=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"KingTdev"/"MOSSH"/"launcher.json"
    def find_browser(kind):
        suffix=Path("Microsoft/Edge/Application/msedge.exe") if kind=="Edge" else Path("Google/Chrome/Application/chrome.exe")
        for key in ("PROGRAMFILES(X86)","PROGRAMFILES","LOCALAPPDATA"):
            folder=os.environ.get(key)
            if folder:
                candidate=Path(folder)/suffix
                if candidate.is_file(): return candidate
        return None
    def preferred_browser():
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice") as reg:
                prog=str(winreg.QueryValueEx(reg,"ProgId")[0]).lower()
                if "chrome" in prog: return "Chrome"
                if "msedge" in prog: return "Edge"
        except OSError:
            pass
        return "Navegador habitual"
    try:
        mode=json.loads(preferences.read_text(encoding="utf-8")).get("browser","Automático")
    except (OSError,ValueError,AttributeError):
        mode="Automático"
    options=["Automático","Edge","Chrome","Navegador habitual"]
    browser=tk.StringVar(value=mode if mode in options else "Automático")
    opened_at=[0.0]
    def open_studio():
        import time
        if time.monotonic()-opened_at[0]<3: return
        if time.monotonic()-studio.LAST_PC<10:
            messagebox.showinfo("MOSSH","El estudio ya está abierto. Usa la ventana existente para evitar dos motores gráficos.")
            return
        refresh()
        kind=browser.get()
        if kind=="Automático": kind=preferred_browser()
        try:
            preferences.parent.mkdir(parents=True,exist_ok=True)
            preferences.write_text(json.dumps({"browser":browser.get()}),encoding="utf-8")
        except OSError:
            pass
        exe=find_browser(kind) if kind in ("Edge","Chrome") else None
        if kind in ("Edge","Chrome") and not exe:
            messagebox.showwarning("MOSSH","No encontré ese navegador. Selecciona Navegador habitual o instala el navegador.")
            return
        opened_at[0]=time.monotonic()
        if exe:
            try:
                subprocess.Popen([str(exe),"--app="+pc],close_fds=True)
            except OSError as exc:
                messagebox.showerror("MOSSH",str(exc))
        else:
            threading.Thread(target=webbrowser.open,args=(pc,),daemon=True).start()
    def copy_link():
        refresh()
        root.clipboard_clear()
        root.clipboard_append(studio.URL)
        status.set("Enlace privado copiado")
    def close():
        if not messagebox.askyesno("Cerrar MOSSH","¿Cerrar el servidor? El celular dejará de controlar las pantallas."):
            return
        server.shutdown()
        server.server_close()
        root.destroy()
    tk.Label(root,text="MOSSH BAR",font=("Segoe UI",27,"bold"),fg="#f34636",bg="#141416").pack(pady=(20,0))
    tk.Label(root,text="VISUAL STUDIO 3.7.0  /  DESARROLLADO POR KingTdev",font=("Segoe UI",10),fg="#b9b9c0",bg="#141416").pack()
    tk.Label(root,textvariable=status,font=("Segoe UI",11),fg="#e6e6e6",bg="#141416").pack(pady=12)
    tk.Label(root,text="Ventana del estudio",bg="#141416",fg="#b9b9c0").pack()
    tk.OptionMenu(root,browser,*options).pack(pady=(2,6))
    tk.Label(root,text="Usa el mismo navegador y perfil para conservar tus archivos.",bg="#141416",fg="#b9b9c0",wraplength=450).pack()
    tk.Button(root,text="ABRIR ESTUDIO",command=open_studio,bg="#d93023",fg="white",activebackground="#a81f16",activeforeground="white",font=("Segoe UI",13,"bold"),relief="flat",padx=24,pady=10).pack(fill="x",padx=35)
    tk.Button(root,text="Copiar enlace para celular",command=copy_link,font=("Segoe UI",10),padx=12,pady=6).pack(pady=8)
    tk.Label(root,text="IP del PC (red privada)",bg="#141416",fg="#b9b9c0").pack()
    row=tk.Frame(root,bg="#141416");row.pack()
    tk.Entry(row,textvariable=ipvar,width=18).pack(side="left",padx=4)
    tk.Button(row,text="Detectar",command=lambda:(ipvar.set(detect()),refresh())).pack(side="left",padx=4)
    tk.Label(root,text="Escanea el QR dentro del estudio. Mantén esta ventana abierta.\nNo publiques el enlace ni uses una red pública.",fg="#b9b9c0",bg="#141416",justify="center",wraplength=430).pack(pady=12)
    def updates():
        status.set("Consultando versión disponible…")
        def check():
            try:
                req=urllib.request.Request("https://api.github.com/repos/KingTDevAm/mossh_pantallas/releases/latest",headers={"User-Agent":"MOSSH-KingTdev"})
                with urllib.request.urlopen(req,timeout=8) as res:
                    data=json.load(res)
                tag=data.get("tag_name","").lstrip("v")
                def parts(value):
                    return tuple(int(x) for x in value.split("."))
                newer=parts(tag)>parts(VERSION)
                msg=("Versión "+tag+" disponible. Cierra el estudio antes de instalarla." if newer else "Ya tienes la versión más reciente.")
            except Exception:
                msg="No se pudo consultar la versión. Puedes abrir las publicaciones manualmente."
                newer=True
            def finish():
                status.set("Servidor activo")
                if newer and messagebox.askyesno("Actualizaciones",msg+"\n¿Abrir descargas?"):
                    webbrowser.open(RELEASES)
                elif not newer:
                    messagebox.showinfo("Actualizaciones",msg)
            root.after(0,finish)
        threading.Thread(target=check,daemon=True).start()
    tk.Button(root,text="Buscar actualizaciones",command=updates,font=("Segoe UI",10),padx=12,pady=6).pack(pady=4)
    root.protocol("WM_DELETE_WINDOW",close)
    root.after(400,open_studio)
    root.mainloop()
if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--self-test":
        self_test(sys.argv[2])
    else:
        main()
