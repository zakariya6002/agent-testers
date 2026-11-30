"""Merged bug report for one decrypted run: one entry per distinct bug, with screenshots.

Usage: SUMMARY_GROUPING=1 python3 tools/report.py runs/<id> "App name"
Writes runs/<id>/report/ (index.html + shots/*.jpg) and runs/<id>/report/bugs.json.
Grouping uses the tool's own Claude grouping (scripts/summarize.py); without the claude CLI
it falls back to identical titles.
"""
import html, json, os, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import summarize as s  # noqa: E402

SEV = {"blocker": 0, "major": 1, "minor": 2, "cosmetic": 3}


def screens_by_finding(run_dir):
    """Same order as summarize.load: the screenshot numbers each finding cites."""
    out = []
    for persona, data in s.per_persona(run_dir):
        for i in data.get("issues") or []:
            if isinstance(i, dict):
                out.append((persona, [str(x) for x in i.get("screens") or []]))
    return out


def in_app(run, persona, nums):
    """The first cited screen that shows the app, not the phone's home screen."""
    for n in nums:
        xml = run / persona / "results" / persona / f"{n}.xml"
        if xml.exists() and "launcher" not in xml.read_text(errors="ignore"):
            return n
    return nums[0]


PRIVATE = re.compile(r"\d[\d +()-]{7,}\d")  # phone numbers and long IDs typed into fields


def hide_private(im, xml):
    """Blurs every on-screen text that looks like a phone number, and every password field."""
    if not xml.exists():
        return im
    try:
        nodes = ET.parse(xml).iter("node")
    except ET.ParseError:
        return im
    for node in nodes:
        text = node.get("text", "")
        if node.get("password") == "true" or PRIVATE.search(text):
            b = re.findall(r"\d+", node.get("bounds", ""))
            if len(b) == 4:
                box = tuple(map(int, b))
                if box[2] > box[0] and box[3] > box[1]:
                    im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(18)), box[:2])
    return im


def shot(run, persona, n, dest):
    for src in (run / persona / "results" / persona / f"{n}.png",):
        if src.exists():
            name = f"{persona}-{n}.jpg"
            im = hide_private(Image.open(src).convert("RGB"), src.with_suffix(".xml"))
            im.thumbnail((540, 1200))
            im.save(dest / name, quality=80)
            return name
    return None


def main(run_dir, app):
    run = Path(run_dir)
    findings, scores = s.load(run_dir)
    shots = screens_by_finding(run_dir)
    groups = s.group_with_claude(findings) or s.group_by_title(findings)
    people = s.personas_by_id()
    out = run / "report"; (out / "shots").mkdir(parents=True, exist_ok=True)
    by_id = {f["id"]: f for f in findings}
    bugs = []
    for g in groups:
        fs = [by_id[i] for i in g["ids"]]
        personas = sorted({f["persona"] for f in fs})
        pics = []
        for f in fs:  # one screenshot per phone, the first one the tester cited
            persona, nums = shots[f["id"] - 1]
            if nums and persona not in {p["persona"] for p in pics}:
                name = shot(run, persona, in_app(run, persona, nums), out / "shots")
                if name:
                    dev, loc, size = s.phone(people.get(persona))
                    pics.append({"persona": persona, "file": "shots/" + name,
                                 "label": f"{persona.title()}: {dev}, text {size}, {people.get(persona, {}).get('device', {}).get('theme', '')}"})
        bugs.append({"title": g["title"] or fs[0]["title"],
                     "severity": min((f["severity"] for f in fs), key=lambda x: SEV.get(x, 9)),
                     "phones": len(personas), "personas": personas,
                     "screens": sorted({f["screen"] for f in fs if f["screen"]}),
                     "reports": [f["title"] for f in fs], "shots": pics[:4]})
    bugs.sort(key=lambda b: (SEV.get(b["severity"], 9), -b["phones"], b["title"].lower()))
    total = len({f["persona"] for f in findings})
    (out / "bugs.json").write_text(json.dumps({"app": app, "phones": total, "bugs": bugs}, indent=1))
    (out / "index.html").write_text(page(app, total, len(findings), bugs))
    print(f"{len(bugs)} distinct bugs from {len(findings)} reports on {total} phones: {out}/index.html")


def page(app, phones, reports, bugs):
    e = html.escape
    counts = {k: sum(b["severity"] == k for b in bugs) for k in SEV}
    rows = []
    for n, b in enumerate(bugs, 1):
        pics = "".join(f'<figure><img src="{e(p["file"])}" alt="{e(p["label"])}" loading="lazy">'
                       f'<figcaption>{e(p["label"])}</figcaption></figure>' for p in b["shots"])
        others = "".join(f"<li>{e(r)}</li>" for r in b["reports"])
        rows.append(f"""<article class="bug" id="bug-{n}">
<header><span class="sev {e(b['severity'])}">{e(b['severity'])}</span>
<h2>{e(b['title'])}</h2></header>
<p class="meta">Seen on {b['phones']} of {phones} phones ({e(', '.join(p.title() for p in b['personas']))})
{(' · Screen: ' + e(', '.join(b['screens']))) if b['screens'] else ''}</p>
<div class="shots">{pics}</div>
<details><summary>What each tester wrote ({len(b['reports'])})</summary><ul>{others}</ul></details>
</article>""")
    summary = ", ".join(f"{v} {k}" for k, v in counts.items() if v)
    return f"""<title>{e(app)} Test Report</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* Layout: a summary line, then one card per distinct bug with its screenshots in a row. */
:root {{ --bg:#f4f6f8; --panel:#fff; --fg:#17212b; --muted:#5d6b78; --line:#dbe2e8;
  --blocker:#b42318; --major:#c4560c; --minor:#8a6d00; --cosmetic:#4b5b6a; --font:"Inter",system-ui,sans-serif; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0f161c; --panel:#17212a; --fg:#e5ecf1;
  --muted:#93a3b1; --line:#283641; --blocker:#ff7b72; --major:#ffa057; --minor:#e3c45a; --cosmetic:#a9b7c4; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#0f161c; --panel:#17212a; --fg:#e5ecf1; --muted:#93a3b1; --line:#283641;
  --blocker:#ff7b72; --major:#ffa057; --minor:#e3c45a; --cosmetic:#a9b7c4; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.5 var(--font); }}
main {{ max-width:1100px; margin:0 auto; padding-block:28px 48px;
  padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }}
h1 {{ font-size:1.6rem; margin:0 0 4px; text-wrap:balance; }}
.lead {{ color:var(--muted); margin:0 0 24px; }}
.bug {{ background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:18px; margin-bottom:16px; }}
.bug header {{ display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; }}
.bug h2 {{ font-size:1.05rem; margin:0; min-width:0; flex:1; }}
.sev {{ font-size:12px; font-weight:600; text-transform:capitalize; letter-spacing:.02em; color:var(--sev); border:1px solid var(--sev); border-radius:99px; padding:1px 9px; }}
.sev.blocker {{ --sev:var(--blocker) }} .sev.major {{ --sev:var(--major) }} .sev.minor {{ --sev:var(--minor) }} .sev.cosmetic {{ --sev:var(--cosmetic) }}
.meta {{ color:var(--muted); margin:6px 0 12px; font-size:14px; }}
.shots {{ display:flex; gap:12px; overflow-x:auto; padding-bottom:4px; }}
figure {{ margin:0; flex:0 0 180px; }}
figure img {{ width:100%; border-radius:6px; border:1px solid var(--line); display:block; }}
figcaption {{ font-size:12px; color:var(--muted); margin-top:4px; }}
details {{ margin-top:10px; font-size:14px; color:var(--muted); }}
summary {{ cursor:pointer; }}
</style>
<main>
<h1>{e(app)}: what the AI testers found</h1>
<p class="lead">{len(bugs)} distinct problems from {reports} reports on {phones} phones ({e(summary)}). Each card shows the phones that hit it, with the tester's own screenshot. Check the screenshots before acting: testers sometimes misread a screen.</p>
{''.join(rows)}
</main>
"""


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
