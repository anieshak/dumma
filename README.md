# Dumma the desktop cat

<p align="center">
  <img src="assets/dumma-walk.svg" alt="Dumma walks across the screen, plays, stretches and curls up for a nap" width="100%" /><br>
  <em>In loving♥️ memory of my Dumma 😻</em>
</p>

Dumma was my cat. This little Windows companion keeps a spot for him on my desktop. He wanders across the screen, bats at the cursor, and curls up on the taskbar when it’s time for a nap.

**[Play with Dumma in your browser](https://anieshak.github.io/dumma-desktop-pet/)** · **[Download Dumma for Windows](https://github.com/anieshak/dumma-desktop-pet/raw/main/Windows_Desktop_Cat_Pet.zip)**

## Bring Dumma to your desktop

1. Install [Python for Windows](https://www.python.org/downloads/windows/) with pip. Make sure the `python` and `pip` commands are on your PATH.
2. Download [Windows_Desktop_Cat_Pet.zip](Windows_Desktop_Cat_Pet.zip), right-click it, and choose **Extract All**.
3. Open the extracted `desktop_cat_pet` folder and double-click **`launch_cat.bat`**. The launcher installs PyQt6 if needed and starts Dumma.

Keep the `sprites` folder beside `desktop_cat.py` so Dumma can find all 32 animation frames.

## Spend time with Dumma

| What you do | What Dumma does |
| --- | --- |
| Move the cursor nearby | Chases it when **Chase Mouse Cursor** is on |
| Click him | Shows a little burst of pixel hearts |
| Double-click him | Hops |
| Drag and release | Moves to a new spot |

Right-click Dumma or his system tray icon to call him over, play, stretch, or choose **Nap on Taskbar**. Turn on **Stay on Taskbar Only** to keep him near the bottom of your screen. Choose **Quit Desktop Cat** to close the app.

## If Dumma doesn’t appear

Open PowerShell in the folder containing `desktop_cat.py` and run these commands to see any startup errors.

```powershell
python -m pip install -r requirements.txt
python desktop_cat.py
```
