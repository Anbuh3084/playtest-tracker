"""Draws the app icon (icon.ico). Run once before building."""
import os
from PIL import Image, ImageDraw

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
# diagonal gradient rounded square
grad = Image.new("RGBA", (S, S))
a, b = (124, 140, 255), (34, 211, 238)
px = grad.load()
for y in range(S):
    for x in range(S):
        t = (x + y) / (2 * S - 2)
        px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle((8, 8, S - 8, S - 8), radius=58, fill=255)
img.paste(grad, (0, 0), mask)
d = ImageDraw.Draw(img)
# play triangle + check tick
d.polygon([(92, 70), (92, 186), (190, 128)], fill=(14, 16, 22, 255))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
if os.path.exists(out):  # the app now uses the neon controller icon (icon_master.png); never overwrite it
    print("icon.ico already exists, leaving it alone"); raise SystemExit
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
