# Builds public/about/head.bin: a point cloud on the surface of a generic,
# sculpted head and shoulders (no real person), for ParticlePortrait.astro.
#
#   python3 scripts/head-cloud.py public/about/head.bin
#
# The shape is a signed distance field made of smooth-blended ellipsoids and
# capsules. Random points are pulled onto its surface, and each keeps its
# surface normal so the page can light it.
#
# File format, little-endian: uint32 count, then per point
#   int16 x, y, z (position * 10000), int8 nx, ny, nz (normal * 127).
import struct
import sys

import numpy as np

rng = np.random.default_rng(7)


def ellipsoid(p, c, r):
    # Approximate SDF of an ellipsoid (good enough near the surface).
    q = (p - c) / r
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def capsule(p, a, b, r):
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)[..., None]
    return np.linalg.norm(pa - ba * h, axis=-1) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


V = lambda *v: np.array(v, dtype=np.float64)


def head(p):
    x = p.copy()
    mx = x.copy()
    mx[..., 0] = np.abs(mx[..., 0])  # mirror for paired features

    d = ellipsoid(x, V(0, 0.28, -0.05), V(0.74, 0.9, 0.86))          # cranium
    d = smin(d, ellipsoid(x, V(0, -0.28, 0.16), V(0.56, 0.6, 0.6)), 0.25)  # face and jaw
    d = smin(d, ellipsoid(x, V(0, -0.72, 0.36), V(0.24, 0.17, 0.22)), 0.18)  # chin
    d = smin(d, ellipsoid(mx, V(0.42, -0.22, 0.48), V(0.2, 0.2, 0.2)), 0.2)  # cheeks
    d = smin(d, ellipsoid(x, V(0, 0.22, 0.66), V(0.5, 0.1, 0.16)), 0.12)    # brow
    d = smin(d, capsule(x, V(0, 0.08, 0.78), V(0, -0.24, 0.96), 0.075), 0.1)  # nose bridge
    d = smin(d, ellipsoid(x, V(0, -0.27, 0.9), V(0.13, 0.09, 0.1)), 0.06)   # nose tip
    d = smax(d, -ellipsoid(mx, V(0.27, 0.04, 0.84), V(0.15, 0.09, 0.12)), 0.08)  # eye sockets
    d = smin(d, ellipsoid(mx, V(0.27, 0.03, 0.69), V(0.105, 0.06, 0.07)), 0.07)    # eyeballs
    d = smin(d, ellipsoid(x, V(0, -0.46, 0.74), V(0.2, 0.05, 0.1)), 0.1)   # upper lip
    d = smin(d, ellipsoid(x, V(0, -0.55, 0.72), V(0.17, 0.055, 0.1)), 0.1)    # lower lip
    d = smin(d, ellipsoid(mx, V(0.76, -0.05, -0.02), V(0.07, 0.19, 0.12)), 0.06)  # ears
    # Hair: a fuller cap over the top and back, ending above the brow.
    hair = ellipsoid(x, V(0, 0.34, -0.08), V(0.79, 0.94, 0.91))
    hair = smax(hair, x[..., 1] * -1 + 0.05 - 0.45 * np.clip(-x[..., 2], 0, None), 0.1)
    hair = smax(hair, x[..., 2] - 0.62 + 0.25 * np.clip(0.4 - x[..., 1], 0, None), 0.1)
    d = smin(d, hair, 0.14)
    # Neck and shoulders.
    d = smin(d, capsule(x, V(0, -0.5, -0.1), V(0, -1.5, -0.02), 0.37), 0.25)
    torso = ellipsoid(x, V(0, -2.1, 0.0), V(1.65, 0.75, 0.74))
    d = smin(d, torso, 0.35)
    return smax(d, -(x[..., 1] + 2.35), 0.02)  # cut the chest flat at the frame


def grad(p, e=1e-3):
    g = np.zeros_like(p)
    for i in range(3):
        o = np.zeros(3)
        o[i] = e
        g[..., i] = head(p + o) - head(p - o)
    n = np.linalg.norm(g, axis=-1, keepdims=True)
    return g / np.maximum(n, 1e-9)


def sample(n):
    out = []
    while sum(len(o) for o in out) < n:
        p = rng.uniform([-1.8, -2.4, -1.2], [1.8, 1.4, 1.3], size=(60000, 3))
        for _ in range(12):
            p = p - head(p)[..., None] * grad(p)
        ok = (np.abs(head(p)) < 4e-3) & (p[:, 1] > -2.33)
        out.append(p[ok])
    pts = np.concatenate(out)
    # Thin the shoulders a little so the face gets most of the points.
    # Smooth falloffs, so the extra density never shows an edge.
    front = 1 / (1 + np.exp(-(pts[:, 2] - 0.1) * 6))
    band = np.exp(-(((pts[:, 1] + 0.2) / 0.75) ** 2))
    body = 1 / (1 + np.exp((pts[:, 1] + 1.3) * 4))   # ~1 on the shoulders
    weight = (0.5 + 0.5 * front * band) * (1 - 0.45 * body)
    keep = rng.random(len(pts)) < weight
    pts = pts[keep]
    rng.shuffle(pts)
    return pts[:n]


def main(path, n=30000):
    pts = sample(n)
    nrm = grad(pts)
    pts[:, 1] += 0.45  # centre the bust vertically
    with open(path, 'wb') as f:
        f.write(struct.pack('<I', len(pts)))
        q = np.clip(np.round(pts * 10000), -32767, 32767).astype('<i2')
        m = np.clip(np.round(nrm * 127), -127, 127).astype('i1')
        for a, b in zip(q, m):
            f.write(a.tobytes() + b.tobytes())
    print(len(pts), 'points ->', path)


if __name__ == '__main__':
    main(sys.argv[1])
