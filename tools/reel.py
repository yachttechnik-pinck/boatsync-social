#!/usr/bin/env python3
"""Reel aus Karussell-Folien: python3 tools/reel.py <post-id> <ausgabe.mp4>
Jede Folie 3,5 s mit leichtem Zoom, Überblendung, 1080x1920 auf dunklem Grund, stille Tonspur."""
import glob, subprocess, sys
pid, out = sys.argv[1], sys.argv[2]
imgs = sorted(glob.glob(f"docs/m/{pid}/*.jpg"), key=lambda p: int(p.split('/')[-1].split('.')[0]))
D, X, FPS = 3.5, 0.5, 30
args, filt = [], []
for i, im in enumerate(imgs):
    args += ["-loop", "1", "-t", str(D), "-i", im]
    n = int(D * FPS)
    filt.append(f"[{i}:v]scale=1080:1350,zoompan=z='1+0.04*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1350:fps={FPS},"
                f"pad=1080:1920:0:285:color=0x0a0f16,setsar=1,format=yuv420p[v{i}]")
last = "v0"; off = D - X
for i in range(1, len(imgs)):
    filt.append(f"[{last}][v{i}]xfade=transition=fade:duration={X}:offset={off:.2f}[x{i}]")
    last = f"x{i}"; off += D - X
total = D * len(imgs) - X * (len(imgs) - 1)
args += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex", ";".join(filt),
                "-map", f"[{last}]", "-map", f"{len(imgs)}:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", out], check=True)
print(out, f"{total:.1f}s")
