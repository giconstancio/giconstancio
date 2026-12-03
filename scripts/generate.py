"""Gera os SVGs do perfil (banner, cards de projeto e estatísticas).

Banner e cards são estáticos; as estatísticas usam dados públicos do GitHub
e são refeitas todo dia pela Action em .github/workflows/update-card.yml.
"""
import base64
import json
import os
import random
import re
import urllib.request
from datetime import date
from xml.sax.saxutils import escape

USER = "giconstancio"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")

# ======================= conteúdo editável =======================
NAME = "GIOVANA CONSTANCIO"
SUBTITLE = "ENGENHARIA DE SOFTWARE @ UNISENAI"
FOCUS = [("</>", "Desenvolvimento Web"), ("◆", "Full-Stack"), ("▲", "IA Aplicada"), ("■", "Dados")]
LANGS = ["JS", "TS", "Java", "Python", "SQL", "HTML"]

PROJECTS = [
    dict(slug="cinetrack", repo="Frontend-project", title="CineTrack",
         kind="TYPESCRIPT · ANGULAR APP", art="browser",
         desc=["Lista interativa de filmes com", "autenticação, filtros e rotas."],
         tags=["ANGULAR", "TS", "TAILWIND"]),
    dict(slug="jornada", repo="Jornada-Project2.0", title="Projeto Jornada",
         kind="JAVA · API REST", art="server",
         desc=["API de gestão de demandas com", "autenticação JWT e PostgreSQL."],
         tags=["SPRING", "POSTGRES", "JWT"]),
    dict(slug="jogo-da-velha", repo="JogoDaVelhaTCP", title="Jogo da Velha TCP",
         kind="JAVASCRIPT · NODE.JS", art="tictactoe",
         desc=["Jogo em rede cliente-servidor", "com sockets TCP e protocolo JSON."],
         tags=["NODE", "TCP", "SOCKETS"]),
    dict(slug="aps-ia", repo="IA-Aplicada-APS02", title="IA Aplicada · APS 2",
         kind="PYTHON · OTIMIZAÇÃO", art="astar",
         desc=["Busca A*, programação linear e", "simulação aplicadas a uma obra."],
         tags=["A*", "PULP", "SIMPY"]),
]
# ================================================================

P = dict(bg="#0d0717", sky1="#3b1d63", sky2="#1a0d2e", frame="#a78bfa", frame2="#6d28d9",
         text="#f3e8ff", muted="#a99bc4", dim="#6b5b8a", accent="#c084fc", pink="#f0abfc",
         chip="#1c1030", bld1="#24123d", bld2="#1a0d2e", win="#fcd34d", winp="#e9a8ff")


def font_face():
    css = []
    for fam, f in (("Pix", "Silkscreen.ttf"), ("PixB", "Silkscreen-Bold.ttf")):
        with open(os.path.join(HERE, "fonts", f), "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode()
        css.append(f"@font-face{{font-family:'{fam}';src:url(data:font/ttf;base64,{b64}) format('truetype');}}")
    return "".join(css)


FONTS = font_face()
SANS = "'Segoe UI','Helvetica Neue',Arial,sans-serif"


def sprite(rows, x0, y0, s, colors, cls=""):
    """Desenha arte em pixel: cada caractere é um pixel; '.' é transparente."""
    out = []
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            c = row[i]
            if c == "." or c not in colors:
                i += 1
                continue
            k = i
            while k < len(row) and row[k] == c:
                k += 1
            out.append(f'<rect x="{x0 + i*s}" y="{y0 + j*s}" width="{(k-i)*s}" height="{s}" fill="{colors[c]}"{cls}/>')
            i = k
    return "".join(out)


MOON = [
    "....aaaa....",
    "..aaaaaaaa..",
    ".aaabbaaaaa.",
    ".aabbbaaaca.",
    "aaabbaaaaaaa",
    "aaaaaaacaaaa",
    "aaaaaaccaaaa",
    "aacaaaaaaaba",
    ".aaaaaabbaa.",
    ".aaaaaaaaaa.",
    "..aaaaaaaa..",
    "....aaaa....",
]
MOON_C = {"a": "#f5e8ff", "b": "#d8c3f5", "c": "#e6d3fa"}
CLOUD = [
    "....cccc.........",
    "..cccccccc..ccc..",
    "ccccccccccccccccc",
]


def stars(rng, w, h, n, y0=0):
    out = []
    for i in range(n):
        x, y = rng.randrange(4, w - 4), rng.randrange(y0 + 4, y0 + h)
        s = rng.choice([2, 2, 2, 3, 4])
        out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="#fff" class="tw" style="animation-delay:{rng.random()*4:.2f}s"/>')
    return "".join(out)


def skyline(rng, x0, x1, base, hmin, hmax, px, color, lit=0.25):
    out, x = [], x0
    while x < x1:
        bw = rng.randrange(4, 9) * px
        bh = rng.randrange(hmin, hmax) // px * px
        top = base - bh
        out.append(f'<rect x="{x}" y="{top}" width="{bw}" height="{bh}" fill="{color}"/>')
        if rng.random() < .3:  # antena
            out.append(f'<rect x="{x + bw//2 - px//2}" y="{top - 3*px}" width="{px}" height="{3*px}" fill="{color}"/>')
        for wy in range(top + 2 * px, base - 2 * px, 3 * px):
            for wx in range(x + px, x + bw - px, 2 * px):
                if rng.random() < lit:
                    col = P["win"] if rng.random() < .55 else P["winp"]
                    cls = ' class="fl"' if rng.random() < .25 else ""
                    out.append(f'<rect x="{wx}" y="{wy}" width="{px}" height="{px}" fill="{col}" opacity=".85"{cls} style="animation-delay:{rng.random()*6:.1f}s"/>')
        x += bw + rng.choice([0, px, 2 * px])
    return "".join(out)


STYLE = f"""<style>{FONTS}
.pix{{font-family:'Pix',monospace}} .pixb{{font-family:'PixB',monospace}} .sans{{font-family:{SANS}}}
.tw{{animation:tw 3.5s steps(2) infinite}} .fl{{animation:fl 5s steps(1) infinite}}
.blink{{animation:bl 1s steps(1) infinite}} .float{{animation:fx 6s ease-in-out infinite}}
@keyframes tw{{0%,100%{{opacity:.25}}50%{{opacity:1}}}}
@keyframes fl{{0%,100%{{opacity:.85}}40%{{opacity:.15}}}}
@keyframes bl{{50%{{opacity:0}}}}
@keyframes fx{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-4px)}}}}
</style>"""


def pixel_frame(x, y, w, h, s=3):
    """Moldura dupla com cantos 'mordidos', estilo pixel."""
    f, f2 = P["frame"], P["frame2"]
    o = [f'<rect x="{x+s}" y="{y}" width="{w-2*s}" height="{s}" fill="{f}"/>',
         f'<rect x="{x+s}" y="{y+h-s}" width="{w-2*s}" height="{s}" fill="{f}"/>',
         f'<rect x="{x}" y="{y+s}" width="{s}" height="{h-2*s}" fill="{f}"/>',
         f'<rect x="{x+w-s}" y="{y+s}" width="{s}" height="{h-2*s}" fill="{f}"/>',
         f'<rect x="{x+2*s}" y="{y+2*s}" width="{w-4*s}" height="{h-4*s}" fill="none" stroke="{f2}" stroke-width="{s/2}"/>']
    for cx, cy in ((x+2*s, y+2*s), (x+w-3*s, y+2*s), (x+2*s, y+h-3*s), (x+w-3*s, y+h-3*s)):
        o.append(f'<rect x="{cx}" y="{cy}" width="{s}" height="{s}" fill="{f}"/>')
    return "".join(o)


def chip(x, y, label, w=None, h=22, fill=None, stroke=None, color=None, cls="pix", size=10, icon=None):
    w = w or (len(label) * size * 0.78 + 22 + (16 if icon else 0))
    o = f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" fill="{fill or P["chip"]}" stroke="{stroke or P["frame2"]}" stroke-width="2"/>'
    tx = x + w / 2 + (8 if icon else 0)
    if icon:
        o += f'<text x="{x+14}" y="{y+h/2+4}" class="sans" font-size="11" font-weight="700" fill="{P["accent"]}" text-anchor="middle">{escape(icon)}</text>'
    o += f'<text x="{tx:.0f}" y="{y+h/2+size*0.38:.1f}" class="{cls}" font-size="{size}" fill="{color or P["text"]}" text-anchor="middle">{escape(label)}</text>'
    return o, w


# --------------------------------------------------------------- banner
def banner():
    W, H = 900, 300
    rng = random.Random(7)
    o = [f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{P["sky2"]}"/>'
         f'<stop offset=".7" stop-color="{P["sky1"]}"/><stop offset="1" stop-color="#4c1d7a"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>',
         f'<rect x="8" y="8" width="{W-16}" height="{H-16}" fill="url(#sky)"/>',
         stars(rng, W, 170, 55, 10),
         f'<g class="float">{sprite(MOON, 760, 26, 7, MOON_C)}</g>',
         f'<g opacity=".35">{sprite(CLOUD, 610, 34, 6, {"c": "#c4b5fd"})}{sprite(CLOUD, 36, 30, 5, {"c": "#c4b5fd"})}</g>',
         skyline(random.Random(3), 10, W - 10, 286, 40, 95, 5, "#2b1548", .18),
         skyline(random.Random(11), 10, W - 10, 286, 20, 60, 5, "#170a29", .28),
         f'<rect x="8" y="286" width="{W-16}" height="6" fill="#120821"/>',
         pixel_frame(0, 0, W, H, 4)]

    o.append(f'<text x="{W/2 - 248}" y="70" class="pix" font-size="12" fill="{P["muted"]}">&gt; hello_world();<tspan class="blink" fill="{P["pink"]}">_</tspan></text>')
    # nome com sombra pixel
    for dx, dy, col in ((4, 4, "#4c1d95"), (2, 2, "#7c3aed"), (0, 0, P["text"])):
        o.append(f'<text x="{W/2+dx}" y="{112+dy}" class="pixb" font-size="40" fill="{col}" text-anchor="middle">{escape(NAME)}</text>')
    o.append(f'<rect x="{W/2-330}" y="131" width="90" height="2" fill="{P["frame2"]}"/><rect x="{W/2+240}" y="131" width="90" height="2" fill="{P["frame2"]}"/>')
    o.append(f'<text x="{W/2}" y="135" class="pix" font-size="11" letter-spacing="4" fill="{P["accent"]}" text-anchor="middle">{escape(SUBTITLE)}</text>')

    # caixa de foco
    items, widths = [], []
    for icon, label in FOCUS:
        s, w = chip(0, 0, label, icon=icon)
        widths.append(w)
    total = sum(widths) + 14 * (len(FOCUS) - 1) + 28
    bx = (W - total) / 2
    o.append(f'<rect x="{bx}" y="152" width="{total:.0f}" height="38" fill="#150b26" stroke="{P["frame"]}" stroke-width="2"/>')
    x = bx + 14
    for (icon, label), w in zip(FOCUS, widths):
        s, _ = chip(x, 160, label, icon=icon, fill="none", stroke="none")
        o.append(s)
        x += w + 14
        if x < bx + total - 20:
            o.append(f'<rect x="{x-8}" y="164" width="2" height="14" fill="{P["frame2"]}"/>')
    # linguagens
    ws = [len(l) * 8 + 22 for l in LANGS]
    x = (W - (sum(ws) + 8 * (len(LANGS) - 1))) / 2
    for l, w in zip(LANGS, ws):
        s, _ = chip(x, 202, l, w=w, h=20, fill="#120821", stroke="#7c3aed", size=9)
        o.append(s)
        x += w + 8
    return svg(W, H, "".join(o), f"{NAME} — {SUBTITLE}")


# --------------------------------------------------------------- arte dos cards
def art_browser(cx, cy):
    rows = ["FFFFFFFFFFFFFFFFFF",
            "FrFyFgFFFFFFFFFFFF",
            "FFFFFFFFFFFFFFFFFF",
            "Fddddddddddddddddd",
            "FddddddPddddddddd",
            "FddddddPPdddddddd",
            "FddddddPPPddddddd",
            "FddddddPPPPdddddd",
            "FddddddPPPddddddd",
            "FddddddPPdddddddd",
            "FddddddPddddddddd",
            "Fdsssssssssssssdd",
            "FFFFFFFFFFFFFFFFFF"]
    rows = [r.ljust(17, "d")[:17] + "F" for r in rows]
    rows[0] = rows[2] = rows[-1] = "F" * 18
    rows[1] = "FrFyFgFFFFFFFFFFFF"
    c = {"F": "#c4b5fd", "d": "#1d1033", "P": "#f0abfc", "r": "#fb7185", "y": "#fcd34d", "g": "#86efac", "s": "#6d28d9"}
    return sprite(rows, cx - 9 * 6, cy - 6.5 * 6, 6, c)


def art_server(cx, cy):
    unit = lambda a, b: ["FFFFFFFFFFFFFF", f"Fdssssdddd{a}d{b}F", "FFFFFFFFFFFFFF", ".............."]
    rows = unit("g", "y") + unit("g", "g") + unit("r", "g")[:3] + ["......FF......", "...FFFFFFFF..."]
    c = {"s": "#6d28d9", "F": "#c4b5fd", "d": "#1d1033", "g": "#86efac", "y": "#fcd34d", "r": "#fb7185"}
    return sprite(rows, cx - 7 * 6, cy - 7.5 * 6, 6, c)


def art_tictactoe(cx, cy):
    X = ["X...X", ".X.X.", "..X..", ".X.X.", "X...X"]
    O = [".OOO.", "O...O", "O...O", "O...O", ".OOO."]
    E = ["....."] * 5
    board = [[X, O, E], [E, X, O], [O, E, X]]
    pad = "." * 7
    rows = []
    for bi, brow in enumerate(board):
        rows.append("FF".join([pad] * 3))
        for k in range(5):
            rows.append("FF".join("." + cell[k] + "." for cell in brow))
        rows.append("FF".join([pad] * 3))
        if bi < 2:
            rows += ["F" * 25] * 2
    c = {"F": "#c4b5fd", "X": "#f0abfc", "O": "#67e8f9"}
    return sprite(rows, cx - 12.5 * 4, cy - 12.5 * 4, 4, c)


def art_astar(cx, cy):
    grid = ["S.#....",
            "*.#.##.",
            "*...#..",
            "**#.#.G",
            ".**#.**",
            "..****."]
    t, g = 16, 4
    x0 = cx - (7 * (t + g) - g) / 2
    y0 = cy - (6 * (t + g) - g) / 2
    col = {".": "#1d1033", "#": "#3b2160", "*": "#f0abfc", "S": "#86efac", "G": "#fcd34d"}
    o = []
    for j, row in enumerate(grid):
        for i, ch in enumerate(row):
            cls = ' class="tw"' if ch == "*" else ""
            delay = f' style="animation-delay:{(i + j) * .25:.2f}s"' if ch == "*" else ""
            o.append(f'<rect x="{x0 + i*(t+g)}" y="{y0 + j*(t+g)}" width="{t}" height="{t}" fill="{col[ch]}" '
                     f'stroke="#6d28d9" stroke-width="1"{cls}{delay}/>')
    # caminho até G
    o.append(f'<rect x="{x0 + 6*(t+g)}" y="{y0 + 4*(t+g)}" width="{t}" height="{t}" fill="#f0abfc" stroke="#6d28d9"/>')
    return "".join(o)


ARTS = dict(browser=art_browser, server=art_server, tictactoe=art_tictactoe, astar=art_astar)


def project_card(i, p):
    W, H = 420, 470
    rng = random.Random(100 + i)
    o = [f'<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{P["sky2"]}"/>'
         f'<stop offset="1" stop-color="{P["sky1"]}"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>',
         f'<rect x="10" y="10" width="{W-20}" height="230" fill="url(#sk)"/>',
         stars(rng, W - 20, 150, 22, 10),
         f'<g class="float" style="animation-delay:{i}s">{sprite(MOON, W - 80, 24, 4, MOON_C)}</g>',
         skyline(random.Random(200 + i), 10, W - 10, 240, 25, 70, 4, "#2b1548", .2),
         skyline(random.Random(300 + i), 10, W - 10, 240, 12, 40, 4, "#170a29", .3),
         f'<rect x="10" y="236" width="{W-20}" height="4" fill="#120821"/>',
         ARTS[p["art"]](W / 2, 128),
         pixel_frame(0, 0, W, H, 3)]
    s, _ = chip(24, 24, f"PROJECT / {i+1:02d}", h=20, fill="#150b26", stroke=P["frame"], size=9, color=P["muted"])
    o.append(s)
    o.append(f'<rect x="10" y="240" width="{W-20}" height="2" fill="{P["frame2"]}"/>')
    o.append(f'<text x="26" y="282" class="sans" font-size="21" font-weight="700" fill="{P["text"]}">{escape(p["title"])}</text>')
    o.append(f'<text x="26" y="304" class="pix" font-size="10" fill="{P["accent"]}">{escape(p["kind"])}</text>')
    for k, line in enumerate(p["desc"]):
        o.append(f'<text x="26" y="{334 + k*19}" class="sans" font-size="14" fill="{P["muted"]}">{escape(line)}</text>')
    x = 26
    for t in p["tags"]:
        s, w = chip(x, 370, t, h=20, size=9, fill="#120821", stroke="#7c3aed", color=P["text"])
        o.append(s)
        x += w + 8
    o.append(f'<rect x="26" y="414" width="170" height="32" fill="#7c3aed"/><rect x="26" y="442" width="170" height="4" fill="#4c1d95"/>')
    o.append(f'<text x="111" y="434" class="pixb" font-size="11" fill="#fff" text-anchor="middle">VER REPOSITÓRIO ↗</text>')
    for k, ic in enumerate(("&lt;/&gt;", "↗")):
        bx = W - 92 + k * 40
        o.append(f'<rect x="{bx}" y="414" width="32" height="32" fill="#150b26" stroke="{P["frame"]}" stroke-width="2"/>'
                 f'<text x="{bx+16}" y="435" class="sans" font-size="12" font-weight="700" fill="{P["text"]}" text-anchor="middle">{ic}</text>')
    return svg(W, H, "".join(o), p["title"])


# --------------------------------------------------------------- estatísticas
LANG_COLORS = {"Python": "#60a5fa", "Java": "#fb923c", "JavaScript": "#fcd34d", "TypeScript": "#38bdf8",
               "HTML": "#fb7185", "CSS": "#c084fc", "SQL": "#f0abfc", "Shell": "#86efac"}
LANG_ALIASES = {"Jupyter Notebook": "Python"}


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-card-generator"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read().decode("utf-8")
    return data if raw else json.loads(data)


def fetch():
    user = get(f"https://api.github.com/users/{USER}")
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100") if not r["fork"]]
    weights = {}
    for r in repos:
        if r["name"] == USER:
            continue
        langs = get(r["languages_url"])
        total = sum(langs.values()) or 1
        for lang, b in langs.items():  # cada repo pesa igual
            lang = LANG_ALIASES.get(lang, lang)
            weights[lang] = weights.get(lang, 0) + b / total
    wsum = sum(weights.values()) or 1
    langs = sorted(((l, w / wsum) for l, w in weights.items()), key=lambda x: -x[1])
    try:
        commits = get(f"https://api.github.com/search/commits?q=author:{USER}&per_page=1")["total_count"]
    except Exception:
        commits = 0
    html = get(f"https://github.com/users/{USER}/contributions", raw=True)
    days = {}
    for m in re.finditer(r'<td[^>]*data-date="([\d-]+)"[^>]*id="([^"]+)"[^>]*data-level="(\d)"', html):
        days[m.group(2)] = [m.group(1), int(m.group(3)), 0]
    for m in re.finditer(r'for="([^"]+)"[^>]*>(\d+) contributions? on', html):
        if m.group(1) in days:
            days[m.group(1)][2] = int(m.group(2))
    cal = sorted(days.values())
    return dict(stars=sum(r["stargazers_count"] for r in repos), forks=sum(r["forks_count"] for r in repos),
                repos=user["public_repos"], commits=commits, langs=langs, cal=cal,
                total=sum(d[2] for d in cal))


def stats(d):
    W, H = 900, 400
    rng = random.Random(42)
    o = [f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>',
         f'<rect x="8" y="8" width="{W-16}" height="{H-16}" fill="#120a20"/>',
         stars(rng, W, H - 30, 26, 10), pixel_frame(0, 0, W, H, 4)]
    o.append(f'<text x="40" y="52" class="pixb" font-size="14" fill="{P["text"]}">&gt; github.stats()</text>')
    o.append(f'<text x="{W-40}" y="52" class="pix" font-size="10" fill="{P["dim"]}" text-anchor="end">atualizado em {date.today():%d/%m/%Y}</text>')
    items = [(d["repos"], "REPOS"), (d["commits"], "COMMITS"), (d["stars"], "STARS"), (d["total"], "CONTRIB. / ANO")]
    bw = (W - 80 - 3 * 16) / 4
    for k, (v, label) in enumerate(items):
        x = 40 + k * (bw + 16)
        o.append(f'<rect x="{x}" y="72" width="{bw:.0f}" height="74" fill="#1a0d2e" stroke="{P["frame2"]}" stroke-width="2"/>')
        o.append(f'<text x="{x+bw/2:.0f}" y="113" class="pixb" font-size="28" fill="{P["text"]}" text-anchor="middle">{v}</text>')
        o.append(f'<text x="{x+bw/2:.0f}" y="134" class="pix" font-size="9" fill="{P["accent"]}" text-anchor="middle">{label}</text>')
    # linguagens: barra em blocos
    o.append(f'<text x="40" y="180" class="pix" font-size="10" fill="{P["accent"]}">STACK</text>')
    blocks, x = 60, 40
    bs = (W - 80) / blocks
    filled = []
    for lang, p in d["langs"]:
        filled += [lang] * round(p * blocks)
    filled = (filled + [filled[-1]] * blocks)[:blocks] if filled else []
    for k, lang in enumerate(filled):
        o.append(f'<rect x="{40 + k*bs:.1f}" y="190" width="{bs-2:.1f}" height="14" fill="{LANG_COLORS.get(lang, "#8b7fa8")}"/>')
    shown = [lp for lp in d["langs"] if lp[1] >= 0.01][:6]
    for k, (lang, p) in enumerate(shown):
        lx = 40 + k * 140
        o.append(f'<rect x="{lx}" y="218" width="10" height="10" fill="{LANG_COLORS.get(lang, "#8b7fa8")}"/>')
        o.append(f'<text x="{lx+16}" y="228" class="pix" font-size="10" fill="{P["text"]}">{escape(lang)} <tspan fill="{P["dim"]}">{p*100:.0f}%</tspan></text>')
    # atividade
    o.append(f'<text x="40" y="266" class="pix" font-size="10" fill="{P["accent"]}">ACTIVITY</text>')
    levels = ["#1d1033", "#4c1d95", "#7c3aed", "#c084fc", "#f5e8ff"]
    cal = d["cal"]
    if cal:
        off = (date.fromisoformat(cal[0][0]).weekday() + 1) % 7
        weeks = (len(cal) + off + 6) // 7
        cs = 10
        gx = (W - weeks * (cs + 3) + 3) / 2
        for k, (ds, lvl, cnt) in enumerate(cal):
            n = k + off
            cls = ' class="tw"' if lvl >= 3 else ""
            o.append(f'<rect x="{gx + (n//7)*(cs+3):.1f}" y="{278 + (n%7)*(cs+3)}" width="{cs}" height="{cs}" fill="{levels[lvl]}"{cls}>'
                     f'<title>{ds}: {cnt}</title></rect>')
    return svg(W, H, "".join(o), "Estatísticas do GitHub")


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'shape-rendering="crispEdges" role="img" aria-label="{escape(label)}">{STYLE}{body}</svg>\n')


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print("ok ->", name)


if __name__ == "__main__":
    write("banner.svg", banner())
    for i, p in enumerate(PROJECTS):
        write(f"project-{p['slug']}.svg", project_card(i, p))
    write("stats.svg", stats(fetch()))
