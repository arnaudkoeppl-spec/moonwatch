"""Downscale phase sprites to max 600px (run from repo root on your PC)."""
import glob
from PIL import Image

for p in glob.glob("static/phases/*.png"):
    im = Image.open(p).convert("RGBA")
    if max(im.size) > 600:
        im.thumbnail((600, 600))
        im.save(p, optimize=True)
        print("resized", p)