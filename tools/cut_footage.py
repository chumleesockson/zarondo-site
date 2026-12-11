"""Cut the site's gameplay loops and stills from takes the built game filmed.

The takes come from the game repository's clip recorder (a built copy of the game run with "-clip <scenes>"), which
writes each shot's frames to Logs/clips/<scene>/<n>-<shot>/f0000.jpg... beside the game: 3840 x 2160, 60 a second.
Shots are framed for an upright clip, so the middle of each frame is also a good upright picture.

    python tools/cut_footage.py loop <clips> --seg under-fire/2-side 0.5 3 --seg ... --out assets/puffoonery/hero-loop
    python tools/cut_footage.py loop <clips> --seg ... --tall --out assets/puffoonery/hero-loop-tall
    python tools/cut_footage.py still <clips> fun-untie/1-low 150 --out assets/puffoonery/arenas/funfair [--width 1280]

loop: the stretches (take, from second, seconds) end to end, crossfaded (--fade, 0 for hard cuts), the last back into
the first so it plays round with no join. Writes <out>.mp4 (H.264), <out>-av1.mp4 and <out>-poster.webp (its first
frame), each video made in two passes to come in under --mb megabytes. 16:9 at --width (default 1920), or with --tall
9:16 at --width (default 720). Frame a take as TAKE@ZOOM,X,Y: zoomed in ZOOM times round X,Y (shares of the
frame; the frames are 4K, so 2 is still full HD). --x centres a tall crop on X when a take has no framing.
still: one frame of a take as <out>.webp (and --jpg <file> for a full-size JPG), 16:9 at --width (default 1280).

Needs Pillow and imageio-ffmpeg (pip install --user imageio-ffmpeg), which brings its own ffmpeg.
"""
import argparse
import glob
import os
import subprocess
import tempfile

import imageio_ffmpeg
from PIL import Image

FPS_IN, FPS_OUT = 60, 30
FF = imageio_ffmpeg.get_ffmpeg_exe()
COLOUR = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def run(args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + args, check=True)


def crop_filter(tall, width, zoom=1.0, x=0.5, y=0.5):
    """The frame zoomed zoom times in round (x, y) (shares of the frame), 16:9, or with tall 9:16 of the zoomed
    height, scaled to width."""
    h = f"ih/{zoom}"
    w = f"ih/{zoom}*9/16" if tall else f"iw/{zoom}"
    out_h = round(width * (16 / 9 if tall else 9 / 16) / 2) * 2
    left = f"max(0\\,min(iw-{w}\\,iw*{x}-{w}/2))"
    top = f"max(0\\,min(ih-{h}\\,ih*{y}-{h}/2))"
    return f"crop={w}:{h}:{left}:{top},scale={width}:{out_h}:flags=lanczos"


def framing(take, x):
    """TAKE, or TAKE@ZOOM,X,Y: the take's folder, and how it's framed (zoom, x, y)."""
    if "@" not in take:
        return take, (1.0, x, 0.5)
    take, spec = take.split("@")
    zoom, fx, fy = (float(v) for v in spec.split(","))
    return take, (zoom, fx, fy)


def loop(clips, segs, fade, out, mb, tall, width, x):
    parts = []
    for take, start, length in segs:
        take, frame = framing(take, x)
        parts.append((os.path.join(clips, take), round(float(start) * FPS_IN), round(float(length) * FPS_IN), frame))
    take0, s0, n0, f0 = parts[0]
    head = round(fade * FPS_IN)
    chain = [(take0, s0 + head, n0 - head, f0)] + parts[1:] + [(take0, s0, head, f0)] if head > 0 else parts
    inputs, graph = [], []
    for i, (take, start, n, frame) in enumerate(chain):
        size = crop_filter(tall, width, *frame)
        inputs += ["-framerate", str(FPS_IN), "-start_number", str(start), "-i", os.path.join(take, "f%04d.jpg")]
        graph.append(f"[{i}:v]trim=end_frame={n},setpts=PTS-STARTPTS,fps={FPS_OUT},{size},"
                     f"scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p[s{i}]")
    if head == 0:
        graph.append("".join(f"[s{i}]" for i in range(len(chain))) + f"concat=n={len(chain)}:v=1:a=0[cut]")
        last, length = "cut", sum(c[2] for c in chain) / FPS_IN
    else:
        last, length = "s0", chain[0][2] / FPS_IN
        for i in range(1, len(chain)):
            offset = length - fade
            graph.append(f"[{last}][s{i}]xfade=transition=fade:duration={fade}:offset={offset:.4f}[x{i}]")
            last, length = f"x{i}", offset + chain[i][2] / FPS_IN
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    work = tempfile.mkdtemp(prefix="site-cut-")
    master = os.path.join(work, "master.mkv")
    run(inputs + ["-filter_complex", ";".join(graph), "-map", f"[{last}]", "-c:v", "ffv1"] + COLOUR + [master])
    kbps = int(mb * 8 * 1024 * 0.95 / length)
    print(f"{os.path.basename(out)}: {length:.2f} s at {kbps} kb/s")
    log = os.path.join(work, "x264")
    common = ["-i", master, "-an", "-c:v", "libx264", "-preset", "veryslow", "-profile:v", "high", "-pix_fmt", "yuv420p",
              "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.5)}k", "-bufsize", f"{kbps * 2}k", "-g", str(FPS_OUT * 2),
              "-passlogfile", log] + COLOUR
    run(common + ["-pass", "1", "-f", "null", os.devnull])
    run(common + ["-pass", "2", "-movflags", "+faststart", out + ".mp4"])
    log = os.path.join(work, "av1")
    common = ["-i", master, "-an", "-c:v", "libaom-av1", "-b:v", f"{kbps}k", "-row-mt", "1", "-tiles", "2x2",
              "-cpu-used", "3", "-pix_fmt", "yuv420p", "-g", str(FPS_OUT * 2), "-passlogfile", log] + COLOUR
    run(common + ["-pass", "1", "-f", "null", os.devnull])
    run(common + ["-pass", "2", "-movflags", "+faststart", out + "-av1.mp4"])
    poster = os.path.join(work, "poster.png")
    run(["-i", master, "-frames:v", "1", poster])
    Image.open(poster).convert("RGB").save(out + "-poster.webp", quality=82, method=6)
    for f in (out + ".mp4", out + "-av1.mp4", out + "-poster.webp"):
        print(f"  {f}: {os.path.getsize(f) / 1e6:.2f} MB")


def still(clips, take, frame, out, width, jpg, tall, x):
    frames = sorted(glob.glob(os.path.join(clips, take, "f*.jpg")))
    im = Image.open(frames[frame]).convert("RGB")
    if tall:
        w = round(im.height * 4 / 5)
        left = max(0, min(im.width - w, round(im.width * x - w / 2)))
        im = im.crop((left, 0, left + w, im.height))
    if jpg:
        full = im.resize((1920, 1080), Image.LANCZOS) if not tall else im
        full.save(jpg, quality=90, optimize=True, progressive=True)
    h = round(width * im.height / im.width)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.resize((width, h), Image.LANCZOS).save(out + ".webp", quality=84, method=6)
    print(f"{out}.webp {width}x{h} {os.path.getsize(out + '.webp') / 1e3:.0f} kB")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    lp = sub.add_parser("loop")
    lp.add_argument("clips")
    lp.add_argument("--seg", nargs=3, action="append", metavar=("TAKE", "FROM", "SECONDS"), required=True)
    lp.add_argument("--fade", type=float, default=0.5)
    lp.add_argument("--mb", type=float, default=5.5)
    lp.add_argument("--tall", action="store_true")
    lp.add_argument("--width", type=int)
    lp.add_argument("--x", type=float, default=0.5)
    lp.add_argument("--out", required=True)
    sp = sub.add_parser("still")
    sp.add_argument("clips")
    sp.add_argument("take")
    sp.add_argument("frame", type=int)
    sp.add_argument("--out", required=True)
    sp.add_argument("--width", type=int, default=1280)
    sp.add_argument("--jpg")
    sp.add_argument("--tall", action="store_true")
    sp.add_argument("--x", type=float, default=0.5)
    a = p.parse_args()
    if a.cmd == "loop":
        loop(a.clips, a.seg, a.fade, a.out, a.mb, a.tall, a.width or (720 if a.tall else 1920), a.x)
    else:
        still(a.clips, a.take, a.frame, a.out, a.width, a.jpg, a.tall, a.x)


if __name__ == "__main__":
    main()
