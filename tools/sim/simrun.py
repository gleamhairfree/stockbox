#!/usr/bin/env python3
"""Drive the Rockbox UI simulator headlessly.
usage: simrun.py SIMDIR OUTDIR 'cmd;cmd;...'
cmds: k:<keysym>[*n]  (tap key n times)   h:<keysym>:<secs> (hold)  w:<secs>  s:<name> (screenshot)
"""
import subprocess, sys, time, os, signal
simdir, outdir, script = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(outdir, exist_ok=True)
disp = ":%d" % (90 + os.getpid() % 9)
xv = subprocess.Popen(["Xvfb", disp, "-screen", "0", "800x600x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.0)
env = dict(os.environ, DISPLAY=disp, SDL_AUDIODRIVER="dummy")
log = open(os.path.join(outdir, "sim.log"), "w")
rb = subprocess.Popen(["./rockboxui", "--nobackground"], cwd=simdir, env=env, stdout=log, stderr=subprocess.STDOUT)
def x(*a):
    return subprocess.run(["xdotool", *a], env=env, capture_output=True, text=True).stdout.strip()
wid = ""
for _ in range(150):  # up to 30 s: the first start can be slow
    time.sleep(0.2)
    wid = x("search", "--name", "iPod")
    if wid: wid = wid.split()[0]; break
if not wid:
    rb.kill(); xv.kill(); sys.exit("no sim window")
time.sleep(2.5)
try:
    for c in [c.strip() for c in script.split(";") if c.strip()]:
        if c.startswith("k:"):
            k = c[2:]; n = 1
            if "*" in k: k, n = k.split("*"); n = int(n)
            for _ in range(n):
                x("windowfocus", "--sync", wid); x("keydown", k); time.sleep(0.08); x("keyup", k); time.sleep(0.25)
        elif c.startswith("h:"):
            _, k, s = c.split(":"); x("windowfocus", "--sync", wid); x("keydown", k); time.sleep(float(s)); x("keyup", k); time.sleep(0.3)
        elif c.startswith("w:"):
            time.sleep(float(c[2:]))
        elif c.startswith("s:"):
            subprocess.run(["timeout", "10", "import", "-window", wid, os.path.join(outdir, c[2:] + ".png")], env=env)
finally:
    rb.send_signal(signal.SIGINT); time.sleep(0.5); rb.kill(); xv.kill()
