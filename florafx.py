# -*- coding: utf-8 -*-
"""Bahar Buyusu (bloom) silah kaplamasi efektleri.

Incelemede govdeyi saran sarmasiklar buyur, tomurcuklar acilir; kill'de
kurbanin etrafinda cicek tarlasi ve savrulan yapraklar olusur.
Tasarim referansi: floral premium silah setlerindeki "acilir lotus +
sarmasik" fikri (Mystbloom / Wild Lotus ailesi), tamamen prosedurel.
"""
import math
import random

from pyray import *

from config import C, DEG, cl
from state import g
from viewmodel import GLOVE, SLEEVE, VM

SKIN = "bloom"

STEM = C(44, 118, 56)
STEM_D = C(26, 76, 38)
LEAF = C(66, 156, 74)
LEAF_D = C(38, 108, 52)
CORE = C(255, 214, 96)
PETALS = [C(255, 120, 190), C(255, 72, 150), C(255, 186, 220), C(222, 96, 226), C(255, 230, 244)]
GLOW = C(255, 120, 200)

_BOUNDS = {}


def _smooth(k):
    k = cl(k, 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


def _grow(t, k, delay, dur):
    return _smooth(cl((t - delay) / dur, 0.0, 1.0)) * k


def _norm(v):
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / n, v[1] / n, v[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _mm(a, b):
    return tuple(tuple(a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j]
                       for j in range(3)) for i in range(3))


def _mv(m, v):
    return (m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
            m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
            m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2])


def _mirror_rot(m):
    return ((m[0][0], -m[0][1], -m[0][2]),
            (-m[1][0], m[1][1], m[1][2]),
            (-m[2][0], m[2][1], m[2][2]))


def _place(local, base, R, pivot, scale):
    rel = ((local[0] - pivot[0]) * scale, (local[1] - pivot[1]) * scale,
           (local[2] - pivot[2]) * scale)
    d = _mv(R, rel)
    return (-(base[0] + pivot[0] + d[0]),
            base[1] + pivot[1] + d[1],
            base[2] + pivot[2] + d[2])


def _dirw(d, R):
    return _mv(_mirror_rot(R), d)


def _axis_of(d):
    dx, dy, dz = _norm(d)
    cx, cy = -dy, dx
    s = math.sqrt(cx * cx + cy * cy)
    if s < 1e-6:
        if dz < 0:
            return Vector3(1, 0, 0), 180.0
        return Vector3(0, 1, 0), 0.0
    return Vector3(cx / s, cy / s, 0.0), math.acos(cl(dz, -1.0, 1.0)) / DEG


def _capsule(sphere, a, b, thick, col, thick_b=None):
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-5:
        return
    axis, ang = _axis_of((dx, dy, dz))
    if thick_b is None:
        thick_b = thick
    draw_model_ex(sphere, Vector3((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5,
                                  (a[2] + b[2]) * 0.5),
                  axis, ang, Vector3(thick, thick_b, ln), col)


def _oriented(sphere, c, d, length, width, thick, col):
    axis, ang = _axis_of(d)
    draw_model_ex(sphere, Vector3(c[0], c[1], c[2]), axis, ang,
                  Vector3(width, thick, length), col)


def _flower(sphere, c, normal, size, bloom, spin, col, glows, count=6):
    n = _norm(normal)
    t1 = _cross(n, (0, 1, 0))
    if abs(t1[0]) + abs(t1[1]) + abs(t1[2]) < 1e-5:
        t1 = (1, 0, 0)
    t1 = _norm(t1)
    t2 = _norm(_cross(n, t1))
    for i in range(count):
        a = spin + i * math.tau / count
        d = (t1[0] * math.cos(a) + t2[0] * math.sin(a),
             t1[1] * math.cos(a) + t2[1] * math.sin(a),
             t1[2] * math.cos(a) + t2[2] * math.sin(a))
        spread = size * (0.18 + 0.34 * bloom)
        center = (c[0] + d[0] * spread + n[0] * size * 0.012,
                  c[1] + d[1] * spread + n[1] * size * 0.012,
                  c[2] + d[2] * spread + n[2] * size * 0.012)
        length = size * (0.32 + 0.58 * bloom)
        width = size * (0.24 + 0.12 * bloom)
        _oriented(sphere, center, d, length, width, max(0.004, size * 0.10), col)
    core = (c[0] + n[0] * size * 0.05, c[1] + n[1] * size * 0.05, c[2] + n[2] * size * 0.05)
    _oriented(sphere, core, n, size * (0.12 + 0.12 * bloom),
              size * (0.16 + 0.10 * bloom), size * 0.10, CORE)


def _draw_glows(glows):
    if not glows:
        return
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for c, rad, col in glows:
        if col.a > 2:
            draw_sphere(Vector3(c[0], c[1], c[2]), rad, col)
    end_blend_mode()
    rl_enable_depth_mask()


def _gun_bounds(wi):
    got = _BOUNDS.get(wi)
    if got is not None:
        return got
    zmin, zmax, ymin, ymax = 1e9, -1e9, 1e9, -1e9
    for p in VM[wi][0]:
        x, y, z, sx, sy, sz, col = p[:7]
        if col is GLOVE or col is SLEEVE:
            continue
        zmin = min(zmin, z - sz * 0.5)
        zmax = max(zmax, z + sz * 0.5)
        ymin = min(ymin, y - sy * 0.5)
        ymax = max(ymax, y + sy * 0.5)
    yc = (ymin + ymax) * 0.5
    rad = cl((ymax - ymin) * 0.42, 0.055, 0.095)
    got = (zmin, zmax, yc, rad)
    _BOUNDS[wi] = got
    return got


def _vine_local(wi, s, u, t, bounds):
    z0, z1, yc, rad = bounds
    phase = s * math.tau / 4.0 + wi * 0.85
    turns = 2.5 + s * 0.32
    ang = phase + u * turns * math.tau + t * 0.35 + 0.22 * math.sin(t * 0.8 + s * 1.7)
    rr = rad * (0.88 + 0.16 * math.sin(u * 6.0 + phase + t * 0.9))
    x = math.cos(ang) * rr
    y = yc + math.sin(ang) * rr * 0.85 + 0.018 * math.sin(u * 4.0 + t * 0.6 + s)
    z = z0 + (z1 - z0) * u
    return (x, y, z), ang


def draw_inspect(base, R, pivot, scale, t, k, wi, sphere):
    """Sarmasiklar buyur, govdeyi sarar ve tomurcuklar acar."""
    if k <= 0.01:
        return
    bounds = _gun_bounds(wi)
    z0, z1, yc, rad = bounds
    glows = []

    for s in range(4):
        grow = _grow(t, k, 0.10 + s * 0.10, 1.20)
        if grow <= 0.0:
            continue
        phase = s * math.tau / 4.0 + wi * 0.85
        prev = None
        steps = 30
        for j in range(steps + 1):
            u = j / float(steps)
            if u > grow:
                break
            local, ang = _vine_local(wi, s, u, t, bounds)
            world = _place(local, base, R, pivot, scale)
            if prev is not None:
                thick = (0.015 - 0.006 * u) * scale
                col = STEM if j % 3 else STEM_D
                _capsule(sphere, prev, world, thick, col)
            if j % 4 == 2 and u > 0.08:
                out = _norm((math.cos(ang), math.sin(ang) * 0.85, 0.35))
                ld = _dirw(out, R)
                lc = (world[0] + ld[0] * 0.028 * scale,
                      world[1] + ld[1] * 0.028 * scale,
                      world[2] + ld[2] * 0.028 * scale)
                _oriented(sphere, lc, ld, 0.070 * scale, 0.030 * scale,
                          0.006 * scale, LEAF if (j // 4) % 2 else LEAF_D)
            prev = world

        for fi, frac in enumerate((0.26, 0.52, 0.80)):
            bloom = _grow(t, k, 0.10 + s * 0.10 + frac * 1.20 + 0.22, 0.55)
            if bloom <= 0.0:
                continue
            local, ang = _vine_local(wi, s, frac, t, bounds)
            out = _norm((math.cos(ang), math.sin(ang) * 0.9, 0.38))
            center_local = (local[0] + out[0] * 0.025,
                            local[1] + out[1] * 0.025,
                            local[2] + out[2] * 0.025)
            center = _place(center_local, base, R, pivot, scale)
            normal = _dirw(out, R)
            size = (0.052 + 0.008 * ((s + fi) % 3)) * scale
            sway = bloom * (0.94 + 0.06 * math.sin(t * 2.3 + s + fi))
            col = PETALS[(s * 2 + fi) % len(PETALS)]
            _flower(sphere, center, normal, size, sway, t * (0.5 + 0.09 * s) + s * 1.3,
                    col, glows)

    # Govdenin ustunde acan buyuk cicek.
    hero = _grow(t, k, 1.20, 0.60)
    if hero > 0.0:
        hz = z0 + (z1 - z0) * 0.58
        hlocal = (0.0, yc + rad * 0.95, hz)
        center = _place(hlocal, base, R, pivot, scale)
        normal = _dirw((0.0, 1.0, 0.35), R)
        _flower(sphere, center, normal, 0.078 * scale, hero, t * 0.65 + 0.7,
                PETALS[1], glows, 7)

    # Havada suzulen yapraklar.
    for i in range(10):
        u = (t * 0.10 + i * 0.103) % 1.0
        a = t * 0.5 + i * 1.9
        local = (math.cos(a) * (rad + 0.04),
                 yc + math.sin(a * 1.3) * (rad + 0.03),
                 z0 + (z1 - z0) * u)
        world = _place(local, base, R, pivot, scale)
        d = _dirw((math.cos(a + 1.2), math.sin(a + 1.2) * 0.6, 0.5), R)
        _oriented(sphere, world, d, 0.045 * scale, 0.020 * scale, 0.004 * scale,
                  PETALS[i % len(PETALS)])

    # Polen isiklari.
    for i in range(22):
        u = (t * 0.18 + i * 0.047) % 1.0
        a = t * 0.6 + i * 2.4
        rr = rad + 0.02
        local = (math.cos(a) * rr, yc + math.sin(a * 1.4) * rr, z0 + (z1 - z0) * u)
        world = _place(local, base, R, pivot, scale)
        glows.append((world, (0.008 + 0.006 * math.sin(i * 1.7)) * scale,
                      C(GLOW.r, GLOW.g, GLOW.b, 110)))

    cworld = _place((0.0, yc, z0 + (z1 - z0) * 0.5), base, R, pivot, scale)
    glows.append((cworld, 0.045 * scale, C(GLOW.r, GLOW.g, GLOW.b, int(16 * k))))
    _draw_glows(glows)


def kill_burst(x, y, z):
    """Kill aninda cicek tarlasi ve savrulan yaprak patlamasi."""
    petals = []
    for _ in range(36):
        a = random.random() * math.tau
        elev = random.uniform(0.15, 1.25)
        sp = random.uniform(1.2, 3.6)
        petals.append([math.cos(a) * math.cos(elev) * sp,
                       math.sin(elev) * sp + 0.9,
                       math.sin(a) * math.cos(elev) * sp,
                       random.uniform(0.050, 0.105),
                       random.randrange(len(PETALS)),
                       random.uniform(-5.0, 5.0)])
    ground = []
    for i in range(10):
        ang = i * math.tau / 10.0 + random.uniform(-0.22, 0.22)
        dist = random.uniform(0.35, 1.15)
        ground.append([ang, dist, random.uniform(0.75, 1.30),
                       random.randrange(len(PETALS)), random.uniform(0.0, 0.25)])
    if len(g.flower_fx) > 5:
        g.flower_fx.pop(0)
    g.flower_fx.append({"t": 0.0, "x": x, "y": y, "z": z,
                        "petals": petals, "ground": ground,
                        "spin": random.random() * math.tau})


def update(dt):
    for b in g.flower_fx:
        b["t"] += dt
    g.flower_fx = [b for b in g.flower_fx if b["t"] < 2.9]


def draw_world(sphere):
    """Dunyada kill cicekleri: tarla, savrulan yapraklar ve merkez lotus."""
    if not g.flower_fx:
        return
    glows = []
    for b in g.flower_fx:
        age = b["t"]
        bx, by, bz = b["x"], b["y"], b["z"]
        fade = cl(1.0 - (age - 1.7) / 1.1, 0.0, 1.0)
        if fade <= 0.0:
            continue
        seed = b["spin"]

        for gi, (ang, dist, size, ci, delay) in enumerate(b["ground"]):
            a = ang + seed * 0.15
            gx = bx + math.cos(a) * dist
            gz = bz + math.sin(a) * dist
            bloom = _smooth(cl((age - 0.15 - delay) / 0.5, 0.0, 1.0)) * fade
            if bloom <= 0.0:
                continue
            sz = 0.070 * size
            gy = by + 0.06 + sz * 0.5 * bloom
            _capsule(sphere, (gx, by + 0.015, gz), (gx, gy, gz),
                     0.012 * size, STEM_D)
            normal = _norm((math.cos(a) * 0.35, 1.0, math.sin(a) * 0.35))
            _flower(sphere, (gx, gy, gz), normal, sz, bloom,
                    seed + gi * 1.4, PETALS[ci], glows)

        # Merkezde buyuk lotus: govdeye dolanan sarmasik + acilan cicek.
        bloom = _smooth(cl((age - 0.08) / 0.45, 0.0, 1.0)) * fade
        if bloom > 0.0:
            rise = cl(age / 0.7, 0.0, 1.0)
            topy = by + 0.15 + 0.90 * rise
            prev = (bx, by + 0.02, bz)
            for si in range(3):
                a = seed + si * 2.094
                mid = (bx + math.cos(a) * 0.10, by + 0.06 + (topy - by) * 0.55,
                       bz + math.sin(a) * 0.10)
                end = (bx + math.cos(a) * 0.02, topy, bz + math.sin(a) * 0.02)
                _capsule(sphere, prev, mid, 0.024, STEM_D,
                         0.016)
                _capsule(sphere, mid, end, 0.016, STEM, 0.010)
                if si == 1:
                    _oriented(sphere, mid, (math.cos(a), 0.4, math.sin(a)),
                              0.10 * bloom, 0.045 * bloom, 0.008, LEAF)
                prev = (end[0] * 0.35 + bx * 0.65, mid[1], end[2] * 0.35 + bz * 0.65)
            cc = (bx, topy + 0.04, bz)
            normal = (0.0, 0.30, 1.0)
            _flower(sphere, cc, normal, 0.22 * (1.0 + 0.12 * (1.0 - bloom)),
                    bloom, seed, PETALS[1], glows, 8)
            _flower(sphere, (cc[0], cc[1] - 0.03, cc[2] + 0.02),
                    (0.0, -0.15, 1.0), 0.13 * bloom, bloom, seed * 1.7,
                    PETALS[4], glows, 6)

        for pi, petal in enumerate(b["petals"]):
            vx, vy, vz, size, ci, spin = petal
            px = bx + vx * age
            pz = bz + vz * age
            py = by + 1.0 + vy * age - 2.4 * age * age * 0.5
            if py < by + 0.03:
                py = by + 0.03
            pf = cl(1.0 - (age - 1.3) / 1.2, 0.0, 1.0)
            if pf <= 0.0:
                continue
            d = _norm((vx + math.sin(age * spin + pi) * 0.6, vy - 1.6 * age,
                       vz + math.cos(age * spin + pi) * 0.6))
            _oriented(sphere, (px, py, pz), d, size * pf,
                      size * 0.42 * pf, 0.006, PETALS[ci])

        for i in range(18):
            a = seed + i * 0.83 + age * 1.8
            r = 0.18 + 0.42 * ((i * 0.37) % 1.0)
            py = by + 0.35 + ((age * 0.9 + i * 0.13) % 1.35)
            glows.append(((bx + math.cos(a) * r, py, bz + math.sin(a) * r),
                          0.018 + 0.010 * ((i * 0.29) % 1.0),
                          C(255, 150, 220, int(120 * fade))))

    # Yerdeki isik halkasi (additive).
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for b in g.flower_fx:
        age = b["t"]
        if age < 1.8:
            a = int(55 * cl(1.0 - age / 1.8, 0.0, 1.0))
            draw_circle_3d(Vector3(b["x"], b["y"] + 0.035, b["z"]),
                           0.35 + 0.75 * min(1.0, age / 0.6), Vector3(1, 0, 0),
                           90.0, C(GLOW.r, GLOW.g, GLOW.b, a))
    end_blend_mode()
    rl_enable_depth_mask()
    _draw_glows(glows)
