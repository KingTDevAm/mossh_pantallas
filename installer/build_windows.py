"""Build the Windows onedir bundle, including a local branded icon."""
import struct
import subprocess
import sys
import zlib
from pathlib import Path

root=Path(__file__).resolve().parent.parent
icon=root/"mossh.ico"
def chunk(name,data):
    return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data)&0xffffffff)
size=64
rows=[]
for y in range(size):
    row=bytearray([0])
    for x in range(size):
        mark=(12<=x<=20 and 14<=y<=49) or (44<=x<=52 and 14<=y<=49) or (20<x<44 and 14<=y<=37 and abs(y-(14+min(x-20,44-x)*1.5))<=5)
        row.extend((232,43,29,255) if mark else (20,20,22,255))
    rows.append(row)
png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows)))+chunk(b"IEND",b"")
icon.write_bytes(struct.pack("<HHHBBBBHHII",0,1,1,size,size,0,0,1,32,len(png),22)+png)
files=["index.html","mapping.js","app.js","media.js","perf.js","shows.js","sw.js","manifest.webmanifest","icon.svg","remote.html","mossh.ico","vendor"]
args=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed","--name","MOSSHStudio","--icon","mossh.ico","--noupx"]
for file in files:
    args.extend(["--add-data",file+(":vendor" if file=="vendor" else ":.")])
args.append("mossh_desktop.py")
subprocess.run(args,cwd=root,check=True)
