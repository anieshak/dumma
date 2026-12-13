"""Build the self-contained README animation with Pillow."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# Percentages of the 20-second journey. Reuse one walk group on all three legs.
STOPS = [(0, "walk"), (20, "idle"), (30, "play"), (40, "walk"),
         (58, "stretch"), (68, "sleep"), (82, "walk")]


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
@keyframes travel {
  0%,100% { transform: translateX(10px) }
  20%,40% { transform: translateX(330px) }
  58%,82% { transform: translateX(620px) }
}
@keyframes face {
  0%,100% { transform: scaleX(1) }
  58% { transform: scaleX(-1) }
}
@keyframes float {
  0% { opacity: 0; transform: translate(0,0) }
  25% { opacity: 1 }
  100% { opacity: 0; transform: translate(-14px,-32px) }
}
"""
    for i in range(4):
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
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 860 136">
<title>Dumma takes a walk, plays, stretches and naps</title>
<style>{css}</style>
<path d="M10 128H850" stroke-dasharray="4 6" style="stroke: rgba(148, 163, 184, 0.35)"/>
<g transform="translate(0 8)">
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
