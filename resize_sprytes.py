from PIL import Image
import glob
for p in glob.glob("static/phases/*.png"):
    im = Image.open(p).convert("RGBA")
    im.thumbnail((600, 600))
    im.save(p, optimize=True)
    