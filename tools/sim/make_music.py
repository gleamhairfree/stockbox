#!/usr/bin/env python3
"""Generate a small fictitious music library (silent MP3s with tags and
cover art) for testing themes in the simulator.
usage: make_music.py SIMDISK    (needs ffmpeg, Pillow, mutagen)
"""
import os, subprocess, sys, random
from PIL import Image, ImageDraw
from mutagen.id3 import ID3, TIT2, TPE1, TALB, TRCK, TDRC, APIC, TPE2
import io
root = sys.argv[1]
albums = [
  ("Northbound Lights", "Glass Harbour", 2008, [(30,90,160),(240,170,60)], ["Opening Signal", "Paper Satellites", "Slow Motion Weather", "A Very Long Song Title That Definitely Needs To Scroll Across", "Harbour Lights", "Último Café"]),
  ("The Quiet Static", "Tape Hiss Summer", 2006, [(200,40,60),(20,20,30)], ["Cassette", "Rewind", "Side B", "Fade Out"]),
  ("Mira Okafor", "Field Recordings", 2011, None, ["Morning Birds", "Rain on Tin", "Night Train"]),
  ("Atlas & The Cartographers", "Contour Lines", 2009, [(40,140,90),(230,230,210)], ["North", "East", "South", "West", "Compass Rose"]),
]
def cover(cols, seed):
    random.seed(seed)
    im = Image.new("RGB",(500,500),cols[0]); d=ImageDraw.Draw(im)
    for i in range(12):
        x,y=random.randint(-100,500),random.randint(-100,500); r=random.randint(40,200)
        c=tuple(int(a*0.5+b*0.5+random.randint(-30,30)) for a,b in zip(cols[0],cols[1]))
        d.ellipse((x,y,x+r,y+r),fill=c)
    d.rectangle((0,400,500,500),fill=cols[1])
    b=io.BytesIO(); im.save(b,"JPEG",quality=85); return b.getvalue()
for ai,(artist,album,year,cols,tracks) in enumerate(albums):
    d=os.path.join(root,"Music",artist,album); os.makedirs(d,exist_ok=True)
    art = cover(cols, ai) if cols else None
    for i,t in enumerate(tracks,1):
        fn=os.path.join(d,"%02d %s.mp3"%(i,t.replace("/","-")))
        if not os.path.exists(fn):
            subprocess.run(["ffmpeg","-loglevel","error","-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-t",str(150+i*17),"-b:a","128k",fn],check=True)
        tags=ID3(); tags.add(TIT2(encoding=3,text=t)); tags.add(TPE1(encoding=3,text=artist)); tags.add(TPE2(encoding=3,text=artist))
        tags.add(TALB(encoding=3,text=album)); tags.add(TRCK(encoding=3,text="%d/%d"%(i,len(tracks)))); tags.add(TDRC(encoding=3,text=str(year)))
        if art: tags.add(APIC(encoding=3,mime="image/jpeg",type=3,desc="Cover",data=art))
        tags.save(fn, v2_version=3)
    if art: open(os.path.join(d,"cover.jpg"),"wb").write(art)
print("ok")
