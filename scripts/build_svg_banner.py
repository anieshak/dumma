"""Build the self-contained README animation with Pillow."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# Seconds, pose, left edge, paw level, facing, jump height.
# One-second jumps start on whole seconds to match the four jump frames.
ROUTE = [
    (0, "walk", 342, 164, 1, 0),
    (1, "jump", 430, 164, 1, 49),
    (2, "walk", 574, 164, 1, 0),
    (3, "play", 674, 164, 1, 0),
    (4, "jump", 674, 164, -1, 39),
    (5, "walk", 654, 230, -1, 0),
    (8, "jump", 301, 230, -1, 64),
    (9, "walk", 122, 230, -1, 0),
    (10, "sleep", 10, 230, -1, 0),
    (12, "stretch", 10, 230, 1, 0),
    (13, "jump", 10, 230, 1, 38),
    (14, "walk", 24, 104, 1, 0),
    (17, "play", 342, 104, 1, 0),
    (18, "jump", 342, 104, 1, 18),
    (19, "idle", 342, 164, 1, 0),
    (20, "walk", 342, 164, 1, 0),
]
STOPS = [(t * 5, name) for t, name, *_ in ROUTE]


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
.track { transform: translate(342px,68px) }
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
    for i, (t, name, x, y, direction, height) in enumerate(ROUTE):
        turns.append(f"{5*t}%{{transform:scaleX({direction})}}")
        travel.append(f"{5*t}%{{transform:translate({x}px,{y-96}px)}}")
        if name != "jump":
            continue
        _, _, end_x, end_y, _, _ = ROUTE[i+1]
        for n in range(1, 20):
            u = n / 20
            # Allow time to crouch and land. Bow outward on vertical turns.
            phase = min(1, max(0, (u - .15) / .70))
            arc = 4 * phase * (1 - phase)
            bend = 0 if y == end_y else (-10 if x < 100 else 12)
            left = x + (end_x - x) * phase + bend * arc
            top = y - 96 + (end_y - y) * phase - height * arc
            travel.append(f"{5*(t+u):.2f}%{{transform:translate({left:.1f}px,{top:.1f}px)}}")
    css += "@keyframes travel {" + "".join(travel) + "}"
    css += "@keyframes face {" + "".join(turns) + "}"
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
<title>Dumma follows a winding trail, plays, stretches and naps</title>
<style>{css}</style>
<path d="M10 164H850" stroke-dasharray="4 6" style="stroke: rgba(148, 163, 184, 0.35)"/>
<path d="M762 164v40q0 26 -26 26H124q-26 0 -26 -26v-74q0 -26 26 -26H404q26 0 26 26v34"
      fill="none" stroke="#94a3b8" stroke-opacity=".24" stroke-dasharray="3 7"/>
<g class="track">
<g transform="scale(.8)">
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
