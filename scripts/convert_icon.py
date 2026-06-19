"""
convert_icon.py
Run once to convert the PNG icon to ICO format.
Requires Pillow: pip install pillow
"""
from pathlib import Path
from PIL import Image

SRC = Path(__file__).parent.parent / "assets" / "icon_src.png"
DST = Path(__file__).parent.parent / "assets" / "icon.ico"

img = Image.open(SRC).convert("RGBA")
img.save(
    DST,
    format="ICO",
    sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
print(f"Saved: {DST}")
