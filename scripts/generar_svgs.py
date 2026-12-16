"""Genera los SVG del README del perfil con el sistema visual del portfolio.

Uso: python scripts/generar_svgs.py <carpeta_portfolio2026> <carpeta_salida_assets>
"""
import base64
import io
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

PORTFOLIO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

# Paleta y tipografías del portfolio
BG, CARD, BORDER = "#0a192f", "#112240", "#233554"
TEXT, HEAD, ACCENT, SKY = "#8892b0", "#ccd6f6", "#64ffda", "#7dd3fc"
TINT = "rgba(100,255,218,0.1)"
SANS = "'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
HEADF = "'Space Grotesk','Segoe UI',Helvetica,Arial,sans-serif"
MONO = "'Fira Code',Consolas,'Courier New',monospace"
W = 1000

BASE_STYLE = f"""
  .sans{{font-family:{SANS}}} .head{{font-family:{HEADF};font-weight:700}} .mono{{font-family:{MONO}}}
  .fade{{opacity:0;animation:fadeUp .8s cubic-bezier(.2,.8,.2,1) forwards}}
  .pop{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .6s cubic-bezier(.3,1.4,.5,1) forwards}}
  @keyframes fadeUp{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:translateY(0)}}}}
  @keyframes pop{{from{{opacity:0;transform:scale(.6)}}to{{opacity:1;transform:scale(1)}}}}
  @keyframes blink{{50%{{opacity:0}}}}
  @media (prefers-reduced-motion: reduce){{.fade,.pop{{animation:none;opacity:1}}}}
"""


def svg(width, height, body, extra_style="", label=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
            f'<style>{BASE_STYLE}{extra_style}</style>{body}</svg>')


def card_bg(width, height, rx=16, fill=BG):
    return (f'<rect x="0.5" y="0.5" width="{width-1}" height="{height-1}" rx="{rx}" '
            f'fill="{fill}" stroke="{BORDER}"/>')


def delay(sec):
    return f'style="animation-delay:{sec:.2f}s"'


def img_b64(path, width, quality=78, gray=False):
    im = Image.open(path).convert("RGB")
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    if gray:
        im = im.convert("L").convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), h


# ---------- Texto con **negritas** y ajuste de línea ----------
def tokens(md):
    """Lista de palabras; cada palabra es una lista de (texto, negrita) para que la
    puntuación que sigue a una negrita quede pegada a ella sin espacio."""
    out, prev_space = [], True
    for i, part in enumerate(md.split("**")):
        bold = i % 2 == 1
        if not part:
            continue
        glue = not part[0].isspace() and not prev_space and bool(out)
        prev_space = part[-1].isspace()
        for k, w in enumerate(part.split()):
            if k == 0 and glue:
                out[-1].append((w, bold))
            else:
                out.append([(w, bold)])
    return out


def wrap(md, max_chars):
    lines, cur, n = [], [], 0
    for word in tokens(md):
        wl = sum(len(t) for t, _ in word)
        add = wl + (1 if cur else 0)
        if cur and n + add > max_chars:
            lines.append(cur)
            cur, n = [], 0
            add = wl
        cur.append(word)
        n += add
    if cur:
        lines.append(cur)
    return lines


def render_line(line, x, y, size, color=TEXT, anchor="start", cls="sans", extra=""):
    # Une segmentos contiguos con el mismo estilo; espacio solo entre palabras
    runs = []
    for wi, word in enumerate(line):
        for si, (t, b) in enumerate(word):
            t = (" " if wi and si == 0 else "") + t
            if runs and runs[-1][1] == b:
                runs[-1][0] += t
            else:
                runs.append([t, b])
    spans = []
    for t, b in runs:
        if b:
            spans.append(f'<tspan fill="{HEAD}" font-weight="600">{escape(t)}</tspan>')
        else:
            spans.append(f'<tspan>{escape(t)}</tspan>')
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" class="{cls}" '
            f'text-anchor="{anchor}" xml:space="preserve" {extra}>{"".join(spans)}</text>')


def paragraph(md, x, y, size, max_chars, lh, color=TEXT, anchor="start"):
    lines = wrap(md, max_chars)
    parts = [render_line(l, x, y + i * lh, size, color, anchor) for i, l in enumerate(lines)]
    return "".join(parts), len(lines) * lh


def chip_width(t, size=12):
    return len(t) * size * 0.62 + 22


def chips(items, x, y, max_w, size=12, start_delay=0.0, step=0.03):
    """Chips como en el portfolio (fondo turquesa translúcido). Devuelve (svg, alto)."""
    out, cx, cy, h = [], x, y, size + 14
    for i, t in enumerate(items):
        cw = chip_width(t, size)
        if cx + cw > x + max_w:
            cx, cy = x, cy + h + 8
        out.append(
            f'<g class="pop" {delay(start_delay + i*step)}>'
            f'<rect x="{cx:.1f}" y="{cy}" width="{cw:.1f}" height="{h}" rx="6" fill="{TINT}"/>'
            f'<text x="{cx + cw/2:.1f}" y="{cy + h/2 + size*0.36:.1f}" font-size="{size}" '
            f'font-weight="600" fill="{ACCENT}" text-anchor="middle" class="sans">{escape(t)}</text></g>')
        cx += cw + 8
    return "".join(out), (cy - y) + h


def section_title(num, title, y=46, x=40, width=W):
    tw = len(title) * 24 * 0.56
    line_x = x + 52 + tw + 22
    return (f'<g class="fade">'
            f'<text x="{x}" y="{y}" font-size="20" fill="{ACCENT}" class="mono">{num}</text>'
            f'<text x="{x + 52}" y="{y}" font-size="26" fill="{HEAD}" class="head">{escape(title)}</text>'
            f'<line x1="{line_x:.0f}" y1="{y-9}" x2="{min(line_x + 320, width - 40):.0f}" y2="{y-9}" stroke="{BORDER}"/>'
            f'</g>')


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")
    print(f"{name}: {len(content.encode()) / 1024:.1f} KB")


# =====================================================================
# 1. Encabezado
# =====================================================================
def header():
    H = 360
    import random
    rnd = random.Random(11)
    nodes = [(rnd.uniform(20, W - 20), rnd.uniform(20, H - 20)) for _ in range(34)]
    lines, packets = [], []
    for i, (x1, y1) in enumerate(nodes):
        for j in range(i + 1, len(nodes)):
            x2, y2 = nodes[j]
            d = ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
            if d < 150:
                op = (1 - d / 150) * 0.28
                lines.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{ACCENT}" stroke-opacity="{op:.2f}"/>')
                if len(packets) < 9 and d > 70:
                    dur = rnd.uniform(2.5, 4.5)
                    packets.append(
                        f'<circle r="2" fill="{ACCENT}"><animateMotion dur="{dur:.1f}s" repeatCount="indefinite" '
                        f'path="M{x1:.0f},{y1:.0f} L{x2:.0f},{y2:.0f}"/>'
                        f'<animate attributeName="opacity" values="0;1;1;0" dur="{dur:.1f}s" repeatCount="indefinite"/></circle>')
    dots = "".join(
        f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(1, 2.2):.1f}" fill="{ACCENT}" fill-opacity="0.7">'
        f'<animate attributeName="fill-opacity" values="0.25;0.8;0.25" dur="{rnd.uniform(3, 6):.1f}s" '
        f'begin="{rnd.uniform(0, 3):.1f}s" repeatCount="indefinite"/></circle>' for x, y in nodes)

    # Texto que se escribe (rota frases como en el portfolio)
    phrases = ["APIs REST en PHP", "Microservicios con NestJS", "PostgreSQL y MySQL",
               "Docker y GitHub Actions", "Análisis de causa raíz"]
    slot, total = 4.0, 4.0 * len(phrases)
    cw, tx, ty = 10.8, 86, 262
    typed = []
    for i, p in enumerate(phrases):
        full = len(p) * cw
        s = i * slot / total
        e_type = s + 1.3 / total
        e_hold = s + 3.4 / total
        e_del = s + 3.9 / total
        kt = f"0;{s:.4f};{e_type:.4f};{e_hold:.4f};{e_del:.4f};1"
        typed.append(
            f'<clipPath id="tp{i}"><rect x="{tx}" y="{ty-20}" height="28" width="0">'
            f'<animate attributeName="width" values="0;0;{full:.1f};{full:.1f};0;0" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/>'
            f'</rect></clipPath>'
            f'<text x="{tx}" y="{ty}" font-size="18" fill="{ACCENT}" class="mono" textLength="{full:.1f}" '
            f'clip-path="url(#tp{i})">{escape(p)}</text>'
            f'<rect y="{ty+5}" width="11" height="2" fill="{ACCENT}" opacity="0">'
            f'<animate attributeName="x" values="{tx};{tx};{tx+full:.1f};{tx+full:.1f};{tx};{tx}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;1;1;0" keyTimes="0;{s:.4f};{e_type:.4f};{e_hold:.4f};{e_del:.4f};{min(e_del+0.0001,1):.4f}" '
            f'dur="{total}s" repeatCount="indefinite" calcMode="discrete"/></rect>')
    # Ventana de terminal con una respuesta JSON (en lugar de una segunda foto:
    # GitHub ya muestra el avatar junto al README)
    k, sv, pn, nb = SKY, ACCENT, TEXT, "#f7c76b"
    json_lines = [
        [("{", pn)],
        [('  "rol"', k), (": ", pn), ('"Desarrollador Backend"', sv), (",", pn)],
        [('  "empresa"', k), (": ", pn), ('"Mántum Tecnología"', sv), (",", pn)],
        [('  "experiencia"', k), (": ", pn), ('"2,5 años"', sv), (",", pn)],
        [('  "stack"', k), (": [", pn), ('"PHP"', sv), (", ", pn), ('"NestJS"', sv), (", ", pn), ('"TS"', sv), ("],", pn)],
        [('  "datos"', k), (": [", pn), ('"PostgreSQL"', sv), (", ", pn), ('"MySQL"', sv), ("],", pn)],
        [('  "devops"', k), (": [", pn), ('"Docker"', sv), (", ", pn), ('"AWS"', sv), ("],", pn)],
        [('  "disponible"', k), (": ", pn), ("true", nb)],
        [("}", pn)],
    ]
    TX, TY, TW, TH = 600, 52, 362, 258
    term = [f'<g class="fade" {delay(0.6)}>'
            f'<rect x="{TX}" y="{TY}" width="{TW}" height="{TH}" rx="12" fill="{CARD}" fill-opacity="0.94" stroke="{BORDER}"/>'
            f'<path d="M{TX} {TY+12} a12 12 0 0 1 12 -12 h{TW-24} a12 12 0 0 1 12 12 v22 h-{TW} z" fill="{BG}" fill-opacity="0.7"/>'
            f'<line x1="{TX}" y1="{TY+34}" x2="{TX+TW}" y2="{TY+34}" stroke="{BORDER}"/>'
            + "".join(f'<circle cx="{TX+20+i*16}" cy="{TY+17}" r="5" fill="{c}"/>' for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]))
            + f'<text x="{TX+TW/2+12}" y="{TY+22}" font-size="12" fill="{TEXT}" class="mono" text-anchor="middle">GET /api/perfil</text>'
            f'<text x="{TX+TW-16}" y="{TY+22}" font-size="11.5" fill="{ACCENT}" class="mono" text-anchor="end">200 OK</text></g>']
    for i, segs in enumerate(json_lines):
        spans = "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in segs)
        term.append(f'<g class="fade" {delay(1.0 + i*0.14)}><text x="{TX+20}" y="{TY+62+i*22}" font-size="13" '
                    f'class="mono" xml:space="preserve">{spans}</text></g>')
    cur_y = TY + 62 + (len(json_lines) - 1) * 22
    term.append(f'<rect x="{TX+34}" y="{cur_y-11}" width="8" height="14" fill="{ACCENT}" '
                f'style="animation:blink 1s steps(1) infinite {1.0 + len(json_lines)*0.14:.2f}s"/>')
    body = f"""
    <defs>
      <radialGradient id="glow" cx="80%" cy="45%" r="55%">
        <stop offset="0" stop-color="{ACCENT}" stop-opacity="0.10"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>
      </radialGradient>
      <clipPath id="round"><rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18"/></clipPath>
      <linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{ACCENT}"/><stop offset="1" stop-color="{SKY}"/></linearGradient>
    </defs>
    {card_bg(W, H, 18)}
    <g clip-path="url(#round)">
      <rect width="{W}" height="{H}" fill="url(#glow)"/>
      <g>{''.join(lines)}</g>{dots}{''.join(packets)}
      <rect x="0" y="0" width="{W}" height="3" fill="url(#bar)"/>
    </g>
    <g class="fade" {delay(0.1)}><text x="60" y="92" font-size="18" fill="{ACCENT}" class="mono">Hola, soy</text></g>
    <g class="fade" {delay(0.3)}><text x="58" y="160" font-size="62" fill="{HEAD}" class="head">Yeison García</text></g>
    <g class="fade" {delay(0.5)}><text x="60" y="208" font-size="28" fill="{TEXT}" class="head">Desarrollador de Software Backend.</text></g>
    <g class="fade" {delay(0.7)}>
      <text x="60" y="{ty}" font-size="18" fill="{TEXT}" class="mono">&gt;</text>
      {''.join(typed)}
    </g>
    <g class="fade" {delay(0.9)}>
      <text x="60" y="314" font-size="15" fill="{TEXT}" class="sans">
        <tspan fill="{ACCENT}">●</tspan> Programador Backend en <tspan fill="{HEAD}" font-weight="600">Mántum Tecnología</tspan>
        <tspan dx="10" fill="{BORDER}">|</tspan><tspan dx="10">Medellín, Colombia</tspan>
      </text>
    </g>
    {''.join(term)}
    """
    write("header.svg", svg(W, H, body, label="Yeison García, Desarrollador de Software Backend. Programador Backend en Mántum Tecnología, Medellín, Colombia."))


# =====================================================================
# 2. Sobre mí + cifras
# =====================================================================
def about():
    paras = [
        "Soy desarrollador backend con **2 años y medio** trabajando en PHP sobre **Mántum CMMS**, "
        "un Sistema de Gestión de Mantenimiento Computarizado en producción. Llevo funcionalidades "
        "del requerimiento del cliente a producción, construyo **APIs REST** sobre **PostgreSQL** y "
        "**MySQL**, y corrijo fallas críticas del core con análisis de causa raíz.",
        "Fuera del trabajo construyo **BeautySpot**, un SaaS con 8 microservicios en **NestJS**, y "
        "sigo formándome en nube (AWS, Terraform, GitHub Actions) mientras termino Ingeniería de "
        "Software en UNIMINUTO.",
    ]
    y, parts = 100, []
    for i, p in enumerate(paras):
        s, h = paragraph(p, 40, y, 15.5, 66, 25)
        parts.append(f'<g class="fade" {delay(0.15 + i*0.15)}>{s}</g>')
        y += h + 14
    rec, rh = paragraph('Reconocido internamente como **"Solucionador Efectivo"** y por **"Compromiso Institucional"**.', 58, y + 2, 15.5, 62, 25)
    parts.append(f'<g class="fade" {delay(0.45)}><rect x="40" y="{y-16}" width="2" height="{rh+4}" fill="{ACCENT}"/>{rec}</g>')
    left_h = y + rh

    facts = [("2,5", "años de backend PHP en producción"), ("8", "microservicios en NestJS"),
             ("235", "rutas API REST"), ("2.900+", "pruebas unitarias con Jest")]
    fx, fy, fw, fh, gap = 620, 82, 160, 118, 16
    for i, (v, l) in enumerate(facts):
        x = fx + (i % 2) * (fw + gap)
        yy = fy + (i // 2) * (fh + gap)
        lab, _ = paragraph(l, x + 18, yy + 82, 12.5, 22, 17)
        parts.append(
            f'<g class="fade" {delay(0.3 + i*0.12)}>'
            f'<rect x="{x}" y="{yy}" width="{fw}" height="{fh}" rx="12" fill="{CARD}" stroke="{BORDER}"/>'
            f'<text x="{x+18}" y="{yy+56}" font-size="36" fill="{ACCENT}" class="head">{v}</text>{lab}</g>')
    H = max(left_h, fy + 2 * fh + gap) + 40
    body = card_bg(W, H) + section_title("01.", "Sobre mí") + "".join(parts)
    write("about.svg", svg(W, H, body, label="Sobre mí: desarrollador backend con 2 años y medio en PHP sobre Mántum CMMS."))


# =====================================================================
# Timeline genérica (experiencia y formación)
# =====================================================================
def timeline(name, num, title, items, label):
    parts, y, lx = [], 96, 52
    for i, it in enumerate(items):
        d = 0.2 + i * 0.2
        g = [f'<circle cx="{lx}" cy="{y-5}" r="6" fill="{ACCENT}" stroke="{BG}" stroke-width="4"/>',
             f'<text x="{lx+30}" y="{y}" font-size="14" fill="{ACCENT}" class="mono">{escape(it["date"])}</text>']
        y += 30
        g.append(f'<text x="{lx+30}" y="{y}" font-size="20" fill="{HEAD}" class="head">{escape(it["title"])}</text>')
        y += 24
        g.append(f'<text x="{lx+30}" y="{y}" font-size="14.5" fill="{TEXT}" font-style="italic" class="sans">{escape(it["org"])}</text>')
        y += 10
        for b in it.get("bullets", []):
            y += 24
            s, h = paragraph(b, lx + 52, y, 14.5, 104, 22)
            g.append(f'<text x="{lx+30}" y="{y}" font-size="14" fill="{ACCENT}" class="sans">▹</text>{s}')
            y += h - 22
        if it.get("chips"):
            y += 16
            c, ch = chips(it["chips"], lx + 30, y, 860, start_delay=d + 0.3)
            g.append(c)
            y += ch - 6
        parts.append(f'<g class="fade" {delay(d)}>{"".join(g)}</g>')
        y += 50
    end = y - 50
    H = end + 36
    line_len = end - 91
    style = (f".tl{{stroke-dasharray:{line_len};stroke-dashoffset:{line_len};animation:draw 2.2s ease forwards .2s}}"
             f"@keyframes draw{{to{{stroke-dashoffset:0}}}}"
             f"@media (prefers-reduced-motion: reduce){{.tl{{animation:none;stroke-dashoffset:0}}}}")
    body = (card_bg(W, H) + section_title(num, title) +
            f'<line x1="{lx}" y1="91" x2="{lx}" y2="{end}" stroke="{BORDER}" stroke-width="2"/>'
            f'<line class="tl" x1="{lx}" y1="91" x2="{lx}" y2="{end}" stroke="{ACCENT}" stroke-width="2"/>'
            + "".join(parts))
    write(name, svg(W, H, body, style, label))


def experience():
    timeline("experience.svg", "02.", "Experiencia", [
        {"date": "Jun 2024 – Actual", "title": "Programador Backend", "org": "Mántum Tecnología S.A.S. · Medellín",
         "bullets": [
             "Desarrollo funcionalidades backend en PHP para Mántum CMMS, del requerimiento del cliente a producción.",
             "Construyo y mantengo APIs REST y lógica de negocio sobre PostgreSQL y MySQL, probadas con Postman.",
             "Diagnostico incidentes de nivel 2 y 3 y corrijo bugs críticos del core con logs, SQL y análisis de causa raíz.",
             "Ejecuto pruebas de calidad (QA) y documento los cambios en sprints de Scrum con Azure DevOps y Jira."],
         "chips": ["PHP", "PostgreSQL", "MySQL", "Postman", "Azure DevOps", "Jira", "Scrum"]},
        {"date": "Mar 2023 – Jun 2024", "title": "Administrador Nocturno", "org": "Mercantil El Tesoro S.A.S. (Oro Express) · Medellín"},
        {"date": "Ago 2022 – Ene 2023", "title": "Analista de Soporte de Escritorio (Practicante IT)", "org": "Teleperformance S.A.S. · Medellín",
         "bullets": ["Automaticé informes con Excel avanzado y resolví tickets e incidentes de hardware y software como POC de IT."]},
    ], "Experiencia: Programador Backend en Mántum Tecnología (2024 – actual); Administrador Nocturno en Oro Express (2023 – 2024); Practicante IT en Teleperformance (2022 – 2023).")


def education():
    timeline("education.svg", "04.", "Formación", [
        {"date": "En curso · Grado esperado 2027", "title": "Ingeniería de Software", "org": "UNIMINUTO (virtual)"},
        {"date": "Ago 2024", "title": "Tecnólogo en Análisis y Desarrollo de Sistemas de Información", "org": "SENA"},
        {"date": "Dic 2020", "title": "Técnico en Programación de Software", "org": "SENA"},
    ], "Formación: Ingeniería de Software en UNIMINUTO (en curso), Tecnólogo ADSI en SENA (2024), Técnico en Programación de Software en SENA (2020).")


# =====================================================================
# 3. Proyectos
# =====================================================================
def title_only(name, num, title):
    H = 70
    write(name, svg(W, H, card_bg(W, H) + section_title(num, title, y=44), label=f"{num} {title}"))


def featured():
    shot, sh = img_b64(PORTFOLIO / "assets/img/projects/beautyspot-dashboard.webp", 900, 76)
    iw = 470
    ih = round(iw * sh / 900)
    H = 430
    ix, iy = 32, (H - ih) // 2
    tx = ix + iw + 36
    parts = [f'<g class="fade" {delay(0.1)}>'
             f'<clipPath id="shot"><rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="10"/></clipPath>'
             f'<image href="{shot}" x="{ix}" y="{iy}" width="{iw}" height="{ih}" clip-path="url(#shot)"/>'
             f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="10" fill="url(#sheen)" stroke="{BORDER}"/></g>']
    y = 62
    parts.append(f'<g class="fade" {delay(0.2)}><text x="{tx}" y="{y}" font-size="13.5" fill="{ACCENT}" class="head">Proyecto destacado · Abr 2026 – Actual</text>'
                 f'<text x="{tx}" y="{y+40}" font-size="32" fill="{HEAD}" class="head">BeautySpot</text>'
                 f'<text x="{tx}" y="{y+68}" font-size="15" fill="{HEAD}" class="sans">SaaS multi-tenant para negocios de belleza</text></g>')
    y += 104
    bullets = ["**8 microservicios** en NestJS y TypeScript con **235 rutas** API REST tras un API Gateway con JWT.",
               "**7 bases PostgreSQL** con TypeORM, eventos en RabbitMQ (Transactional Outbox) y Redis.",
               "Frontend con Next.js, React y TailwindCSS; Docker Compose y Turborepo.",
               "Más de **2.900 pruebas** unitarias en Jest y CI en GitHub Actions."]
    for i, b in enumerate(bullets):
        s, h = paragraph(b, tx + 20, y, 13.5, 56, 20)
        parts.append(f'<g class="fade" {delay(0.3 + i*0.1)}><text x="{tx}" y="{y}" font-size="13" fill="{ACCENT}" class="sans">▹</text>{s}</g>')
        y += h + 6
    c, ch = chips(["NestJS", "TypeScript", "PostgreSQL", "RabbitMQ", "Redis", "Next.js", "Docker"], tx, y + 4, W - tx - 30, 11.5, 0.7)
    parts.append(c)
    y += ch + 30
    parts.append(f'<g class="fade" {delay(1.0)}><text x="{tx}" y="{y}" font-size="15" fill="{ACCENT}" class="head">Ver repositorio →</text></g>')
    defs = (f'<defs><linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{ACCENT}" stop-opacity="0.12"/><stop offset=".5" stop-color="{ACCENT}" stop-opacity="0"/></linearGradient></defs>')
    write("project-beautyspot.svg", svg(W, H, defs + card_bg(W, H) + "".join(parts),
          label="BeautySpot: SaaS multi-tenant con 8 microservicios en NestJS, 235 rutas API REST y más de 2.900 pruebas."))


def small_project(name, img, title, desc, tech, d0):
    PW = 320
    shot, sh = img_b64(PORTFOLIO / f"assets/img/projects/{img}", 640, 74)
    ih = 186
    parts = [f'<clipPath id="c"><rect x="0.5" y="0.5" width="{PW-1}" height="{ih}" rx="14"/></clipPath>',
             f'<image href="{shot}" x="0" y="0" width="{PW}" height="{round(PW*sh/640)}" preserveAspectRatio="xMidYMin slice" clip-path="url(#c)"/>',
             f'<rect x="0" y="{ih-14}" width="{PW}" height="14" fill="{CARD}"/>',
             f'<line x1="0" y1="{ih}" x2="{PW}" y2="{ih}" stroke="{BORDER}"/>']
    y = ih + 40
    parts.append(f'<text x="22" y="{y}" font-size="20" fill="{HEAD}" class="head">{escape(title)}</text>')
    s, h = paragraph(desc, 22, y + 28, 13, 40, 19)
    parts.append(s)
    c, ch = chips(tech, 22, y + 28 + h + 2, PW - 44, 11, d0 + 0.3)
    H = y + 28 + h + ch + 26
    body = (f'<rect x="0.5" y="0.5" width="{PW-1}" height="{H-1}" rx="14" fill="{CARD}" stroke="{BORDER}"/>'
            f'<g class="fade" {delay(d0)}>{"".join(parts)}</g>{c}'
            f'<text x="{PW-22}" y="{y}" font-size="16" fill="{ACCENT}" text-anchor="end" class="sans">↗</text>')
    write(name, svg(PW, H, body, label=f"{title}: {desc}"))
    return H


def projects():
    title_only("title-projects.svg", "03.", "Proyectos")
    featured()
    small_project("project-burguer.svg", "burguer-home.webp", "Burguer",
                  "Pedidos en línea para una cadena de comidas rápidas, con sitio público y panel administrativo.",
                  ["Laravel", "PHP", "MySQL", "Bootstrap"], 0.1)
    small_project("project-ventas.svg", "ventas-dashboard.webp", "Sistema de Ventas",
                  "Registro de ventas, clientes e inventario, con facturación graficada y alertas de stock.",
                  ["PHP (POO)", "MySQL", "Chart.js"], 0.2)
    small_project("project-abm.svg", "abm-clientes.webp", "ABM Clientes",
                  "Gestión de clientes con búsqueda en vivo, carga de fotografía y persistencia en JSON.",
                  ["PHP", "JSON", "Bootstrap"], 0.3)


# =====================================================================
# 5. Certificaciones
# =====================================================================
ICONS = {
    "cloud": '<path d="M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z"/>',
    "server": '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "pulse": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "db": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
}


def certifications():
    certs = [
        ("cloud", "Bootcamp de Nube – Infraestructura (intermedio)", "Estud-IA – EAFIT", "En curso", True),
        ("server", "Cloud Computing con AWS, Terraform, Docker y GitHub Actions", "Platzi", "Nov – Dic 2026", False),
        ("shield", "Bootcamp de Ciberseguridad", "Talento Tech", "Jul 2026", False),
        ("code", "Desarrollo Backend", "Fundación Carlos Slim", "May 2026", False),
        ("pulse", "Diplomado en Análisis de Datos con Python", "Comfama / Cesde", "Nov 2025", False),
        ("db", "Administrador de Bases de Datos", "Fundación Carlos Slim", "Jul 2024", False),
        ("layers", "Bootcamp de Programación Full Stack", "DepcSuite", "Jun 2024", False),
    ]
    cols, gap, x0, y0 = 3, 18, 40, 84
    cw = (W - 2 * x0 - (cols - 1) * gap) / cols
    ch = 168
    parts = []
    for i, (ic, t, org, date, ongoing) in enumerate(certs):
        row = i // cols
        in_row = min(cols, len(certs) - row * cols)
        offset = (cols - in_row) * (cw + gap) / 2
        x = x0 + offset + (i % cols) * (cw + gap)
        y = y0 + row * (ch + gap)
        cx = x + cw / 2
        title_svg, th = paragraph(t, cx, y + 86, 14.5, 32, 20, HEAD, "middle")
        title_svg = title_svg.replace(f'fill="{HEAD}"', f'fill="{HEAD}" font-weight="600"', )
        dash = ' stroke-dasharray="6 5"' if ongoing else ""
        badge = ""
        meta = f"{org} · {date}" if not ongoing else org
        if ongoing:
            badge = (f'<rect x="{cx-36}" y="{y+ch-34}" width="72" height="20" rx="10" fill="{TINT}"/>'
                     f'<text x="{cx}" y="{y+ch-20}" font-size="11" fill="{ACCENT}" text-anchor="middle" class="sans">En curso</text>')
        parts.append(
            f'<g class="fade" {delay(0.1 + i*0.08)}>'
            f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="12" fill="{CARD}" stroke="{BORDER}"{dash}/>'
            f'<g transform="translate({cx-17:.1f},{y+22}) scale(1.42)" fill="none" stroke="{ACCENT}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[ic]}</g>'
            f'{title_svg}'
            f'<text x="{cx:.1f}" y="{y + 86 + th + 4}" font-size="12.5" fill="{TEXT}" text-anchor="middle" class="sans">{escape(meta)}</text>'
            f'{badge}</g>')
    rows = (len(certs) + cols - 1) // cols
    H = y0 + rows * ch + (rows - 1) * gap + 36
    body = card_bg(W, H) + section_title("05.", "Cursos y certificaciones") + "".join(parts)
    write("certifications.svg", svg(W, H, body, label="Cursos y certificaciones: Estud-IA EAFIT, Platzi, Talento Tech, Fundación Carlos Slim, Comfama Cesde y DepcSuite."))


# =====================================================================
# 6. Stack
# =====================================================================
def stack():
    groups = [
        ("Lenguajes", ["PHP", "TypeScript", "JavaScript", "SQL", "Java", "Python", "HTML5", "CSS3"]),
        ("Frameworks", ["NestJS", "Next.js", "React", "Node.js", "Laravel", "TypeORM", "TailwindCSS"]),
        ("Backend y datos", ["API REST", "Microservicios", "API Gateway", "JWT", "RabbitMQ", "Redis", "PostgreSQL", "MySQL"]),
        ("Nube y DevOps", ["AWS", "Terraform", "Docker", "Docker Compose", "GitHub Actions"]),
        ("IA aplicada", ["Agentes de IA", "MCP", "Skills para agentes", "Claude Code"]),
        ("Calidad y herramientas", ["Jest", "QA", "Git", "Postman", "Azure DevOps", "Jira", "Linux", "Scrum"]),
    ]
    gap, x0, y0 = 18, 40, 84
    gw = (W - 2 * x0 - gap) / 2
    parts, heights = [], []
    # alto por fila = máximo de las dos tarjetas
    rendered = []
    for i, (t, items) in enumerate(groups):
        c, ch = chips(items, 0, 0, gw - 40, 12, 0.3 + i * 0.1, 0.025)
        rendered.append((t, items, ch))
    y = y0
    for r in range(0, len(groups), 2):
        row_h = max(rendered[r][2], rendered[r + 1][2]) + 66
        for k in range(2):
            t, items, _ = rendered[r + k]
            x = x0 + k * (gw + gap)
            c, _ = chips(items, x + 20, y + 46, gw - 40, 12, 0.3 + (r + k) * 0.1, 0.025)
            parts.append(f'<g class="fade" {delay(0.1 + (r+k)*0.1)}>'
                         f'<rect x="{x:.1f}" y="{y}" width="{gw:.1f}" height="{row_h}" rx="12" fill="{CARD}" stroke="{BORDER}"/>'
                         f'<text x="{x+20:.1f}" y="{y+30}" font-size="16" fill="{HEAD}" class="head">{escape(t)}</text></g>{c}')
        y += row_h + gap
    parts.append(f'<g class="fade" {delay(0.9)}><text x="40" y="{y+16}" font-size="14.5" fill="{TEXT}" class="sans">'
                 f'Idiomas: <tspan fill="{HEAD}" font-weight="600">Español</tspan> nativo · '
                 f'<tspan fill="{HEAD}" font-weight="600">Inglés</tspan> B2 (intermedio alto)</text></g>')
    H = y + 44
    body = card_bg(W, H) + section_title("06.", "Stack") + "".join(parts)
    write("stack.svg", svg(W, H, body, label="Stack: PHP, TypeScript, NestJS, Next.js, React, Laravel, PostgreSQL, MySQL, Redis, RabbitMQ, AWS, Terraform, Docker, GitHub Actions, Jest. Inglés B2."))


# =====================================================================
# 7. Contacto y botones
# =====================================================================
def contact():
    H = 250
    body = (card_bg(W, H) + section_title("08.", "¿Qué sigue?") +
            f'<g class="fade" {delay(0.2)}><text x="{W/2}" y="128" font-size="48" fill="{HEAD}" class="head" text-anchor="middle">Ponte en contacto</text></g>'
            f'<g class="fade" {delay(0.35)}><text x="{W/2}" y="172" font-size="15.5" fill="{TEXT}" class="sans" text-anchor="middle">'
            f'Si tienes una oportunidad o un proyecto en el que pueda aportar desde el backend,</text>'
            f'<text x="{W/2}" y="197" font-size="15.5" fill="{TEXT}" class="sans" text-anchor="middle">escríbeme y te respondo lo antes posible.</text></g>')
    write("contact.svg", svg(W, H, body, label="Ponte en contacto"))


BTN_ICONS = {
    "globe": '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "linkedin": '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/>',
    "mail": '<path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "github": '<path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22"/>',
}


def button(name, text, icon, primary=False):
    w = round(len(text) * 8.6 + 74)
    h = 46
    if primary:
        bg = (f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{ACCENT}"/>'
              f'<stop offset="1" stop-color="#45d6b5"/></linearGradient></defs>'
              f'<rect width="{w}" height="{h}" rx="8" fill="url(#g)"/>')
        fg = BG
    else:
        bg = f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{BG}" stroke="{ACCENT}"/>'
        fg = ACCENT
    body = (bg + f'<g transform="translate(20,{h/2-9}) scale(0.75)" fill="none" stroke="{fg}" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-linejoin="round">{BTN_ICONS[icon]}</g>'
            f'<text x="{w/2 + 14}" y="{h/2 + 5.5}" font-size="15" font-weight="700" fill="{fg}" class="head" text-anchor="middle">{escape(text)}</text>')
    write(name, svg(w, h, body, label=text))


def divider():
    H = 24
    body = (f'<defs><linearGradient id="d" x1="0" x2="1"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{ACCENT}" stop-opacity=".6"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></linearGradient></defs>'
            f'<rect x="0" y="{H/2-0.5}" width="{W}" height="1" fill="url(#d)"/>')
    write("divider.svg", svg(W, H, body, label=""))


header()
about()
experience()
projects()
education()
certifications()
stack()
contact()
button("btn-portfolio.svg", "Ver portfolio", "globe", primary=True)
button("btn-linkedin.svg", "LinkedIn", "linkedin")
button("btn-email.svg", "Email", "mail")
button("btn-whatsapp.svg", "WhatsApp", "phone")
title_only("title-stats.svg", "07.", "Actividad en GitHub")
