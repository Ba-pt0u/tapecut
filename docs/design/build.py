"""Builds the review mock-ups (static HTML) of the redesign. Not part of the application."""
from pathlib import Path

HERE = Path(__file__).parent

# --- logo concepts -----------------------------------------------------------
INK, BLUE, AMBER, RED = "#16203A", "#2440D8", "#FFB000", "#E5484D"


def reel(x, y, r, c):
    spokes = "".join(f'<rect x="{x-1.6}" y="{y-r+1}" width="3.2" height="{r*.55}" rx="1.4" fill="{c}" transform="rotate({a} {x} {y})"/>' for a in (0, 120, 240))
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{c}" stroke-width="3.2"/>{spokes}'


def logo_a(size, bg=BLUE, fg="#fff"):  # cassette cut by a diagonal splice
    return f'''<svg width="{size}" height="{size}" viewBox="0 0 64 64" role="img" aria-label="tapecut">
<defs><mask id="m{size}a"><rect width="64" height="64" fill="#fff"/><path d="M39.5 4 L24.5 60" stroke="#000" stroke-width="6.5"/></mask></defs>
<rect width="64" height="64" rx="14" fill="{bg}"/><g mask="url(#m{size}a)"><rect x="7" y="14" width="50" height="36" rx="4.5" fill="{fg}"/>
<rect x="12" y="19.5" width="40" height="16" rx="8" fill="{bg}"/><circle cx="20" cy="27.5" r="5" fill="{fg}"/><circle cx="44" cy="27.5" r="5" fill="{fg}"/>
<path d="M16.5 46 L20.5 40 H43.5 L47.5 46 Z" fill="{bg}"/></g>
<path d="M39 8 L25 56" stroke="{AMBER}" stroke-width="3.5" stroke-linecap="round"/></svg>'''


def logo_b(size):  # a film strip split in two dated halves
    # fewer, larger perforations when small, or they turn into noise
    small = size <= 32
    xs, w, h = ((11, 18), 4, 5) if small else ((9, 16, 23), 3.5, 4)
    holes = lambda dx: "".join(f'<rect x="{x+dx}" y="{y}" width="{w}" height="{h}" rx="1" fill="{INK}"/>' for x in xs for y in (20, 44 - h))
    return f'''<svg width="{size}" height="{size}" viewBox="0 0 64 64" role="img" aria-label="tapecut">
<rect width="64" height="64" rx="14" fill="{INK}"/>
<path d="M7 17 H33 L25 47 H7z" fill="{AMBER}"/><path d="M39 17 H57 V47 H31z" fill="#fff"/>{holes(0)}{holes(31 if small else 28)}</svg>'''


def logo_c(size):  # two reels, the tape between them cut
    return f'''<svg width="{size}" height="{size}" viewBox="0 0 64 64" role="img" aria-label="tapecut">
<rect width="64" height="64" rx="32" fill="#fff" stroke="{INK}" stroke-width="2"/>{reel(19,28,10,INK)}{reel(45,28,10,INK)}
<path d="M19 45 H28 M36 45 H45" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/><path d="M35 37 L29 53" stroke="{RED}" stroke-width="3.6" stroke-linecap="round"/></svg>'''


LOGO = logo_b

CSS = f"""
@font-face {{ font-family: Fig; src: url(fonts/figtree-latin-400-normal.woff2); font-weight: 400 500; }}
@font-face {{ font-family: Fig; src: url(fonts/figtree-latin-600-normal.woff2); font-weight: 600 700; }}
@font-face {{ font-family: Fig; src: url(fonts/figtree-latin-800-normal.woff2); font-weight: 800; }}
@font-face {{ font-family: Osd; src: url(fonts/vt323-latin-400-normal.woff2); }}
* {{ box-sizing: border-box; margin: 0; }}
:root {{ --ink: {INK}; --blue: {BLUE}; --amber: {AMBER}; --red: {RED}; --paper: #F3F5FA; --card: #fff; --line: #DCE1EE; --muted: #5A6482; }}
body {{ font: 15px/1.45 Fig, system-ui, sans-serif; background: var(--paper); color: var(--ink); width: 1440px; height: 900px; overflow: hidden; }}
.dark header svg, div[style*="#0F1730"] svg {{ outline: 1px solid #3A4775; border-radius: 16px; }}
.dark header svg {{ border-radius: 7px; }}
.dark {{ --ink: #EEF1FA; --paper: #0F1730; --card: #18213F; --line: #2A355C; --muted: #9AA5C7; --blue: #5B74FF; }}
header {{ height: 60px; display: flex; align-items: center; gap: 14px; padding: 0 24px; background: var(--card); border-bottom: 1px solid var(--line); }}
.word {{ font-weight: 800; font-size: 20px; letter-spacing: -.02em; }}
.grow {{ flex: 1; }}
.btn {{ font: 600 14px Fig; border: 1px solid var(--line); background: var(--card); color: var(--ink); border-radius: 8px; padding: 8px 14px; white-space: nowrap; }}
.btn.primary {{ background: var(--blue); border-color: var(--blue); color: #fff; }}
.btn.quiet {{ border-color: transparent; background: none; color: var(--muted); }}
.date {{ font: 22px/1 Osd; color: var(--amber); background: var(--strip, #16203A); padding: 2px 7px 1px; border-radius: 3px; letter-spacing: .04em; }}
.muted {{ color: var(--muted); }}
h1 {{ font-size: 28px; letter-spacing: -.02em; }}
h2 {{ font-size: 18px; letter-spacing: -.01em; }}
.strip {{ display: flex; gap: 3px; background: #16203A; padding: 5px; border-radius: 6px; }}
.clip {{ position: relative; height: 64px; background-size: auto 100%; background-repeat: repeat-x; border-radius: 2px; }}
.clip span {{ position: absolute; left: 5px; bottom: 4px; font: 19px/1 Osd; color: var(--amber); background: #16203Ad9; padding: 1px 5px 0; border-radius: 2px; }}
.clip.blank {{ background: repeating-linear-gradient(135deg, #2b3554 0 8px, #222b47 8px 16px); }}
.field {{ display: block; font-weight: 600; font-size: 13px; margin-top: 12px; }}
.input {{ display: block; width: 100%; margin-top: 4px; font: 400 15px Fig; padding: 9px 11px; border-radius: 8px; border: 1px solid var(--line); background: var(--paper); color: var(--ink); }}
"""


def page(name, body, cls=""):
    HERE.joinpath(f"{name}.html").write_text(
        f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body class="{cls}">{body}</body>', encoding="utf-8")


def header(right="", crumb=""):
    crumb = f'<span class="muted">/</span><b>{crumb}</b>' if crumb else ""
    return f'<header>{LOGO(32)}<span class="word">tapecut</span>{crumb}<span class="grow"></span>{right}</header>'


def strip(clips):
    return '<div class="strip">' + "".join(
        f'<div class="clip {"blank" if img is None else ""}" style="flex:{w};{f"background-image:url(img/{img}.jpg)" if img else ""}">{f"<span>{d}</span>" if d else ""}</div>'
        for w, img, d in clips) + "</div>"


# --- 1. logo -------------------------------------------------------------------
sizes = "".join(f'<div style="text-align:center">{logo_b(n)}<p class="muted">{n} px</p></div>' for n in (256, 128, 64, 32, 16))


def panel(bg, fg, extra=""):
    return f'<div style="background:{bg};color:{fg};border-radius:14px;padding:36px;display:flex;gap:18px;align-items:center;{extra}">{logo_b(72)}<span class="word" style="font-size:54px">tapecut</span></div>'


page("1-logo", f'<div style="padding:56px 64px"><h1>Logo retenu : Pellicule</h1><p class="muted">Une bande partagée en deux moments, dont un daté.</p><div style="display:flex;gap:56px;align-items:flex-end;margin:48px 0">{sizes}</div><div style="display:grid;grid-template-columns:1fr 1fr;gap:24px">{panel("#fff", INK, "border:1px solid var(--line)")}{panel("#0F1730", "#fff", "box-shadow:inset 0 0 0 1px #2A355C")}</div></div>')

# --- 2. first run --------------------------------------------------------------
page("2-premier-lancement", header('<button class="btn quiet">Réglages</button>') + f'''
<main style="max-width:720px;margin:70px auto 0">
<h1 style="font-size:40px">Retrouvez chaque journée filmée sur vos cassettes.</h1>
<p class="muted" style="font-size:18px;margin-top:10px">tapecut lit la date incrustée par le caméscope et découpe vos numérisations jour par jour. Les originaux ne sont jamais modifiés.</p>
<div style="margin:30px 0">{strip([(3, "f1", "14.07.1998"), (4, "f4", "02.08.1998"), (2, "f7", "25.12.1999")])}</div>
<div style="background:var(--card);border:1px solid var(--line);border-radius:14px;padding:8px 22px 22px">
<span class="field">Où sont vos cassettes numérisées ?</span><div style="display:flex;gap:10px"><span class="input muted">Aucun dossier choisi</span><button class="btn" style="margin-top:4px">Choisir…</button></div>
<span class="field">Où écrire les clips ?</span><div style="display:flex;gap:10px"><span class="input">Vidéos / Souvenirs</span><button class="btn" style="margin-top:4px">Changer…</button></div>
<div style="margin-top:20px;display:flex;justify-content:flex-end"><button class="btn primary">Voir mes cassettes</button></div></div></main>''')


# --- 3. library ----------------------------------------------------------------
def tape(name, info, clips, action, primary=False, extra=""):
    cls = "btn primary" if primary else "btn"
    return f'''<article style="background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px;display:grid;grid-template-columns:230px 1fr 170px;gap:20px;align-items:center">
<div><h2>{name}</h2><p class="muted">{info}</p></div><div>{strip(clips)}{extra}</div><div style="text-align:right"><button class="{cls}">{action}</button></div></article>'''


progress = '<div style="display:flex;gap:10px;align-items:center;margin-top:8px"><div style="flex:1;height:6px;background:var(--line);border-radius:3px"><div style="width:62%;height:6px;background:var(--blue);border-radius:3px"></div></div><span class="muted">Lecture des dates, environ 6 min</span></div>'
page("3-cassettes", header('<button class="btn">Analyser les dossiers</button><button class="btn quiet">Réglages</button>') + f'''
<main style="max-width:1240px;margin:26px auto 0">
<div style="display:flex;align-items:center;gap:8px"><h1>5 cassettes</h1><span class="grow"></span><button class="btn primary">Toutes</button><button class="btn">À traiter (3)</button><button class="btn">Exportées (1)</button></div>
<div style="display:flex;flex-direction:column;gap:12px;margin-top:18px">
{tape("Été 1998", "1 h 02, 3 journées, à vérifier", [(3, "f0", "14.07.98"), (4, "f4", "02.08.98"), (2, "f6", "25.12.99")], "Vérifier et exporter", True)}
{tape("Cassette 2", "58 min, analyse en cours", [(5, "f3", "02.08.98"), (3, None, "")], "Ouvrir", extra=progress)}
{tape("Cassette 3", "1 h 29, pas encore analysée", [(1, None, "")], "Détecter les dates")}
{tape("Cassette 4", "44 min, en attente après la cassette 2", [(1, None, "")], "Retirer de la file")}
{tape("Noël 1999", "31 min, 4 clips exportés", [(2, "f6", "24.12.99"), (3, "f7", "25.12.99"), (1, "f5", "26.12.99"), (2, "f2", "01.01.00")], "Ouvrir le dossier")}
</div></main>''')


# --- 4. editor -----------------------------------------------------------------
def row(img, date, title, times, selected=False, flag=""):
    edge = "var(--blue)" if selected else "transparent"
    form = '''<div style="grid-column:1/-1"><span class="field">Titre<span class="input">Goûter au jardin</span></span><span class="field">Lieu<span class="input muted">Ajouter un lieu</span></span>
<div style="display:flex;gap:8px;margin-top:14px"><span class="field" style="flex:1;margin:0">Date<span class="input">1998-08-02</span></span><button class="btn" style="align-self:flex-end">Fusionner</button><button class="btn" style="align-self:flex-end">Ignorer</button></div></div>''' if selected else ""
    return f'''<li style="list-style:none;display:grid;grid-template-columns:96px 1fr;gap:12px;background:var(--card);border:2px solid {edge};border-radius:10px;padding:8px">
<img src="img/{img}.jpg" style="width:96px;border-radius:4px"><div><span class="date">{date}</span><p style="font-weight:600;margin-top:4px">{title}</p><p class="muted">{times} {flag}</p></div>{form}</li>'''


def editor(overlay=""):
    return header('<span class="muted">Enregistré</span><button class="btn quiet">↶ Annuler</button><button class="btn primary">Exporter 3 clips</button>', "Été 1998") + f'''
<main style="display:grid;grid-template-columns:1fr 400px;grid-template-rows:1fr auto;height:840px">
<section style="display:flex;flex-direction:column;align-items:center;padding:18px 24px 0;min-height:0">
<div style="width:827px;height:620px;background:url(img/f4.jpg) center/cover;border-radius:10px"></div>
<div style="display:flex;gap:10px;align-items:center;margin-top:12px;width:827px"><button class="btn">−5 s</button><button class="btn primary" style="width:74px">▶</button><button class="btn">+5 s</button><span style="font:24px Osd">0:21:14 / 1:02:09</span><span class="grow"></span><button class="btn">✂ Couper ici</button></div></section>
<aside style="border-left:1px solid var(--line);padding:16px;overflow:hidden"><h2 style="margin-bottom:10px">3 journées</h2><ul style="padding:0;display:flex;flex-direction:column;gap:10px">
{row("f0", "14.07.1998", "À la plage", "0:00 – 19:40")}{row("f4", "02.08.1998", "Goûter au jardin", "19:40 – 47:05", True)}{row("f6", "25.12.1999", "Noël", "47:05 – 1:02:09")}</ul></aside>
<footer style="grid-column:1/-1;padding:0 24px 16px;position:relative">{strip([(19.7, "f0", "14.07.98"), (27.4, "f4", "02.08.98"), (15, "f6", "25.12.99")])}
<div style="position:absolute;left:33%;top:-6px;bottom:10px;width:3px;background:var(--red)"></div></footer></main>''' + overlay


page("4-editeur", editor(), "dark")

# --- 5. calibration ------------------------------------------------------------
page("5-calibration", header('<button class="btn quiet">Annuler</button>', "Été 1998") + '''
<main style="display:grid;grid-template-columns:1fr 390px;gap:32px;padding:26px 40px">
<div><div style="position:relative;width:920px;height:690px;overflow:hidden;background:url(img/f4.jpg) center/cover;border-radius:10px">
<div style="position:absolute;left:520px;top:548px;width:308px;height:66px;border:3px solid var(--amber);border-radius:4px;box-shadow:0 0 0 2000px #0F173066"></div></div>
<div style="display:flex;gap:10px;margin-top:14px;align-items:center"><button class="btn">Image précédente</button><button class="btn">Image suivante</button><span class="muted">Choisissez une image où la date se lit bien.</span></div></div>
<aside><h1>Montrez la date à tapecut</h1><p class="muted" style="margin-top:8px">Une seule fois par caméscope.</p>
<ol style="margin:22px 0;padding-left:20px;line-height:2"><li class="muted">Choisir une image ✓</li><li class="muted">Encadrer la date ✓</li><li><b>Recopier la date affichée</b></li></ol>
<div style="height:84px;border-radius:8px;background:url(img/f4.jpg) -741px -766px/1280px auto;border:1px solid var(--line)"></div>
<span class="field">Date affichée<span class="input">02 / 08 / 1998</span></span><span class="field">Nom du caméscope<span class="input">Caméscope familial</span></span>
<button class="btn primary" style="margin-top:22px;width:100%;padding:12px">Valider et détecter les dates</button></aside></main>''')

# --- 6. export -------------------------------------------------------------------
files = "".join(f'<li style="display:flex;justify-content:space-between;padding:8px 0;border-top:1px solid var(--line)"><span>{n}</span><span class="muted">{d}</span></li>' for n, d in [
    ("1998-07-14 À la plage.mp4", "19 min"), ("1998-08-02 Goûter au jardin.mp4", "27 min"), ("1999-12-25 Noël.mp4", "15 min")])
page("6-export", editor(f'''<div style="position:fixed;inset:0;background:#060B1Ccc;display:flex;align-items:center;justify-content:center">
<div style="width:560px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:26px"><h1>Exporter 3 clips</h1>
<p class="muted" style="margin:6px 0 14px">Dans Vidéos / Souvenirs, en H.264 compatible partout.</p><ul style="padding:0;list-style:none">{files}</ul>
<div style="display:flex;justify-content:flex-end;gap:10px;margin-top:18px"><button class="btn quiet">Changer les réglages</button><button class="btn">Fermer</button><button class="btn primary">Exporter 3 clips</button></div></div></div>'''), "dark")
