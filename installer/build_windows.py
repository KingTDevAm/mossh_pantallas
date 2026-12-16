"""Build the Windows onedir bundle, including a local branded icon."""
import struct
import subprocess
import sys
import zlib
from pathlib import Path

root=Path(__file__).resolve().parent.parent
subprocess.run([sys.executable,str(root/"installer"/"brand_art.py")],cwd=root,check=True)
files=["index.html","app.js","media.js","perf.js","shows.js","sw.js","manifest.webmanifest","icon.svg","remote.html","mossh.ico","launcher-brand.png","vendor"]
args=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed","--name","MOSSHStudio","--icon","mossh.ico","--noupx"]
for file in files:
    args.extend(["--add-data",file+(":vendor" if file=="vendor" else ":.")])
args.append("mossh_desktop.py")
subprocess.run(args,cwd=root,check=True)
