# A generic head-and-shoulders bust, lit from the upper left, as a grayscale
# image on white. No real person: shapes plus a lighting model.
import sys, math
import numpy as np
from PIL import Image, ImageFilter

W, H = 800, 1000
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
light = np.array([-0.55, -0.45, 0.70]); light /= np.linalg.norm(light)

def ellipsoid(cx, cy, rx, ry):
    nx = (x - cx) / rx; ny = (y - cy) / ry
    d = 1 - nx**2 - ny**2
    m = d > 0
    nz = np.sqrt(np.clip(d, 0, 1))
    shade = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0, 1)
    return m, shade

tone = np.ones((H, W), np.float32)   # 1 = white paper
def paint(mask, value):
    tone[mask] = value[mask] if isinstance(value, np.ndarray) else value

def smoothstep(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

# Body: one silhouette for neck, trapezius slope and shoulders.
ax = np.abs(x - 405)
top = 520 + 190 * smoothstep(52, 175, ax) + 45 * smoothstep(175, 330, ax) + 0.0006 * np.clip(ax - 280, 0, None) ** 2
body = y > top
side = np.clip(0.55 - (x - 400) / 650, 0, 1)            # light from the left
fall = np.clip((y - top) / 260, 0, 1)                   # rounding over the top
shade = 0.20 + 0.45 * side * (0.55 + 0.45 * fall)
shade -= 0.18 * np.exp(-((x - 415) / 90) ** 2 - ((y - 610) / 45) ** 2)  # under the chin
paint(body, shade)
# Head: slightly tall ellipsoid.
m, s = ellipsoid(410, 390, 160, 200)
paint(m, 0.15 + 0.75 * s ** 1.3)
# Hair: a fuller shape than the skull, ending in a hairline that runs from
# the forehead down behind the ear on the shadow side.
hm, hs = ellipsoid(405, 360, 178, 214)
hairline = 300 - 40 * smoothstep(250, 330, x) + 60 * np.exp(-((x - 270) / 40) ** 2) + 200 * smoothstep(470, 585, x)
hair = hm & (y < hairline)
paint(hair, 0.08 + 0.32 * hs)
# Ear on the shadow side.
em, es = ellipsoid(560, 410, 24, 44)
paint(em, 0.20 + 0.30 * es)
# Brow, eye sockets and nose shadow: soft darker patches.
def soft(cx, cy, rx, ry, amt):
    d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    tone[:] = tone - amt * np.exp(-d * 2.5) * (tone < 0.99)
soft(355, 385, 38, 16, 0.35)
soft(468, 385, 36, 16, 0.42)
soft(425, 455, 16, 34, 0.18)
soft(415, 515, 46, 10, 0.25)   # mouth
soft(415, 585, 120, 26, 0.20)  # jaw shadow

img = Image.fromarray((np.clip(tone, 0, 1) * 255).astype(np.uint8), 'L')
img = img.filter(ImageFilter.GaussianBlur(3)).resize((480, 600), Image.LANCZOS)
img.save(sys.argv[1])
