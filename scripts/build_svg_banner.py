"""Build the self-contained README animation with Pillow."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# Time in seconds, pose, left edge, direction. Each jump lasts one second.
ROUTE = [
    (0, "walk", 10, 1), (1, "jump", 105, 1), (2, "walk", 280, 1),
    (3, "play", 368, 1), (4, "jump", 368, -1), (5, "walk", 210, -1),
    (6, "idle", 115, 1), (7, "walk", 115, 1), (8, "jump", 236, 1),
    (9, "walk", 473, 1), (10.5, "stretch", 630, -1),
    (12, "jump", 630, -1), (13, "walk", 445, -1), (14, "sleep", 354, -1),
    (16, "walk", 354, 1), (17, "jump", 440, -1), (18, "walk", 203, -1),
    (20, "walk", 10, 1),
]
STOPS = [(t * 5, name) for t, name, _, _ in ROUTE]


def frame(name, index):
    path = ROOT / "sprites" / name / f"{name}_{index}.png"
    with Image.open(path) as source:
        small = source.convert("RGBA").resize((220, 120), Image.Resampling.NEAREST)
    data = BytesIO()
    small.quantize(colors=128, method=Image.Quantize.FASTOCTREE).save(
        data, "PNG", optimize=True
    )
    prefix = "slow-" if name in ("idle", "sleep", "stretch") else ""
    encoded = b64encode(data.getvalue()).decode("ascii")
    return (f'<image class="{prefix}f{index}" width="220" height="120" '
            f'xlink:href="data:image/png;base64,{encoded}"/>')


def build():
    css = """
image { image-rendering: pixelated }
.f0,.slow-f0 { opacity: 1 }
.f1,.f2,.f3,.slow-f1,.slow-f2,.slow-f3 { opacity: 0 }
.pose,.dream { opacity: 0 }
.walk { opacity: 1 }
.track { transform: translateX(10px) }
.turn { transform-origin: 110px 60px }
@media (prefers-reduced-motion: no-preference) {
.track { animation: travel 20s linear infinite }
.turn { animation: face 20s steps(1,end) infinite }
.dream text { animation: float 2s ease-out infinite }
.dream text + text { animation-delay: -1s }
@keyframes float {
  0% { opacity: 0; transform: translate(0,0) }
  25% { opacity: 1 }
  100% { opacity: 0; transform: translate(-14px,-32px) }
}
"""
    travel = []
    turns = []
    heights = iter([85, 57, 103, 75, 98])
    for (t, name, x, direction), following in zip(ROUTE, ROUTE[1:]):
        turns.append(f"{5*t}%{{transform:scaleX({direction})}}")
        travel.append(f"{5*t}%{{transform:translate({x}px,0)}}")
        if name == "jump":
            height = next(heights)
            for n in range(1, 20):
                u = n / 20
                left = x + (following[2] - x) * u
                # Crouch before take-off and settle after touching down.
                phase = min(1, max(0, (u - .15) / .70))
                lift = height * 4 * phase * (1 - phase)
                travel.append(f"{5*(t+u):.2f}%{{transform:translate({left:.1f}px,{-lift:.1f}px)}}")
    css += "@keyframes travel {" + "".join(travel) + "100%{transform:translate(10px,0)}}"
    css += "@keyframes face {" + "".join(turns) + "100%{transform:scaleX(1)}}"
    for i in range(4):
        css += f".jump .f{i} {{ animation: cell{i} 1s steps(1,end) infinite }}\n"
        css += f".f{i} {{ animation: cell{i} .6s steps(1,end) infinite }}\n"
        css += f".slow-f{i} {{ animation: cell{i} 2s steps(1,end) infinite }}\n"
        keys = "".join(f"{j*25}%{{opacity:{int(i == j)}}}" for j in range(4))
        css += f"@keyframes cell{i} {{{keys}}}\n"

    groups = []
    for name in dict.fromkeys(action for _, action in STOPS):
        keys = "".join(f"{t}%{{opacity:{int(action == name)}}}" for t, action in STOPS)
        selector = ".sleep,.dream" if name == "sleep" else "." + name
        css += f"{selector} {{ animation: {name} 20s steps(1,end) infinite }}\n"
        css += f"@keyframes {name} {{{keys}}}\n"
        images = "\n".join(frame(name, i) for i in range(4))
        groups.append(f'<g class="pose {name}">\n{images}\n</g>')
    css += "}"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 860 236">
<title>Dumma leaps across the page, plays, stretches and naps</title>
<style>{css}</style>
<path d="M10 228H850" stroke-dasharray="4 6" style="stroke: rgba(148, 163, 184, 0.35)"/>
<g transform="translate(0 108)">
<g class="track">
<g class="turn">{''.join(groups)}</g>
<g class="dream" fill="#899bbb" font-family="monospace" font-weight="bold">
<text x="48" y="56" font-size="15">z</text>
<text x="58" y="52" font-size="19">Z</text>
</g>
</g>
</g>
</svg>
"""
    target = ROOT / "assets" / "dumma-banner.svg"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(svg.encode("utf-8"))
    print(f"{target.name} ({target.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
