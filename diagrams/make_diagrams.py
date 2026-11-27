"""Writes the four presentation diagrams (diagram-design default skin, slide-16x9 ramp).
Run:  python diagrams/make_diagrams.py   (reads outputs/results.json)
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = json.loads((HERE.parent / "outputs" / "results.json").read_text())

PAPER, INK, MUTED, SOFT, ACCENT = "#f5f5f5", "#2d3142", "#4f5d75", "#5a6580", "#bf4520"
ACC_TINT, RULE_SOLID = "rgba(191,69,32,0.08)", "#bfc0c0"
SANS, MONO, SERIF = "'Geist', system-ui, sans-serif", "'Geist Mono', ui-monospace, monospace", "'Instrument Serif', serif"

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Geist', system-ui, sans-serif; background: #f5f5f5; color: #2d3142; min-height: 100vh;
           display: flex; align-items: center; justify-content: center; padding: 3rem 2rem; }}
    .frame {{ max-width: {w}px; width: 100%; }}
    .diagram-container {{ width: 100%; overflow-x: auto; }}
    .eyebrow {{ font-family: 'Geist Mono', monospace; font-size: 0.66rem; font-weight: 500; letter-spacing: 0.18em;
               text-transform: uppercase; color: #4f5d75; margin-bottom: 0.5rem; }}
    h1 {{ font-family: 'Instrument Serif', serif; font-size: 2rem; font-weight: 400; letter-spacing: -0.02em;
         line-height: 1.15; margin-bottom: 1.5rem; }}
    svg {{ width: 100%; min-width: {w}px; display: block; }}
    @media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
  </style>
</head>
<body>
  <div class="frame">
    <p class="eyebrow">{kind} · Diagram Design</p>
    <h1>{title}</h1>
    <div class="diagram-container">
"""
TAIL = """    </div>
  </div>
</body>
</html>
"""
MARKERS = f"""  <defs>
    <marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{MUTED}"/></marker>
    <marker id="arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{ACCENT}"/></marker>
  </defs>"""

ICONS = {
    "database": '<path d="M4 6a8 3 0 1 0 16 0a8 3 0 1 0 -16 0" /> <path d="M4 6v6a8 3 0 0 0 16 0v-6" /> <path d="M4 12v6a8 3 0 0 0 16 0v-6" />',
    "search": '<path d="M3 10a7 7 0 1 0 14 0a7 7 0 1 0 -14 0" /> <path d="M21 21l-6 -6" />',
    "users": '<path d="M5 7a4 4 0 1 0 8 0a4 4 0 1 0 -8 0" /> <path d="M3 21v-2a4 4 0 0 1 4 -4h4a4 4 0 0 1 4 4v2" /> <path d="M16 3.13a4 4 0 0 1 0 7.75" /> <path d="M21 21v-2a4 4 0 0 0 -3 -3.85" />',
    "log": '<path d="M14 3v4a1 1 0 0 0 1 1h4" /> <path d="M17 21h-10a2 2 0 0 1 -2 -2v-14a2 2 0 0 1 2 -2h7l5 5v11a2 2 0 0 1 -2 2" /> <path d="M9 9l1 0" /> <path d="M9 13l6 0" /> <path d="M9 17l6 0" />',
    "monitoring": '<path d="M4 19l16 0" /> <path d="M4 15l4 -6l4 2l4 -5l4 4" />',
    "file": '<path d="M14 3v4a1 1 0 0 0 1 1h4" /> <path d="M17 21h-10a2 2 0 0 1 -2 -2v-14a2 2 0 0 1 2 -2h7l5 5v11a2 2 0 0 1 -2 2" />',
}


def svg_open(slug, w, h, title, desc):
    return (f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-labelledby="{slug}-title {slug}-desc">\n'
            f'  <title id="{slug}-title">{title}</title>\n  <desc id="{slug}-desc">{desc}</desc>\n')


def write(slug, kind, title, w, body):
    (HERE / f"{slug}.html").write_text(HEAD.format(title=title, kind=kind, w=w) + body + TAIL, encoding="utf-8")


# ---------------------------------------------------------------- 1. Method steps
def steps():
    slug, W, H = "method-steps", 1280, 336
    data = [
        ("frame", "Frame", ["7,136 city-days", "CPCB PM2.5, 2019"], "database"),
        ("size", "Sample size", ["n = 446 from 2018 S", "margin ±5.08 µg/m³"], "search"),
        ("draw", "Draw samples", ["6 designs, same n", "fixed seed 2026"], "users"),
        ("estimate", "Estimate", ["mean, total, share", "SE, 95% CI, FPC"], "log"),
        ("compare", "Compare", ["RE, ANOVA, F-tests", "500-run simulation"], "monitoring"),
        ("recommend", "Recommend", ["precision, cost", "and convenience"], "file"),
    ]
    focal = "compare"
    n = len(data)
    stage_w = min(224, 4 * ((1280 - 160) // (4 * n)))
    start_x = (W - n * stage_w) // 2
    off = -120  # canonical layout shifted up to crop empty space
    rail_y, num_y, med_cy, title_y, d1, d2 = 240 + off, 164 + off, 264 + off, 360 + off + 8, 388 + off + 16, 408 + off + 20
    s = svg_open(slug, W, H, "Project method in six steps",
                 "Six ordered steps from building the frame to recommending a design; comparing the designs is the focal step.")
    s += f'  <rect width="100%" height="100%" fill="{PAPER}"/>\n  <g aria-hidden="true">\n'
    for i, (key, *_r) in enumerate(data):
        x = start_x + i * stage_w
        if key == focal:
            s += (f'    <rect x="{x}" y="{rail_y}" width="{stage_w}" height="48" fill="{ACC_TINT}" data-role="rail" '
                  f'data-step="{key}" data-index="{i + 1}" data-focal="true"/>\n')
        else:
            fill = "rgba(45,49,66,0.05)" if i % 2 == 0 else "rgba(45,49,66,0.09)"
            s += f'    <rect x="{x}" y="{rail_y}" width="{stage_w}" height="48" fill="{fill}" data-role="rail" data-step="{key}" data-index="{i + 1}"/>\n'
    fx = start_x + [k for k, *_ in data].index(focal) * stage_w
    s += f'    <line x1="{fx}" y1="{rail_y}" x2="{fx + stage_w}" y2="{rail_y}" stroke="{ACCENT}" stroke-width="1"/>\n'
    s += f'    <line x1="{fx}" y1="{rail_y + 48}" x2="{fx + stage_w}" y2="{rail_y + 48}" stroke="{ACCENT}" stroke-width="1"/>\n'
    for i, (key, *_r) in enumerate(data):
        cx = start_x + i * stage_w + stage_w // 2
        col = ACCENT if key == focal else RULE_SOLID
        s += f'    <line x1="{cx}" y1="{184 + off}" x2="{cx}" y2="{220 + off}" stroke="{col}" stroke-width="1"/>\n'
    s += "  </g>\n"
    s += f'  <g font-family="{MONO}" font-size="12" font-weight="600" letter-spacing="0.14em" text-anchor="middle">\n'
    for i, (key, *_r) in enumerate(data):
        cx = start_x + i * stage_w + stage_w // 2
        s += f'    <text x="{cx}" y="{num_y}" fill="{ACCENT if key == focal else MUTED}" data-role="number" data-step="{key}">{i + 1:02d}</text>\n'
    s += "  </g>\n"
    s += f'  <g aria-hidden="true" fill="{PAPER}" stroke-width="1">\n'
    for i, (key, *_r) in enumerate(data):
        cx = start_x + i * stage_w + stage_w // 2
        if key == focal:
            s += f'    <circle cx="{cx}" cy="{med_cy}" r="36" stroke="none"/>\n'
            s += (f'    <circle cx="{cx}" cy="{med_cy}" r="36" fill="{ACC_TINT}" stroke="{ACCENT}" data-role="medallion" '
                  f'data-step="{key}" data-focal="true"/>\n')
        else:
            s += f'    <circle cx="{cx}" cy="{med_cy}" r="36" stroke="{INK}" data-role="medallion" data-step="{key}"/>\n'
    s += "  </g>\n"
    for i, (key, name, desc, icon) in enumerate(data):
        cx = start_x + i * stage_w + stage_w // 2
        col = ACCENT if key == focal else INK
        s += (f'  <g aria-hidden="true" transform="translate({cx - 16},{med_cy - 16}) scale(1.3333)" fill="none" stroke="{col}" '
              f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>\n')
        s += f'  <text x="{cx}" y="{title_y}" fill="{col}" font-size="16" font-weight="600" font-family="{SANS}" text-anchor="middle">{name}</text>\n'
        s += f'  <text x="{cx}" y="{d1}" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="middle">{desc[0]}</text>\n'
        s += f'  <text x="{cx}" y="{d2}" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="middle">{desc[1]}</text>\n'
    s += "</svg>\n"
    write(slug, "Steps", "Project method in six steps", W, s)


# ---------------------------------------------------------------- 2. Survey structure (nested)
def nested():
    slug, W, H = "survey-structure", 1280, 720
    U4 = R["unit4"]
    rings = [  # x, y, w, h, stroke, fill, label, label colour, right note
        (40, 64, 1200, 552, "rgba(45,49,66,0.30)", "rgba(45,49,66,0.015)", "POPULATION · UNIT 1 SRS", MUTED,
         f"N = {R['frame']['N']:,} city-days · {R['frame']['cities_2019_with_data']} cities · 2019"),
        (96, 136, 1088, 408, "rgba(45,49,66,0.45)", "rgba(45,49,66,0.025)", "STRATA · UNIT 2", MUTED,
         "4 IMD seasons: Winter · Pre-monsoon · Monsoon · Post-monsoon"),
        (152, 208, 976, 264, MUTED, "rgba(45,49,66,0.035)", "CLUSTERS · UNIT 4", INK,
         f"{U4['Ncl']} city-months, about {round(U4['Mbar'])} days each"),
        (208, 280, 864, 120, ACCENT, "rgba(191,69,32,0.06)", "UNIT", ACCENT, None),
    ]
    s = svg_open(slug, W, H, "How the population is structured",
                 "City-days nest inside city-month clusters, which nest inside four season strata, inside the 2019 population.")
    s += f'  <rect width="100%" height="100%" fill="{PAPER}"/>\n'
    for x, y, w, h, stroke, fill, *_ in rings:
        s += f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1"/>\n'
    for x, y, w, h, stroke, fill, label, lcol, note in rings:
        lw = int(len(label) * 12 * 0.74 + 24 + 3) // 4 * 4
        s += f'  <rect x="{x + 16}" y="{y - 10}" width="{lw}" height="20" fill="{PAPER}"/>\n'
        weight = ' font-weight="600"' if lcol == ACCENT else ""
        s += (f'  <text x="{x + 28}" y="{y + 4}" fill="{lcol}" font-size="12" font-family="{MONO}" letter-spacing="0.12em"{weight}>'
              f'{label}</text>\n')
        if note:
            s += f'  <text x="{x + w - 24}" y="{y + 36}" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="end">{note}</text>\n'
    s += f'  <text x="640" y="336" fill="{INK}" font-size="16" font-weight="600" font-family="{SANS}" text-anchor="middle">One city on one day</text>\n'
    s += (f'  <text x="640" y="360" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="middle">'
          f'y = daily PM2.5 (µg/m³) · a = 1 if y &gt; 60 (NAAQS)</text>\n')
    s += (f'  <text x="640" y="664" fill="{INK}" font-size="20" font-style="italic" font-family="{SERIF}" text-anchor="middle">'
          f'The frame is listed city by city, then by date: every 16th unit is the systematic sample (Unit 3)</text>\n')
    s += "</svg>\n"
    write(slug, "Nested", "How the population is structured", W, s)


# ---------------------------------------------------------------- 3. Efficiency ranking (horizontal bars)
def bars():
    slug, W, H = "efficiency-ranking", 1280, 720
    rows = [(c["design"], c["RE_vs_SRSWOR"]) for c in R["comparison"]]
    rows.sort(key=lambda t: -t[1])
    x0, x1, vmax = 320, 1200, 5.0
    px = (x1 - x0) / vmax
    pitch, first = 88, 104
    s = svg_open(slug, W, H, "Relative efficiency of the six designs",
                 "Horizontal bars of relative efficiency against SRSWOR; systematic sampling is 4.66 times as efficient and cluster sampling 0.05.")
    s += f'  <rect width="100%" height="100%" fill="{PAPER}"/>\n'
    for t in range(0, 6):
        x = x0 + t * px
        stroke = "rgba(45,49,66,0.25)" if t == 0 else "rgba(45,49,66,0.08)"
        s += f'  <line x1="{x:.0f}" y1="64" x2="{x:.0f}" y2="600" stroke="{stroke}" stroke-width="{1 if t == 0 else 0.8}"/>\n'
        s += f'  <text x="{x:.0f}" y="628" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="middle">{t}×</text>\n'
    xb = x0 + px
    s += f'  <line x1="{xb:.0f}" y1="64" x2="{xb:.0f}" y2="600" stroke="{INK}" stroke-width="1" stroke-dasharray="5,4"/>\n'
    s += f'  <rect x="{xb - 56:.0f}" y="36" width="112" height="20" fill="{PAPER}"/>\n'
    s += f'  <text x="{xb:.0f}" y="50" fill="{INK}" font-size="12" font-family="{MONO}" text-anchor="middle" letter-spacing="0.06em">SRS BASELINE</text>\n'
    for i, (name, re) in enumerate(rows):
        yc = first + i * pitch
        bw = max(4, re * px)
        focal = name == "Systematic"
        fill, stroke, lab = (("rgba(191,69,32,0.12)", ACCENT, ACCENT) if focal else ("rgba(79,93,117,0.15)", MUTED, MUTED))
        s += f'  <rect x="{x0}" y="{yc - 22}" width="{bw:.0f}" height="44" fill="{PAPER}"/>\n'
        s += f'  <rect x="{x0}" y="{yc - 22}" width="{bw:.0f}" height="44" fill="{fill}" stroke="{stroke}" stroke-width="1"/>\n'
        s += f'  <text x="{x0 - 16}" y="{yc + 6}" fill="{INK}" font-size="16" font-weight="600" font-family="{SANS}" text-anchor="end">{name}</text>\n'
        lx = xb + 12 if xb - 48 < x0 + bw <= xb else x0 + bw + 12
        s += (f'  <text x="{lx:.0f}" y="{yc + 5}" fill="{lab}" font-size="12" font-family="{MONO}"'
              f'{" font-weight=\"600\"" if focal else ""}>{re:.2f}×</text>\n')
    s += (f'  <text x="{(x0 + x1) / 2:.0f}" y="660" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="middle" '
          f'letter-spacing="0.14em">RELATIVE EFFICIENCY VS SRSWOR (TRUE DESIGN VARIANCES, n = 446)</text>\n')
    s += "</svg>\n"
    write(slug, "Bar chart", "Relative efficiency of the six designs", W, s)


# ---------------------------------------------------------------- 4. CPCB data flow
def flow():
    slug, W, H = "cpcb-data-flow", 1280, 720
    BH = 88
    rows = {"top": 188, "mid": 316, "bot": 444}          # box tops; centres = top + 44
    cols = {"c1": (40, 248), "c2": (368, 232), "c3": (680, 232), "c4": (992, 248)}

    def box(col, top, h, name, sub, tag, focal=False):
        x, w = cols[col]
        stroke = ACCENT if focal else INK
        fill = ACC_TINT if focal else "#ffffff"
        cy = top + h / 2
        tw = int(len(tag) * 8 * 0.62 + 16 + 3) // 4 * 4
        out = f'  <rect x="{x}" y="{top}" width="{w}" height="{h}" rx="6" fill="{PAPER}"/>\n'
        out += f'  <rect x="{x}" y="{top}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1"/>\n'
        out += (f'  <rect x="{x + 8}" y="{top + 8}" width="{tw}" height="14" rx="2" fill="none" stroke="{stroke}" '
                f'stroke-opacity="0.4" stroke-width="0.8"/>\n')
        out += (f'  <text x="{x + 8 + tw / 2:.0f}" y="{top + 18}" fill="{stroke}" font-size="8" font-family="{MONO}" '
                f'text-anchor="middle" letter-spacing="0.08em">{tag}</text>\n')
        ny = cy - 8 if len(sub) == 2 else cy - 2
        out += (f'  <text x="{x + w / 2:.0f}" y="{ny:.0f}" fill="{ACCENT if focal else INK}" font-size="16" font-weight="600" '
                f'font-family="{SANS}" text-anchor="middle">{name}</text>\n')
        for j, line in enumerate(sub):
            out += (f'  <text x="{x + w / 2:.0f}" y="{ny + 22 + j * 17:.0f}" fill="{MUTED}" font-size="12" font-family="{MONO}" '
                    f'text-anchor="middle">{line}</text>\n')
        return out

    def arrow(x1, x2, y, label, accent=False):
        mk = "arrow-accent" if accent else "arrow"
        col = ACCENT if accent else MUTED
        out = f'  <line x1="{x1}" y1="{y}" x2="{x2 - 2}" y2="{y}" stroke="{col}" stroke-width="1.2" marker-end="url(#{mk})"/>\n'
        lw = int(len(label) * 12 * 0.62 + 12 + 3) // 4 * 4
        mx = (x1 + x2) / 2
        out += f'  <rect x="{mx - lw / 2:.0f}" y="{y - 28}" width="{lw}" height="18" rx="2" fill="{PAPER}"/>\n'
        out += (f'  <text x="{mx:.0f}" y="{y - 14}" fill="{SOFT}" font-size="12" font-family="{MONO}" text-anchor="middle" '
                f'letter-spacing="0.06em">{label}</text>\n')
        return out

    s = svg_open(slug, W, H, "How CPCB air quality data flows",
                 "Manual and continuous stations feed SPCB laboratories and the CPCB central database, which publishes the AQI bulletin, NCAP tracking and open data.")
    s += MARKERS + "\n" + f'  <rect width="100%" height="100%" fill="{PAPER}"/>\n'
    for col, txt in (("c1", "COLLECT"), ("c2", "ANALYSE"), ("c3", "COMPILE"), ("c4", "PUBLISH")):
        x, w = cols[col]
        s += f'  <text x="{x + w / 2:.0f}" y="148" fill="{MUTED}" font-size="12" font-family="{MONO}" text-anchor="middle" letter-spacing="0.18em">{txt}</text>\n'
        s += f'  <line x1="{x}" y1="160" x2="{x + w}" y2="160" stroke="{RULE_SOLID}" stroke-width="1"/>\n'
    yt, ym, yb = rows["top"] + 44, rows["mid"] + 44, rows["bot"] + 44
    # arrows first
    s += arrow(cols["c1"][0] + cols["c1"][1], cols["c2"][0], yt, "FILTERS")
    s += arrow(cols["c2"][0] + cols["c2"][1], cols["c3"][0], yt, "QA DATA")
    s += arrow(cols["c1"][0] + cols["c1"][1], cols["c3"][0], yb, "15-MIN FEED")
    s += arrow(cols["c3"][0] + cols["c3"][1], cols["c4"][0], yt, "DAILY", accent=True)
    s += arrow(cols["c3"][0] + cols["c3"][1], cols["c4"][0], ym, "YEARLY", accent=True)
    s += arrow(cols["c3"][0] + cols["c3"][1], cols["c4"][0], yb, "PUBLIC", accent=True)
    # nodes
    s += box("c1", rows["top"], BH, "Manual stations", ["966 sites · 419 cities", "24-h sample, 2× a week"], "SITE")
    s += box("c1", rows["bot"], BH, "Continuous stations", ["CAAQMS · 558 sites", "reading every 15 min"], "SITE")
    s += box("c2", rows["top"], BH, "SPCB laboratories", ["weigh filters,", "analyse gases"], "LAB")
    s += box("c3", rows["top"], rows["bot"] + BH - rows["top"], "CPCB central database", ["compiles and checks", "all state data"], "HUB", focal=True)
    s += box("c4", rows["top"], BH, "Daily AQI bulletin", ["every city with CAAQMS"], "OUTPUT")
    s += box("c4", rows["mid"], BH, "NCAP tracking", ["131 non-attainment cities"], "OUTPUT")
    s += box("c4", rows["bot"], BH, "Open data portal", ["source of this project's", "7,136 city-days"], "OUTPUT")
    s += (f'  <text x="640" y="640" fill="{INK}" font-size="20" font-style="italic" font-family="{SERIF}" text-anchor="middle">'
          f'Twice-weekly manual sampling is systematic sampling in time, the design our analysis ranks first</text>\n')
    s += "</svg>\n"
    write(slug, "Data flow", "How CPCB air quality data flows", W, s)


if __name__ == "__main__":
    steps(); nested(); bars(); flow()
    print("written:", sorted(p.name for p in HERE.glob("*.html")))
