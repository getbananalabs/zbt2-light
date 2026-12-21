"""Draw the icon and the README illustrations, each for light and dark mode.

Usage: python dev/draw_images.py
"""

from base64 import b64encode
from math import cos, pi
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "docs" / "images"
MODEL = Path(__file__).resolve().parent / "model"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"

THEMES = {
    "light": {
        "bg0": "#fbfaf7",
        "bg1": "#f3efe6",
        "card": "#ffffff",
        "line": "#e0dacd",
        "text": "#1b1a20",
        "soft": "#5d5a66",
        "gold": "#a56c00",
        "blue": "#2f5fe0",
    },
    "dark": {
        "bg0": "#121117",
        "bg1": "#1d1a22",
        "card": "#201e28",
        "line": "#35323f",
        "text": "#f5f3f7",
        "soft": "#b1acbb",
        "gold": "#ffbf3f",
        "blue": "#8db0ff",
    },
}
GOLD, BLUE, GREEN, RED = "#ffb000", "#3f7bff", "#4be05a", "#ff3b2f"

# What the banner shows, one after another: color, effect, title and note.
SCENES = [
    (GOLD, "off", "All good", "Steady gold at 40%"),
    (BLUE, "breathe", "Dishwasher is running", "Blue, slowly breathing"),
    (GREEN, "off", "Laundry is done", "Steady green"),
    (RED, "blink", "Garage door is open", "Red, blinking"),
]
SCENE_SECONDS = 6

type Theme = dict[str, str]


def wave(frames: int, lowest: float) -> list[float]:
    """Return the levels of a wave, the same as in the integration."""
    middle = (1 + lowest) / 2
    return [middle + (1 - middle) * cos(2 * pi * i / frames) for i in range(frames)]


EFFECTS = {
    "off": [1.0],
    "blink": [1.0, 0.0],
    "pulse": wave(6, 0.2),
    "breathe": wave(12, 0),
}


def icon_shapes() -> str:
    """Return the icon on a 256 by 256 grid."""
    return """
<defs>
  <linearGradient id="ib" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#37303f"/><stop offset="1" stop-color="#131118"/></linearGradient>
  <linearGradient id="iw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#c9c5cf"/></linearGradient>
  <linearGradient id="il" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb000"/><stop offset="1" stop-color="#ffe3a0"/></linearGradient>
  <radialGradient id="ig"><stop offset="0" stop-color="#ffb000" stop-opacity="0.75"/><stop offset="0.45" stop-color="#ffb000" stop-opacity="0.22"/><stop offset="1" stop-color="#ffb000" stop-opacity="0"/></radialGradient>
</defs>
<rect width="256" height="256" rx="58" fill="url(#ib)"/>
<circle cx="128" cy="76" r="76" fill="url(#ig)"/>
<path d="M113 96 H143 V146 C143 168 152 176 166 180 H176 C188 180 196 186 198 196 L200 206 C201 214 196 219 188 219 H68 C60 219 55 214 56 206 L58 196 C60 186 68 180 80 180 H90 C104 176 113 168 113 146Z" fill="url(#iw)"/>
<path d="M113 96 V56 A8 8 0 0 1 121 48 H135 A8 8 0 0 1 143 56 V96Z" fill="url(#il)"/>
"""


def data_uri(name: str) -> str:
    """Return a rendered layer of the model for use inside a drawing."""
    data = (MODEL / f"{name}.webp").read_bytes()
    return f"data:image/webp;base64,{b64encode(data).decode()}"


def model_defs() -> str:
    """Return the layers of the 3D model on a 320 by 400 grid."""
    return f"""
<image id="body" href="{data_uri("body")}" width="320" height="400"/>
<image id="core" href="{data_uri("core")}" width="320" height="400"/>
<mask id="tip" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="320" height="400"><image href="{data_uri("light")}" width="320" height="400"/></mask>
<radialGradient id="shade"><stop offset="0" stop-color="#060509" stop-opacity="0.85"/><stop offset="0.52" stop-color="#060509" stop-opacity="0.45"/><stop offset="1" stop-color="#060509" stop-opacity="0"/></radialGradient>
"""


def lit(color: str, css: str = "", brightness: float = 1) -> str:
    """Return the light of the model, without the body."""
    name = f"glow{color[1:]}"
    return f"""
<g class="{css}"><g opacity="{brightness}">
<defs><radialGradient id="{name}"><stop offset="0" stop-color="{color}" stop-opacity="0.72"/><stop offset="0.27" stop-color="{color}" stop-opacity="0.3"/><stop offset="0.56" stop-color="{color}" stop-opacity="0.09"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient></defs>
<circle cx="160" cy="70" r="92" fill="url(#{name})"/>
<rect width="320" height="400" fill="{color}" mask="url(#tip)"/>
<use href="#core"/>
</g></g>"""


def body() -> str:
    """Return the body of the model with its shadow."""
    return '<ellipse cx="160" cy="346" rx="147" ry="42" fill="url(#shade)"/><use href="#body"/>'


def effect_css() -> str:
    """Return the effects as animations with the real number of steps."""
    css = ""
    for name, levels in EFFECTS.items():
        if len(levels) > 1:
            steps = "".join(
                f"{100 * i / len(levels):.2f}%{{opacity:{level:.2f}}}"
                for i, level in enumerate([*levels, levels[0]])
            )
            css += f"@keyframes {name}{{{steps}}}.{name}{{animation:{name} {len(levels) / 2}s step-end infinite}}"
    return css


def document(  # noqa: PLR0917
    width: int, height: int, title: str, shapes: str, theme: Theme, css: str = ""
) -> str:
    """Wrap shapes in a document with a background and shared styles."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{title}">
<title>{title}</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{theme["bg0"]}"/><stop offset="1" stop-color="{theme["bg1"]}"/></linearGradient>
  <linearGradient id="stage" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b2834"/><stop offset="1" stop-color="#15131a"/></linearGradient>
</defs>
<style>
  text {{ font-family: {FONT}; fill: {theme["text"]}; }}
  .soft {{ fill: {theme["soft"]}; }}
  .flow {{ stroke-dasharray: 2 12; stroke-linecap: round; animation: flow 1.1s linear infinite; }}
  @keyframes flow {{ to {{ stroke-dashoffset: -14; }} }}
  {css}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="28" fill="url(#bg)" stroke="{theme["line"]}"/>
{shapes}
</svg>
"""


def label(  # noqa: PLR0917
    x: float,
    y: float,
    text: str,
    size: int = 20,
    weight: int = 400,
    css: str = "",
    anchor: str = "start",
    fill: str = "",
) -> str:
    """Return a line of text."""
    color = f' style="fill:{fill}"' if fill else ""
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}"'
        f' class="{css}" text-anchor="{anchor}"{color}>{text}</text>'
    )


def card(x: float, y: float, w: float, h: float, theme: Theme) -> str:
    """Return a card."""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20"'
        f' fill="{theme["card"]}" stroke="{theme["line"]}" stroke-width="1.5"/>'
    )


def stage(x: float, y: float, w: float, h: float) -> str:
    """Return a dark card, which lets the light stand out in both modes."""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20"'
        ' fill="url(#stage)" stroke="#ffffff" stroke-opacity="0.12" stroke-width="1.5"/>'
    )


def hero(theme: Theme) -> str:
    """Draw the banner."""
    total = SCENE_SECONDS * len(SCENES)
    share = 100 / len(SCENES)
    css = (
        effect_css() + f"@keyframes scene{{0%{{opacity:1}}{share}%{{opacity:0}}}}"
        f".scene{{opacity:0;animation:scene {total}s step-end infinite}}.first{{opacity:1}}"
    )
    lights = notes = ""
    for index, (color, effect, title, note) in enumerate(SCENES):
        # A negative delay starts the scene in the right part of the loop.
        delay = index * SCENE_SECONDS - total if index else 0
        scene = f'<g class="scene{"" if index else " first"}" style="animation-delay:{delay}s">'
        lights += f"{scene}{lit(color, effect)}</g>"
        y = 108 + index * 74
        row = (
            f'<circle cx="864" cy="{y - 7}" r="8" fill="{color}"/>'
            f"{label(888, y, title, 21, 650, fill='#ffffff')}"
            f"{label(888, y + 25, note, 16, 400, fill='#c5c0cf')}"
        )
        notes += (
            f'<g opacity="0.55">{row}</g>{scene}'
            f'<rect x="838" y="{y - 34}" width="302" height="72" rx="14" fill="#37333f"/>'
            f"{row}</g>"
        )
    shapes = f"""
<defs>{model_defs()}<clipPath id="frame"><rect x="561" y="41" width="598" height="358" rx="19"/></clipPath></defs>
<g transform="translate(64 58) scale(0.42)">{icon_shapes()}</g>
{label(190, 106, "Unofficial integration", 20, 600)}
{label(190, 134, "Local, open source", 20, 400, "soft")}
{label(64, 238, "ZBT-2 Light", 58, 750)}
{label(64, 290, "for Home Assistant", 36, 500, "soft")}
{label(64, 344, "Turn the tip of your Zigbee adapter", 22, 400, "soft")}
{label(64, 374, "into a light that tells you how your home is.", 22, 400, "soft")}
{stage(560, 40, 600, 360)}
<g clip-path="url(#frame)"><g transform="translate(562 44) scale(0.88)">{body()}{lights}</g></g>
{notes}
"""
    return document(1200, 440, "ZBT-2 Light for Home Assistant", shapes, theme, css)


def effects(theme: Theme) -> str:
    """Draw the effects next to each other."""
    names = {
        "off": ("Steady", "One color"),
        "blink": ("Blink", "Once a second"),
        "pulse": ("Pulse", "Every 3 seconds"),
        "breathe": ("Breathe", "Every 6 seconds"),
    }
    colors = (GOLD, RED, BLUE, GREEN)
    shapes = f"<defs>{model_defs()}</defs>" + label(56, 70, "Four effects", 28, 700)
    for index, (effect, (title, note)) in enumerate(names.items()):
        x, color = 56 + index * 277, colors[index]
        shapes += stage(x, 104, 257, 316)
        shapes += f'<g transform="translate({x + 44.5} 118) scale(0.525)">{body()}{lit(color, effect)}</g>'
        shapes += label(x + 24, 362, title, 22, 680, fill="#ffffff")
        shapes += label(x + 24, 390, note, 17, 400, fill="#b9b4c4")
        levels = EFFECTS[effect] * (12 // len(EFFECTS[effect]))
        for step, level in enumerate(levels):
            height = max(3, 34 * level)
            shapes += f'<rect x="{x + 24 + step * 17.6:.1f}" y="{480 - height:.1f}" width="13" height="{height:.1f}" rx="3" fill="{color}"/>'
    shapes += label(
        56,
        524,
        "The bars show six seconds. Each bar is one command to the adapter, and a steady light needs only the first one.",
        18,
        400,
        "soft",
    )
    return document(
        1200,
        556,
        "The effects steady, blink, pulse and breathe",
        shapes,
        theme,
        effect_css(),
    )


def how_it_works(theme: Theme) -> str:
    """Draw the path of a color."""
    gold, blue = theme["gold"], theme["blue"]
    shapes = f"<defs>{model_defs()}</defs>"
    shapes += label(56, 70, "How a color gets to the adapter", 28, 700)
    for x, w, title, lines in (
        (56, 286, "This integration", ("turns the state of the", "light into colors")),
        (454, 286, "ZHA", ("owns the connection", "to the adapter")),
    ):
        shapes += card(x, 120, w, 196, theme)
        shapes += label(x + 24, 236, title, 23, 680)
        shapes += label(x + 24, 266, lines[0], 17, 400, "soft")
        shapes += label(x + 24, 290, lines[1], 17, 400, "soft")
    shapes += stage(852, 104, 292, 228)
    shapes += f"""
<g transform="translate(80 144) scale(0.23)">{icon_shapes()}</g>
<g fill="none" stroke="{blue}" stroke-width="4.5"><path d="M494 158 L532 172 L506 196Z" stroke-linejoin="round"/></g>
<g fill="{theme["card"]}" stroke="{blue}" stroke-width="4.5"><circle cx="494" cy="158" r="9"/><circle cx="532" cy="172" r="9"/><circle cx="506" cy="196" r="9"/></g>
<path d="M350 218 H446" stroke="{gold}" stroke-width="6" class="flow"/>
<path d="M748 176 H844" stroke="{gold}" stroke-width="6" class="flow"/>
<path d="M748 262 H844" stroke="{blue}" stroke-width="6" class="flow"/>
{label(796, 156, "Colors", 17, 650, anchor="middle", fill=gold)}
{label(796, 242, "Zigbee", 17, 650, anchor="middle", fill=blue)}
<g transform="translate(850 112) scale(0.53)">{body()}{lit(GOLD)}</g>
{label(1010, 214, "ZBT-2", 24, 680, fill="#ffffff")}
{label(1010, 242, "light and radio", 16, 400, fill="#b9b4c4")}
<path d="M56 356 H1144" stroke="{theme["line"]}" stroke-width="1.5"/>
{label(56, 398, "Easy on Zigbee.", 19, 650)}
{label(216, 398, "The light sends at most two short commands per second. A steady light needs just one.", 19, 400, "soft")}
"""
    return document(
        1200,
        440,
        "The integration sends colors to the adapter through the connection of ZHA",
        shapes,
        theme,
    )


def main() -> None:
    """Write all images."""
    icon = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{icon_shapes()}</svg>\n'
    (IMAGES / "icon.svg").write_text(icon, encoding="utf-8")
    for name, draw in (
        ("hero", hero),
        ("effects", effects),
        ("how-it-works", how_it_works),
    ):
        for mode, theme in THEMES.items():
            path = IMAGES / f"{name}-{mode}.svg"
            path.write_text(draw(theme), encoding="utf-8")


if __name__ == "__main__":
    main()
