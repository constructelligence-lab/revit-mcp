#!/usr/bin/env python3
"""Regenerates the diagrams in assets/ (light and dark SVG). Run from anywhere: python3 scripts/make_graphics.py
No dependencies. Diagrams that show data read it from this repository, so they cannot drift."""
# ── svg kit: a small, dependency-free set of helpers for clean, Apple-style diagrams ─────────────────────────
# Light and dark themes, system font stack, soft cards, Apple system colours. Every graphic is generated, so it
# can be reproduced and, where it shows data, regenerated from that data.
from __future__ import annotations

import html
from pathlib import Path

SANS = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", Inter, Helvetica, Arial, sans-serif'
MONO = 'ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace'

THEMES = {
    "light": dict(
        bg0="#fbfbfd", bg1="#f2f2f7", card="#ffffff", edge="#e5e5ea", text="#1d1d1f", sub="#6e6e73", faint="#aeaeb2",
        track="#e8e8ed", shadow=0.07, chip="#f5f5f7",
        blue="#007aff", green="#34c759", orange="#ff9500", pink="#ff2d55", purple="#af52de", teal="#30b0c7",
        indigo="#5856d6", yellow="#d4a000", red="#ff3b30", mint="#00a99d", cyan="#32ade6", brown="#a2845e",
        ink=dict(blue="#0062cc", green="#248a3d", orange="#b25000", pink="#d30f45", purple="#8944ab", teal="#00809a",
                 indigo="#4a48c0", yellow="#8a6500", red="#d70015", mint="#007a72", cyan="#0071a4", brown="#7f6a4d", faint="#6e6e73"),
    ),
    "dark": dict(
        bg0="#1c1c1e", bg1="#000000", card="#2c2c2e", edge="#3a3a3c", text="#f5f5f7", sub="#a1a1a6", faint="#636366",
        track="#3a3a3c", shadow=0.5, chip="#38383a",
        blue="#0a84ff", green="#30d158", orange="#ff9f0a", pink="#ff375f", purple="#bf5af2", teal="#40c8e0",
        indigo="#5e5ce6", yellow="#ffd60a", red="#ff453a", mint="#63e6e2", cyan="#64d2ff", brown="#ac8e68",
        ink=dict(blue="#0a84ff", green="#30d158", orange="#ff9f0a", pink="#ff375f", purple="#bf5af2", teal="#40c8e0",
                 indigo="#7d7aff", yellow="#ffd60a", red="#ff453a", mint="#63e6e2", cyan="#64d2ff", brown="#ac8e68", faint="#a1a1a6"),
    ),
}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def wrap(text: str, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    return lines


def text_width(s: str, size: float, mono: bool = False, weight: int = 400) -> float:
    k = 0.60 if mono else (0.56 if weight < 600 else 0.585)
    return len(s) * size * k


class Canvas:
    def __init__(self, w: int, h: int, theme: str, title: str, desc: str, radius: int = 28):
        self.w, self.h, self.t, self.name = w, h, THEMES[theme], theme
        self.title, self.desc, self.radius = title, desc, radius
        self.parts: list[str] = []
        self.defs: list[str] = []

    # primitives ---------------------------------------------------------------------------------------------
    def add(self, s: str):
        self.parts.append(s)

    def text(self, x, y, s, size=16, weight=400, fill=None, anchor="start", mono=False, opacity=None, spacing=None):
        fill = fill or self.t["text"]
        fam = MONO if mono else SANS
        extra = (f' opacity="{opacity}"' if opacity is not None else "") + (f' letter-spacing="{spacing}"' if spacing is not None else "")
        self.add(f'<text x="{x}" y="{y}" font-family=\'{fam}\' font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{esc(s)}</text>')

    def lines(self, x, y, rows: list[str], size=15, weight=400, fill=None, anchor="start", lh=1.35, mono=False):
        for i, row in enumerate(rows):
            self.text(x, y + i * size * lh, row, size, weight, fill, anchor, mono)

    def rect(self, x, y, w, h, r=16, fill=None, stroke=None, sw=1, shadow=False, opacity=None):
        fill = fill or self.t["card"]
        attrs = f'fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{sw}"' if stroke else "") + (f' opacity="{opacity}"' if opacity is not None else "") + (' filter="url(#sh)"' if shadow else "")
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {attrs}/>')

    def card(self, x, y, w, h, r=20, fill=None):
        # Default cards: soft vertical fill and a gradient hairline (lit top edge in dark mode).
        self.rect(x, y, w, h, r, fill=fill or "url(#cf)", stroke="url(#ce)", shadow=True)

    def dot(self, cx, cy, r, color):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>')

    def pill(self, x, y, label, color=None, size=13, weight=600, mono=False, pad=12, h=None, fill=None, anchor="start", text_fill=None):
        w = text_width(label, size, mono, weight) + pad * 2
        h = h or size + 14
        x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
        color = color or self.t["sub"]
        self.rect(x0, y, w, h, r=h / 2, fill=fill or self.t["chip"])
        self.text(x0 + w / 2, y + h / 2 + size * 0.35, label, size, weight, text_fill or color, "middle", mono)
        return w

    def badge(self, x, y, label, color, size=12):
        w = text_width(label, size, False, 700) + 18
        self.rect(x, y, w, size + 10, r=(size + 10) / 2, fill=color, opacity=0.14)
        self.text(x + w / 2, y + (size + 10) / 2 + size * 0.35, label, size, 700, color, "middle")
        return w

    def arrow(self, x1, y1, x2, y2, color=None, sw=2, head=7):
        color = color or self.t["faint"]
        import math
        a = math.atan2(y2 - y1, x2 - x1)
        bx, by = x2 - math.cos(a) * 1.5, y2 - math.sin(a) * 1.5
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{bx}" y2="{by}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>')
        p1 = (x2 - head * math.cos(a - 0.5), y2 - head * math.sin(a - 0.5))
        p2 = (x2 - head * math.cos(a + 0.5), y2 - head * math.sin(a + 0.5))
        self.add(f'<path d="M{p1[0]:.1f} {p1[1]:.1f} L{x2} {y2} L{p2[0]:.1f} {p2[1]:.1f}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')

    def elbow(self, x1, y1, x2, y2, color=None, sw=2):
        """Right, then up/down, then right into the target, with rounded corners."""
        color = color or self.t["faint"]
        mid = (x1 + x2) / 2
        r = min(10, abs(y2 - y1) / 2)
        sgn = 1 if y2 > y1 else -1
        d = f"M{x1} {y1} H{mid - r} Q{mid} {y1} {mid} {y1 + sgn * r} V{y2 - sgn * r} Q{mid} {y2} {mid + r} {y2} H{x2 - 2}"
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>')
        self.add(f'<path d="M{x2 - 7} {y2 - 4} L{x2} {y2} L{x2 - 7} {y2 + 4}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')

    # output -------------------------------------------------------------------------------------------------
    def svg(self) -> str:
        t, dark = self.t, self.name == "dark"
        # kit v2: layered shadow, gradient card fill and hairline, faint two-colour glow behind everything.
        a1, a2 = (0.55, 0.6) if dark else (0.075, 0.06)
        glow = (0.2, 0.12) if dark else (0.07, 0.05)
        card_top, card_bot = (("#323234", "#28282a") if dark else ("#ffffff", "#fcfcfd"))
        edge_top, edge_bot = (("#5a5a5e", "#323234") if dark else ("#e3e3e8", "#d6d6dc"))
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
            f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["bg0"]}"/><stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>'
            f'<radialGradient id="g1" cx="0.12" cy="0" r="0.75"><stop offset="0" stop-color="{t["blue"]}" stop-opacity="{glow[0]}"/><stop offset="1" stop-color="{t["blue"]}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="g2" cx="0.95" cy="0.05" r="0.6"><stop offset="0" stop-color="{t["purple"]}" stop-opacity="{glow[1]}"/><stop offset="1" stop-color="{t["purple"]}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="cf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{card_top}"/><stop offset="1" stop-color="{card_bot}"/></linearGradient>'
            f'<linearGradient id="ce" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{edge_top}"/><stop offset="1" stop-color="{edge_bot}"/></linearGradient>'
            f'<filter id="sh" x="-10%" y="-12%" width="120%" height="140%">'
            f'<feGaussianBlur in="SourceAlpha" stdDeviation="14" result="b1"/><feOffset in="b1" dy="10" result="o1"/>'
            f'<feComponentTransfer in="o1" result="s1"><feFuncA type="linear" slope="{a1}"/></feComponentTransfer>'
            f'<feGaussianBlur in="SourceAlpha" stdDeviation="1" result="b2"/><feOffset in="b2" dy="1" result="o2"/>'
            f'<feComponentTransfer in="o2" result="s2"><feFuncA type="linear" slope="{a2}"/></feComponentTransfer>'
            f'<feMerge><feMergeNode in="s1"/><feMergeNode in="s2"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            + "".join(self.defs)
            + "</defs>"
            f'<rect width="{self.w}" height="{self.h}" rx="{self.radius}" fill="url(#bg)"/>'
            f'<rect width="{self.w}" height="{self.h}" rx="{self.radius}" fill="url(#g1)"/>'
            f'<rect width="{self.w}" height="{self.h}" rx="{self.radius}" fill="url(#g2)"/>'
            f'<rect x=".5" y=".5" width="{self.w - 1}" height="{self.h - 1}" rx="{self.radius}" fill="none" stroke="{t["edge"]}"/>'
        )
        return head + "".join(self.parts) + "</svg>\n"


def header(c: Canvas, title: str, subtitle: str, x=56, y=82, size=40):
    # Display type: tight tracking on the title, as Apple sets large headlines.
    c.text(x, y, title, size, 700, c.t["text"], spacing=round(-size * 0.022, 2))
    c.text(x, y + 34, subtitle, 18, 400, c.t["sub"], spacing=-0.1)


def build(out: Path, name: str, make, *args):
    """make(theme) -> Canvas. Writes <name>-light.svg and <name>-dark.svg."""
    out.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        (out / f"{name}-{theme}.svg").write_text(make(theme, *args).svg(), encoding="utf-8")


def picture(name: str, alt: str, folder="assets", width="100%") -> str:
    return (
        f'<p align="center">\n  <picture>\n'
        f'    <source media="(prefers-color-scheme: dark)" srcset="{folder}/{name}-dark.svg">\n'
        f'    <img src="{folder}/{name}-light.svg" alt="{esc(alt)}" width="{width}">\n'
        f'  </picture>\n</p>\n'
    )


def ink(c, color):
    for k, v in c.t.items():
        if v == color and k != 'ink' and k in c.t['ink']:
            return c.t['ink'][k]
    return color


def stage(c, x, y, w, h, color, kicker, title, lines, mono_line=None):
    c.card(x, y, w, h, 22)
    c.rect(x + 22, y + 22, 34, 6, r=3, fill=color)
    c.text(x + 22, y + 56, kicker.upper(), 12, 700, ink(c, color), spacing=1)
    c.text(x + 22, y + 86, title, 24, 700, spacing=-0.3)
    c.lines(x + 22, y + 116, lines, 15, 400, c.t["sub"], lh=1.4)
    if mono_line:
        c.pill(x + 22, y + h - 46, mono_line, c.t["sub"], 12, 500, mono=True)


def lane(c, y, color, label, sub, steps, h=96):
    t = c.t
    c.card(56, y, 1088, h, 22)
    c.rect(56, y + 18, 5, h - 36, r=2.5, fill=color)
    c.text(84, y + 40, label, 20, 700)
    c.text(84, y + 64, sub, 14, 400, t["sub"])
    x = 330
    for i, (s, strong) in enumerate(steps):
        w = text_width(s, 14, False, 600) + 30
        c.rect(x, y + h / 2 - 18, w, 36, r=18, fill=color if strong else t["chip"], opacity=0.22 if strong else None)
        c.text(x + w / 2, y + h / 2 + 5, s, 14, 600, t["text"], "middle")
        x += w
        if i < len(steps) - 1:
            c.arrow(x + 6, y + h / 2, x + 26, y + h / 2, t["faint"], 2, 6)
            x += 32


def make_render_pipeline(theme):
    W, H = 1200, 520
    c = Canvas(W, H, theme, "How revit-mcp makes a photoreal render",
               "The Revit model is exported as glTF, Blender Cycles renders it with a sun placed from the model's latitude, date and time, and the picture comes back to the assistant. Everything runs on the same machine.")
    t = c.t
    c.text(56, 84, "From a Revit model to a photoreal picture", 38, 700, spacing=-0.6)
    c.text(56, 118, "Revit cannot start its own ray tracer from outside, so the geometry leaves and the picture is made next door.", 17, 400, t["sub"])
    sw, gap, y, h = 239, 44, 160, 236
    xs = [56 + i * (sw + gap) for i in range(4)]
    stage(c, xs[0], y, sw, h, t["blue"], "1  Revit", "Your model", ["Open in Revit,", "read live.", "Nothing is uploaded."], "scene_info")
    stage(c, xs[1], y, sw, h, t["indigo"], "2  Export", "glTF 2.0", ["Geometry and material", "colours, in metres,", "Y up. Links skipped."], "export_model")
    stage(c, xs[2], y, sw, h, t["orange"], "3  Blender", "Cycles render", ["Physical sky, real glass,", "AgX colour, bloom,", "vignette. CPU or GPU."], "render_photoreal")
    stage(c, xs[3], y, sw, h, t["green"], "4  Back to you", "The picture", ["PNG still, or a turntable", "frame sequence and", "MP4 if ffmpeg is there."], "model_changed: false")
    for i in range(3):
        c.arrow(xs[i] + sw + 8, y + h / 2, xs[i + 1] - 8, y + h / 2, t["faint"], 2.5, 8)
    # sun strip
    c.card(56, 420, W - 112, 64, 18)
    c.dot(88, 452, 9, t["orange"])
    for k in range(8):
        import math
        a = k * math.pi / 4
        c.add(f'<line x1="{88 + 13 * math.cos(a):.1f}" y1="{452 + 13 * math.sin(a):.1f}" x2="{88 + 17 * math.cos(a):.1f}" y2="{452 + 17 * math.sin(a):.1f}" stroke="{t["orange"]}" stroke-width="2" stroke-linecap="round"/>')
    c.text(118, 446, "The sun is placed from the model's real latitude, the date and the time.", 16, 600)
    c.text(118, 467, "Pick a mood (golden hour, overcast) or give an exact date. Draft takes about a minute; standard and final take longer.", 14, 400, t["sub"])
    return c


def make_lanes(theme):
    W, H = 1200, 520
    c = Canvas(W, H, theme, "What revit-mcp can and cannot do to your model",
               "Reads always work. Renders and exports use a temporary view that is rolled back. Writes need two switches, a preview, an explicit apply and one undoable transaction.")
    t = c.t
    c.text(56, 84, "Read-only until you say otherwise", 38, 700, spacing=-0.6)
    c.text(56, 118, "Three kinds of request, three levels of care.", 17, 400, t["sub"])
    lane(c, 150, t["green"], "Read", "Always available", [("Ask", False), ("Live read of the open model", True), ("Answer", False)])
    lane(c, 262, t["blue"], "Render and export", "Never changes the model", [("Ask", False), ("Temporary 3D view", True), ("Image or file", False), ("View rolled back", True)])
    lane(c, 374, t["orange"], "Write", "Two tools, both previewed", [("Ask", False), ("Both switches on", True), ("Preview", False), ("apply: true", True), ("One transaction, one Ctrl+Z", True)])
    return c


def make_architecture(theme):
    W, H = 1200, 520
    c = Canvas(W, H, theme, "How revit-mcp is put together",
               "An AI client speaks MCP over stdio to a Node server on the same machine, which speaks HTTP over loopback to a C# add-in inside Revit, which uses the Revit API on Revit's own thread. Blender is an optional local renderer.")
    t = c.t
    c.text(56, 84, "Two processes, one workstation", 40, 700, spacing=-0.7)
    c.text(56, 118, "The Revit API lives inside Revit and is single-threaded, so the AI protocol and the model are kept apart.", 17, 400, t["sub"])
    c.add(f'<rect x="40" y="148" width="1120" height="276" rx="26" fill="none" stroke="{t["faint"]}" stroke-width="1.5" stroke-dasharray="6 6"/>')
    c.text(64, 176, "YOUR WORKSTATION", 11.5, 700, t["sub"], spacing=1.2)
    cw, gap, y, h = 206, 82, 196, 190
    cards = [("AI CLIENT", "Any MCP client", ["Claude, Cursor, VS Code.", "May be a hosted model:", "it sees what a tool returns."], "purple"),
             ("MCP SERVER", "Node.js", ["Tools, prompts, resources.", "Applies the write gate.", "Plans the cameras."], "blue"),
             ("ADD-IN", "C# inside Revit", ["Loopback only, port 8712,", "bearer token. Queues work", "onto Revit's own thread."], "indigo"),
             ("REVIT", "Your open model", ["Read live, never cached.", "Writes: one transaction,", "one Ctrl+Z."], "green")]
    xs = [64 + i * (cw + gap) for i in range(4)]
    for (kick, title, lines, col), x in zip(cards, xs):
        c.card(x, y, cw, h, 22)
        c.rect(x + 20, y + 20, 30, 5, r=2.5, fill=t[col])
        c.text(x + 20, y + 52, kick, 11.5, 700, t["ink"][col], spacing=1)
        c.text(x + 20, y + 80, title, 19, 700, spacing=-0.2)
        c.lines(x + 20, y + 108, lines, 13.5, 400, t["sub"], lh=1.5)
    for i, labs in enumerate([("MCP over", "stdio"), ("HTTP over", "loopback"), ("Revit", "API")]):
        x1, x2 = xs[i] + cw + 8, xs[i + 1] - 8
        c.arrow(x1, y + 95, x2, y + 95, t["faint"], 2.5, 8)
        c.text((x1 + x2) / 2, y + 72, labs[0], 11.5, 600, t["sub"], "middle")
        c.text((x1 + x2) / 2, y + 87, labs[1], 11.5, 600, t["sub"], "middle")
    bx = xs[1]
    c.card(bx, 440, 560, 52, 16)
    c.dot(bx + 24, 466, 6, t["orange"])
    c.text(bx + 40, 471, "Optional: Blender renders photoreal pictures from an exported glTF, locally.", 14, 500)
    c.text(W - 56, 471, "Nothing is uploaded.", 14, 600, t["ink"]["green"], "end")
    return c


def make_toolmap(theme, groups):
    total = sum(len(v) for _, _, v in groups)
    W, H = 1200, 660
    c = Canvas(W, H, theme, f"The {total} tools in revit-mcp",
               "Nineteen read tools for the model and its structure, six picture tools, one export tool and two gated write tools: " + "; ".join(f"{n}: {', '.join(v)}" for n, _, v in groups))
    t = c.t
    c.text(56, 84, f"{total} tools. Two can change the model.", 40, 700, spacing=-0.7)
    c.text(56, 118, "Everything else reads, renders or exports. Writes need two switches and are previewed first.", 18, 400, t["sub"])
    pos = [(56, 156, 536, 330), (608, 156, 536, 222), (608, 394, 536, 92), (56, 502, 1088, 100)]
    for (name, col, tools), (x, y, w, h) in zip(groups, pos):
        c.card(x, y, w, h, 22)
        c.dot(x + 28, y + 34, 7, t[col])
        c.text(x + 46, y + 40, name, 19, 700)
        c.text(x + w - 24, y + 40, f"{len(tools)} tool" + ("s" if len(tools) != 1 else ""), 13, 600, t["sub"], "end")
        colsn = 2 if len(tools) > 8 else (2 if w > 800 else 1)
        rows_n = (len(tools) + colsn - 1) // colsn
        cwid = (w - 48) / colsn
        for i, tool in enumerate(tools):
            c.text(x + 24 + (i // rows_n) * cwid, y + 74 + (i % rows_n) * 23, tool, 13, 500, t["text"], mono=True)
    return c


def tool_groups(path):
    import re
    src = path.read_text(encoding="utf-8")
    tools = re.findall(r"name: '([a-z_]+)',\s*title: '[^']*',\s*op: '[^']*',(?:\s*kind: '[^']*',)?\s*write: (true|false)", src)
    names = [n for n, _ in tools]
    writes = [n for n, w in tools if w == "true"]
    pictures = [n for n in names if n.startswith("render_") or n in ("scene_info", "export_view_image")]
    export = [n for n in names if n == "export_model"]
    model = [n for n in names if n not in writes + pictures + export]
    return [("Model and structure", "blue", model), ("Pictures", "orange", pictures), ("Export", "green", export), ("Writes, gated and previewed", "red", writes)]


def _msg(c, x1, x2, y, color, label, num=None, dashed=False, mono=True):
    """A sequence-diagram message from lifeline x1 to x2 at height y, labelled above (or on a pill if dashed)."""
    t = c.t
    d = 1 if x2 > x1 else -1
    a, b = x1 + d * 8, x2 - d * 8
    dash = ' stroke-dasharray="5 6"' if dashed else ""
    c.add(f'<line x1="{a}" y1="{y}" x2="{b - d * 2}" y2="{y}" stroke="{color}" stroke-width="2" stroke-linecap="round"{dash}/>')
    c.add(f'<path d="M{b - d * 8} {y - 5} L{b} {y} L{b - d * 8} {y + 5}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    mid = (a + b) / 2
    if dashed:
        c.pill(mid, y - 14, label, ink(c, color), 12.5, 500, mono, pad=14, h=28, anchor="middle", fill=t["card"])
    else:
        c.text(mid, y - 12, label, 12.5, 500, t["text"], "middle", mono)
    if num is not None:
        cx = a + d * 16
        c.dot(cx, y, 11, color)
        c.text(cx, y + 4.5, str(num), 12, 700, "#ffffff", "middle")


def make_call_path(theme):
    W, H = 1200, 846
    c = Canvas(W, H, theme, "What happens on one tool call",
               "A sequence diagram. A read goes from the AI client to the MCP server, to the Revit add-in, onto Revit's own thread, "
               "and Revit's own JSON comes back uncached. A write is refused unless both gates are open (--allow-writes on the server, "
               "allowWrites in the add-in); its first call returns a preview with applied false; only a second call with apply true runs "
               "one transaction, undone with one Ctrl+Z. A request that times out is abandoned and skipped later, so it cannot apply late.")
    t = c.t
    header(c, "What happens on one tool call",
           "The same path for every read. A write adds two gates and a transaction, and never happens by accident.")
    cols = [("AI client", "Claude, Cursor, VS Code", "purple"), ("MCP server", "Node.js · gate 1 · timeout", "blue"),
            ("Revit add-in", "Loopback queue · gate 2", "indigo"), ("Revit", "Its own thread", "green")]
    cw = 232
    xs = [56 + cw / 2 + i * (1088 - cw) / 3 for i in range(4)]
    top, bottom = 228, 724
    bands = [(246, 150, "blue", "Read · always available"), (410, 152, "orange", "Write · the first call is a preview"),
             (574, 136, "green", "Write · a second call with apply: true")]
    for y, h, col, label in bands:
        c.rect(40, y, 1120, h, 20, fill=t[col], opacity=0.14 if theme == "dark" else 0.07)
        c.pill(56, y + 12, label.upper(), ink(c, t[col]), 11, 700, pad=12, h=24, fill=t["card"])
    for x in xs:
        c.add(f'<line x1="{x}" y1="{top}" x2="{x}" y2="{bottom}" stroke="{t["faint"]}" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"/>')
    for x, (name, sub, col) in zip(xs, cols):
        c.card(x - cw / 2, 150, cw, 78, 18)
        c.rect(x - cw / 2 + 20, 168, 24, 5, 2.5, fill=t[col])
        c.text(x - cw / 2 + 20, 197, name, 17, 650, t["text"], spacing=-0.2)
        c.text(x - cw / 2 + 20, 216, sub, 12.5, 400, t["sub"])
    blue, orange, green, red = t["blue"], t["orange"], t["green"], t["red"]
    # read
    _msg(c, xs[0], xs[1], 312, blue, "tools/call query_elements", 1)
    _msg(c, xs[1], xs[2], 312, blue, "POST · bearer token", 2)
    _msg(c, xs[2], xs[3], 312, blue, "ExternalEvent", 3)
    _msg(c, xs[3], xs[0], 366, blue, "Revit's own JSON · no cache · ids that exist", dashed=True, mono=False)
    # write, preview
    _msg(c, xs[0], xs[1], 478, orange, "set_parameter", 4)
    _msg(c, xs[1], xs[2], 478, orange, "forward", 5)
    for x, g in ((xs[1], "gate 1 · --allow-writes"), (xs[2], "gate 2 · allowWrites")):
        c.pill(x, 492, g, ink(c, orange), 11.5, 600, True, pad=10, h=24, anchor="middle", fill=t["card"])
    c.pill(xs[3], 492, "untouched", t["faint"], 11.5, 600, pad=10, h=24, anchor="middle", fill=t["card"])
    _msg(c, xs[2], xs[0], 542, orange, "preview: old → new value · applied: false", dashed=True, mono=False)
    # write, apply
    _msg(c, xs[0], xs[1], 640, green, "apply: true", 6)
    _msg(c, xs[1], xs[2], 640, green, "both gates open", 7)
    _msg(c, xs[2], xs[3], 640, green, "one Transaction → Commit", 8)
    _msg(c, xs[3], xs[0], 692, green, "applied: true · undo with one Ctrl+Z", dashed=True, mono=False)
    # timeout rule
    c.card(40, 740, 1120, 70, 18)
    c.rect(56, 758, 4, 34, 2, fill=red)
    c.text(76, 769, "A request that times out is abandoned, and skipped when Revit's thread frees up.", 15, 650, t["text"])
    c.text(76, 792, "Otherwise a write whose answer was \u201cit did not happen\u201d could quietly happen a minute later, when a modal dialog closed.", 13, 400, t["sub"])
    return c


def make_banner(theme, groups):
    W, H = 1200, 340
    names = [n for _, _, g in groups for n in g]
    writes = groups[-1][2]
    c = Canvas(W, H, theme, "revit-mcp",
               f"revit-mcp connects Autodesk Revit to any MCP client: {len(names)} tools, {len(writes)} of them gated writes.")
    t = c.t
    c.defs.append(f'<linearGradient id="icon" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["cyan"]}"/>'
                  f'<stop offset=".55" stop-color="{t["blue"]}"/><stop offset="1" stop-color="{t["indigo"]}"/></linearGradient>')
    # app icon: squircle with a stacked-levels glyph
    c.rect(64, 70, 120, 120, 30, fill="url(#icon)", shadow=True)
    for i, (w, o) in enumerate(((64, 1), (52, 0.8), (40, 0.6))):
        y = 150 - i * 22
        c.add(f'<path d="M{124 - w / 2} {y} L124 {y - 12} L{124 + w / 2} {y}" fill="none" stroke="#ffffff" stroke-opacity="{o}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    c.text(216, 128, "revit-mcp", 64, 700, t["text"], spacing=-1.8)
    c.text(218, 168, "Autodesk Revit to any MCP client.", 22, 500, t["text"], spacing=-0.3)
    c.text(218, 196, "Read live, render photoreal, write one parameter. Undo with Ctrl+Z.", 18, 400, t["sub"])
    x = 64
    c.card(x, 248, text_width(f"{len(names)} tools", 13, False, 700) + 28, 30, 15)
    c.pill(x, 248, f"{len(names)} tools", t["text"], 13, 700, pad=14, h=30, fill="none")
    x += text_width(f"{len(names)} tools", 13, False, 700) + 28 + 10
    show = ["revit_status", "query_elements", "list_rooms", "check_clashes", "render_photoreal", "export_model"]
    for n in show:
        w = text_width(n, 12.5, True) + 28
        if x + w > W - 64 - 180:
            break
        c.card(x, 248, w, 30, 15)
        c.pill(x, 248, n, t["sub"], 12.5, 500, True, pad=14, h=30, fill="none")
        x += w + 10
    for n in writes:
        w = text_width(n, 12.5, True) + 28
        if x + w > W - 64:
            break
        c.card(x, 248, w, 30, 15)
        c.pill(x, 248, n, ink(c, t["orange"]), 12.5, 600, True, pad=14, h=30, fill="none")
        x += w + 10
    c.text(64, 306, "MIT · Revit 2024 to 2027 · nothing leaves the workstation", 13, 500, t["faint"])
    return c


if __name__ == "__main__":
    HERE = Path(__file__).resolve().parent.parent
    out = HERE / "assets"
    build(out, "render-pipeline", make_render_pipeline)
    build(out, "safety-lanes", make_lanes)
    build(out, "architecture", make_architecture)
    groups = tool_groups(HERE / "server" / "tools.mjs")
    build(out, "tool-map", make_toolmap, groups)
    build(out, "call-path", make_call_path)
    build(out, "banner", make_banner, groups)
