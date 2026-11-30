"""Watchable video of one run: the testers at work, then one captioned card per bug.

Usage: python3 tools/video.py runs/<id>   (after tools/report.py)
Writes runs/<id>/report/video.mp4: an intro of 4 phones side by side (real recordings,
idle time sped up), then each distinct bug with the screenshots of the phones that hit it.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
BG, FG, MUTED = (16, 22, 28), (236, 241, 245), (150, 164, 176)
SEV = {"blocker": (255, 107, 97), "major": (255, 160, 87), "minor": (227, 196, 90), "cosmetic": (169, 183, 196)}
FONT = "/System/Library/Fonts/Helvetica.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT, size, index=1 if bold else 0)


def wrap(d, text, f, width):
    words, lines, line = text.split(), [], ""
    for w in words:
        t = (line + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            line = t
        else:
            lines.append(line); line = w
    return lines + [line] if line else lines


def card(bug, n, total, phones, shots_dir, out):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    col = SEV.get(bug["severity"], MUTED)
    d.text((80, 60), f"Problem {n} of {total}", font=font(26), fill=MUTED)
    d.rounded_rectangle((80, 104, 80 + 24 + d.textlength(bug["severity"].upper(), font=font(22, True)), 140), 18, outline=col, width=2)
    d.text((92, 108), bug["severity"].upper(), font=font(22, True), fill=col)
    y = 160
    for line in wrap(d, bug["title"], font(44, True), W - 160)[:3]:
        d.text((80, y), line, font=font(44, True), fill=FG); y += 56
    d.text((80, y + 6), f"Seen on {bug['phones']} of {phones} phones", font=font(26), fill=MUTED)
    shots = bug["shots"][:4]
    if shots:
        top, bottom = y + 70, H - 60
        cell_w = (W - 160 - 40 * (len(shots) - 1)) // len(shots)
        for i, s in enumerate(shots):
            pic = Image.open(shots_dir / s["file"]).convert("RGB")
            pic.thumbnail((cell_w, bottom - top - 40))
            x = 80 + i * (cell_w + 40) + (cell_w - pic.width) // 2
            im.paste(pic, (x, top))
            d.rounded_rectangle((x - 2, top - 2, x + pic.width + 2, top + pic.height + 2), 8, outline=col, width=3)
            label = s["label"].split(",")[0] + "," + s["label"].split(",", 1)[1] if "," in s["label"] else s["label"]
            d.text((x + pic.width // 2, top + pic.height + 22), label[:48], font=font(20), fill=MUTED, anchor="mm")
    im.save(out)


def title(app, phones, bugs, out):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.text((W // 2, 440), f"{app}", font=font(72, True), fill=FG, anchor="mm")
    d.text((W // 2, 530), f"{phones} AI testers, {phones} phones: {len(bugs)} problems found", font=font(36), fill=MUTED, anchor="mm")
    im.save(out)


def intro(run, personas, out, seconds=20):
    """4 recordings side by side, sped up to fit `seconds`."""
    vids = [v for p in personas for v in sorted((run / p / "results" / p / "video").glob("rec_*.mp4"))[:1]][:4]
    if not vids:
        return None
    dur = max(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)],
                                   capture_output=True, text=True).stdout or 0) for v in vids)
    speed = max(1.0, dur / seconds)
    cw = W // len(vids)
    fc = "".join(f"[{i}:v]scale={cw - 40}:{H - 110}:force_original_aspect_ratio=decrease,pad={cw}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x10161c,"
                 f"tpad=stop_mode=clone:stop_duration={dur},trim=duration={dur},setpts=(PTS-STARTPTS)/{speed:.3f}[v{i}];" for i in range(len(vids)))
    fc += "".join(f"[v{i}]" for i in range(len(vids))) + f"hstack=inputs={len(vids)},scale={W}:{H},fps={FPS}[out]"
    lab = out.with_suffix(".png"); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W // 2, 26), f"The testers at work ({speed:.0f}x speed)" if speed > 1.05 else "The testers at work", font=font(26), fill=FG, anchor="mm")
    for i, v in enumerate(vids):
        d.text((i * cw + cw // 2, H - 22), v.parts[-5].title(), font=font(22), fill=MUTED, anchor="mm")
    im.save(lab)
    fc = fc.replace("[out]", "[g]") + f";[g][{len(vids)}:v]overlay[out]"
    args = ["ffmpeg", "-y", "-v", "error"] + sum((["-i", str(v)] for v in vids), []) + ["-i", str(lab),
        "-filter_complex", fc, "-map", "[out]", "-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)]
    subprocess.run(args, check=True)
    return out


def main(run_dir):
    run = Path(run_dir); rep = run / "report"
    data = json.loads((rep / "bugs.json").read_text())
    bugs, phones = data["bugs"], data["phones"]
    tmp = Path(tempfile.mkdtemp())
    parts = []
    title(data["app"], phones, bugs, tmp / "title.png"); parts.append((tmp / "title.png", 3))
    most = sorted({p for b in bugs for p in b["personas"]}, key=lambda p: -sum(p in b["personas"] for b in bugs))
    # shortcut: the recordings show what testers type at sign-in (phone numbers); NO_INTRO=1 leaves them out
    clip = None if os.environ.get("NO_INTRO") == "1" else intro(run, most, tmp / "intro.mp4")
    for n, b in enumerate(bugs, 1):
        card(b, n, len(bugs), phones, rep, tmp / f"bug{n:02d}.png"); parts.append((tmp / f"bug{n:02d}.png", 6))
    segs = []
    for i, (png, secs) in enumerate(parts):
        seg = tmp / f"s{i:02d}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", str(secs), "-i", str(png), "-r", str(FPS),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-vf", f"scale={W}:{H}", str(seg)], check=True)
        segs.append(seg)
        if i == 0 and clip:
            segs.append(clip)
    (tmp / "list.txt").write_text("".join(f"file '{s}'\n" for s in segs))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                    "-c:v", "libx264", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(rep / "video.mp4")], check=True)
    print(rep / "video.mp4")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
