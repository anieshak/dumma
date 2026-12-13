<p align="center"><img src="assets/dumma-banner.svg" alt="Dumma walking across the banner" width="100%" /></p>

# Dumma the desktop cat

In loving memory of Dumma. A little space at the bottom of the screen for one more walk, a playful swat, and a long nap.

**[Spend a moment with Dumma in your browser](https://anieshak.github.io/dumma-desktop-pet/)**

## Bring Dumma to Windows

1. Install Python 3.9 or later with pip and add Python to your PATH.
2. Clone this repository or download and extract the ZIP from GitHubÃ¢â‚¬â„¢s **Code** menu. Keep the [sprites](sprites/) folder beside [desktop_cat.py](desktop_cat.py).
3. Double-click [launch_cat.bat](launch_cat.bat). It installs PyQt6 if needed and starts Dumma without a console window.

You can also open PowerShell in the extracted folder and run

```powershell
python -m pip install -r requirements.txt
python desktop_cat.py
```

Dumma wanders above the taskbar and follows your cursor. Click to pet, drag to move, or double-click for a hop. Right-click Dumma or use the tray icon for controls and to quit.

## Artwork and preview

The [frame manifest](sprites/frames.json) maps eight animations to 32 frames from the [sprite sheet](sprites/cat_sprite_sheet.png). To rebuild the banner, install Pillow with `python -m pip install Pillow` and run `python scripts/build_svg_banner.py`.

The [browser demo](docs/index.html) uses its own copy of the sprites. After changing the artwork, copy `sprites/` into `docs/` and run `python -m http.server 8000 --directory docs` to preview at `http://localhost:8000/`. Publish the `/docs` folder from `main` in GitHub Pages settings.
