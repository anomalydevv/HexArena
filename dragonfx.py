# -*- coding: utf-8 -*-
"""Ejder Nefesi kaplamasi: alevli ejder kanatlari, ates ve kill VFX'i."""
import math
import random

from pyray import *

from config import C, cl
from state import g
from viewmodel import GLOVE, SLEEVE, VM

SKIN = "dragon"
BANNER = "EJDER UYANDI"

FIRE = C(255, 120, 35)
GOLD = C(255, 210, 90)
EMBER = C(255, 70, 20)
DEEP = C(140, 26, 6)
WHITE = C(255, 248, 220)
ACCENT = C(255, 120, 40)

_COLS = (FIRE, GOLD, EMBER, WHITE)
EVENTS = []
_BOUNDS = {}


def _mv(m, v):
    return (m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
            m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
            m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2])


def _place(local, base, R, pivot, scale):
    rel = ((local[0] - pivot[0]) * scale, (local[1] - pivot[1]) * scale,
           (local[2] - pivot[2]) * scale)
    d = _mv(R, rel)
    return (-(base[0] + pivot[0] + d[0]),
            base[1] + pivot[1] + d[1],
            base[2] + pivot[2] + d[2])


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
    rad = cl((ymax - ymin) * 0.55, 0.07, 0.12)
    got = (zmin, zmax, yc, rad)
    _BOUNDS[wi] = got
    return got


def _ember_burst(x, y, z, n=48):
    out = []
    for _ in range(n):
        a = random.random() * math.tau
        elev = random.uniform(0.0, 1.45)
        sp = random.uniform(0.8, 4.2)
        out.append([math.cos(a) * math.cos(elev) * sp,
                    math.sin(elev) * sp + 1.6,
                    math.sin(a) * math.cos(elev) * sp,
                    random.uniform(0.02, 0.07),
                    random.uniform(-7.0, 7.0),
                    random.randrange(len(_COLS))])
    return out


def shot_fx(x, y, z, dx, dz):
    if len(EVENTS) > 16:
        EVENTS.pop(0)
    EVENTS.append({"kind": "shot", "t": 0.0, "x": x, "y": y, "z": z,
                   "dx": dx, "dz": dz, "seed": random.random() * math.tau})


def kill_burst(x, y, z, ang=0.0):
    if len(EVENTS) > 4:
        EVENTS.pop(0)
    EVENTS.append({"kind": "kill", "t": 0.0, "x": x, "y": y, "z": z,
                   "ang": ang,
                   "embers": _ember_burst(x, y, z),
                   "seed": random.random() * math.tau})


def update(dt):
    for e in EVENTS:
        e["t"] += dt
    EVENTS[:] = [e for e in EVENTS
                 if e["t"] < (0.40 if e["kind"] == "shot" else 2.7)]


def draw_muzzle_fx(mpos, flash):
    k = cl(flash / 0.05, 0.0, 1.0)
    if k <= 0.0:
        return
    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(7):
        a = i * 0.897 + get_time() * 8.0
        off = 0.03 + 0.05 * (i % 3)
        draw_cube(Vector3(mpos[0] + math.cos(a) * off,
                          mpos[1] + math.sin(a) * off,
                          mpos[2] + 0.02),
                  0.040 * k, 0.014 * k, 0.065 * k,
                  C(_COLS[i % 4].r, _COLS[i % 4].g, _COLS[i % 4].b,
                    int(210 * k)))
    draw_sphere(Vector3(mpos[0], mpos[1], mpos[2]), 0.075 + 0.05 * k,
                C(FIRE.r, FIRE.g, FIRE.b, int(140 * k)))
    draw_sphere(Vector3(mpos[0], mpos[1], mpos[2]), 0.035 + 0.02 * k,
                C(WHITE.r, WHITE.g, WHITE.b, int(180 * k)))
    end_blend_mode()
    rl_enable_depth_test()
    rl_enable_depth_mask()


def draw_inspect(base, R, pivot, scale, t, k, wi, cube):
    if k <= 0.01:
        return
    z0, z1, yc, rad = _gun_bounds(wi)
    anchor = _place((0.0, yc + 0.02, z0 + (z1 - z0) * 0.58),
                    base, R, pivot, scale)
    ds = 0.28
    grow = _smooth(cl(t / 0.9, 0.0, 1.0))

    def dragon_place(lx, ly, lz):
        return (anchor[0] + 0.10 + lx * ds,
                anchor[1] + ly * ds + 0.02,
                anchor[2] - lz * ds)

    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    # govde boyunca kor damarlari
    for i in range(14):
        u = i / 13.0
        a = i * 2.1 + t * 1.1
        local = (math.cos(a) * rad * 0.7,
                 yc + math.sin(a) * rad * 0.5,
                 z0 + (z1 - z0) * u)
        pos = _place(local, base, R, pivot, scale)
        draw_cube(Vector3(pos[0], pos[1], pos[2]), 0.020 * scale,
                  0.014 * scale, 0.030 * scale,
                  C(EMBER.r, EMBER.g, EMBER.b, int(120 * k)))
    # yukselen kivilcimlar
    for i in range(20):
        life = (t * 0.34 + i * 0.05) % 1.0
        a = i * 2.4 + t * 0.5
        local = (math.cos(a) * rad * 1.2,
                 yc + 0.12 - life * 0.38,
                 z0 + (z1 - z0) * (0.2 + 0.7 * ((i * 0.37) % 1.0)))
        pos = _place(local, base, R, pivot, scale)
        env = math.sin(life * math.pi)
        col = _COLS[i % 4]
        draw_cube(Vector3(pos[0], pos[1], pos[2]), 0.016 * scale,
                  0.024 * scale, 0.016 * scale,
                  C(col.r, col.g, col.b, int(150 * env * k)))
    # ejder gozu cekirdegi (namluya yakin)
    eye = _place((0.0, yc + 0.04, z1 - 0.02), base, R, pivot, scale)
    draw_sphere(Vector3(eye[0], eye[1], eye[2]), 0.045 * scale,
                C(FIRE.r, FIRE.g, FIRE.b, int(150 * k)))
    draw_sphere(Vector3(eye[0], eye[1], eye[2]), 0.018 * scale,
                C(WHITE.r, WHITE.g, WHITE.b, int(220 * k)))
    end_blend_mode()
    _draw_full_dragon(dragon_place, t, k, 1.7, grow, ds)
    rl_enable_depth_mask()


def draw_world(cube):
    if not EVENTS:
        return
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for e in EVENTS:
        t = e["t"]
        x, y, z = e["x"], e["y"], e["z"]
        if e["kind"] == "shot":
            fade = cl(1.0 - t / 0.40, 0.0, 1.0)
            if fade <= 0.0:
                continue
            dx, dz, seed = e["dx"], e["dz"], e["seed"]
            for i in range(8):
                u = i / 7.0
                px = x + dx * u * 0.6 + math.sin(t * 26.0 + i + seed) * 0.03
                pz = z + dz * u * 0.6 + math.cos(t * 22.0 + i) * 0.03
                py = y + 0.03 * math.sin(t * 17.0 + i)
                size = (0.018 + 0.022 * math.sin((u + t) * math.pi)) * fade
                col = _COLS[(i + int(seed)) % len(_COLS)]
                draw_cube(Vector3(px, py, pz), size * 1.2, size * 0.4,
                          size * 1.5, C(col.r, col.g, col.b, int(180 * fade)))
            continue
        age = t
        fade = cl(1.0 - (age - 1.7) / 1.0, 0.0, 1.0)
        if fade <= 0.0:
            continue
        seed = e["seed"]
        for i, (vx, vy, vz, size, spin, ci) in enumerate(e["embers"]):
            px = x + vx * age + math.sin(age * 2.2 + spin) * 0.10
            pz = z + vz * age + math.cos(age * 2.4 + spin) * 0.10
            py = y + 0.8 + vy * age - 2.2 * age * age * 0.5
            if py < y + 0.03:
                py = y + 0.03
            pf = cl(1.0 - (age - 1.5) / 1.2, 0.0, 1.0)
            if pf <= 0.0:
                continue
            col = _COLS[ci]
            draw_cube(Vector3(px, py, pz), size * pf, size * 0.45 * pf,
                      size * 1.2 * pf,
                      C(col.r, col.g, col.b, int(190 * pf)))
        for i in range(18):
            life = (age * 0.9 + i * 0.055) % 1.0
            a = seed + i * math.tau / 18.0 + age * 0.8
            r = (0.18 + 0.25 * life) * (1.0 - 0.3 * math.sin(age * 3.0 + i))
            draw_cube(Vector3(x + math.cos(a) * r,
                              y + 0.12 + life * 1.9,
                              z + math.sin(a) * r),
                      0.035, 0.10, 0.035,
                      C(FIRE.r if i % 2 else GOLD.r,
                        FIRE.g if i % 2 else GOLD.g,
                        FIRE.b if i % 2 else GOLD.b,
                        int(140 * math.sin(life * math.pi) * fade)))
        if age < 1.9:
            a = int(80 * cl(1.0 - age / 1.9, 0.0, 1.0))
            draw_circle_3d(Vector3(x, y + 0.04, z), 0.30 + 1.05 * min(1.0, age / 0.5),
                           Vector3(1, 0, 0), 90.0,
                           C(FIRE.r, FIRE.g, FIRE.b, a))
    end_blend_mode()
    rl_enable_depth_mask()
    # tam ejder normal karisimla (net siluet)
    rl_disable_depth_mask()
    for e in EVENTS:
        if e["kind"] != "kill":
            continue
        age = e["t"]
        fade = cl(1.0 - (age - 1.7) / 1.0, 0.0, 1.0)
        if fade <= 0.0:
            continue
        x, y, z, seed = e["x"], e["y"], e["z"], e["seed"]
        ang = e.get("ang", 0.0)
        fx, fz = math.sin(ang), math.cos(ang)
        rxg, rzg = math.cos(ang), -math.sin(ang)
        grow = _smooth(cl(age / 0.8, 0.0, 1.0))

        def dragon_place(lx, ly, lz, x=x, y=y, z=z, rxg=rxg, rzg=rzg,
                         fx=fx, fz=fz):
            return (x + rxg * lx + fx * lz,
                    y + 0.9 + ly,
                    z + rzg * lx + fz * lz)

        _draw_full_dragon(dragon_place, age, fade, seed, grow, 1.12)
    rl_enable_depth_mask()


def _draw_full_dragon(place, t, k, seed, grow, scale):
    """Yerel koordinatlarda tam ejder: govde, kanatlar, kafa, bacaklar."""
    if k <= 0.01 or grow <= 0.01:
        return
    g = cl(grow, 0.0, 1.0)
    ak = k * min(1.0, g * 1.6)
    n = 15
    pts = []
    for i in range(n):
        f = i / (n - 1.0)
        lx = 0.26 * math.sin(f * 5.0 + t * 2.2 + seed) * (0.25 + 0.75 * f) * g
        ly = (0.10 + 0.85 * f + 0.16 * math.sin(f * 8.0 + t * 3.4 + seed)) * g
        lz = (-1.05 + 1.75 * f) * g
        pts.append((lx, ly, lz))
    # govde
    for i in range(n - 1):
        a, b = pts[i], pts[i + 1]
        cx = (a[0] + b[0]) * 0.5
        cy = (a[1] + b[1]) * 0.5
        cz = (a[2] + b[2]) * 0.5
        w = (0.055 + 0.070 * (i / (n - 1.0))) * scale
        col = FIRE if i % 3 else GOLD
        pos = place(cx, cy, cz)
        draw_cube(Vector3(pos[0], pos[1], pos[2]), w * 1.9, w * 1.25, w * 2.2,
                  Color(col.r, col.g, col.b, int(165 * ak)))
    # parlayan bogumlar
    for i in range(1, n - 1, 3):
        pos = place(pts[i][0], pts[i][1], pts[i][2])
        draw_sphere(Vector3(pos[0], pos[1], pos[2]), 0.045 * scale * (0.6 + g),
                    Color(WHITE.r, WHITE.g, WHITE.b, int(80 * ak)))
    # kanatlar (on govdeye yakin)
    wi = max(1, int(0.74 * (n - 1)))
    bx, by, bz = pts[wi]
    for side in (-1, 1):
        for i in range(7):
            u = i / 6.0
            flap = 0.10 * math.sin(t * 4.0 + u * 3.2 + (0 if side < 0 else 1.5))
            wx = bx + side * (0.16 + 0.62 * u * u) * g
            wy = by + (0.14 + 0.34 * u + flap) * g
            wz = bz - 0.10 - 0.34 * u * g
            pos = place(wx, wy, wz)
            size = (0.16 - 0.09 * u) * scale
            col = FIRE if i % 2 else GOLD
            draw_cube(Vector3(pos[0], pos[1], pos[2]), size * 0.6,
                      size * 1.8, size * 0.35,
                      Color(col.r, col.g, col.b, int((170 - 90 * u) * ak)))
    # bacaklar
    for f in (0.34, 0.55):
        idx = min(n - 2, int(f * (n - 1)))
        lx, ly, lz = pts[idx]
        for side in (-1, 1):
            pos = place(lx + side * 0.14 * g, ly - 0.20 * g, lz + 0.05 * g)
            draw_cube(Vector3(pos[0], pos[1], pos[2]), 0.07 * scale,
                      0.28 * scale, 0.07 * scale,
                      Color(EMBER.r, EMBER.g, EMBER.b, int(130 * ak)))
    # kafa
    hx, hy, hz = pts[-1]
    hp = place(hx, hy, hz)
    draw_cube(Vector3(hp[0], hp[1], hp[2]), 0.30 * scale, 0.27 * scale,
              0.32 * scale, Color(FIRE.r, FIRE.g, FIRE.b, int(215 * ak)))
    sp = place(hx, hy - 0.03 * g, hz + 0.20 * g)
    draw_cube(Vector3(sp[0], sp[1], sp[2]), 0.20 * scale, 0.13 * scale,
              0.22 * scale, Color(GOLD.r, GOLD.g, GOLD.b, int(230 * ak)))
    jp = place(hx, hy - 0.13 * g, hz + 0.10 * g)
    draw_cube(Vector3(jp[0], jp[1], jp[2]), 0.18 * scale, 0.08 * scale,
              0.18 * scale, Color(EMBER.r, EMBER.g, EMBER.b, int(190 * ak)))
    for side in (-1, 1):
        ep = place(hx + side * 0.10 * g, hy + 0.07 * g, hz + 0.10 * g)
        draw_cube(Vector3(ep[0], ep[1], ep[2]), 0.045 * scale, 0.045 * scale,
                  0.045 * scale, Color(WHITE.r, WHITE.g, WHITE.b, int(255 * ak)))
        hp2 = place(hx + side * 0.13 * g, hy + 0.20 * g, hz - 0.06 * g)
        draw_cube(Vector3(hp2[0], hp2[1], hp2[2]), 0.055 * scale,
                  0.22 * scale, 0.055 * scale,
                  Color(GOLD.r, GOLD.g, GOLD.b, int(210 * ak)))
    gp = place(hx, hy + 0.04 * g, hz)
    draw_sphere(Vector3(gp[0], gp[1], gp[2]), 0.13 * scale,
                Color(FIRE.r, FIRE.g, FIRE.b, int(90 * ak)))



def _smooth(k):
    k = cl(k, 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)



def blade_fx(base, tip, t, k, attack):
    """Ejder kilici ates aurosi: bicak boyunca kor ve alev kivilcimlari."""
    if k <= 0.01:
        return
    boost = 1.0 if attack > 0.5 else 0.35
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    n = 14
    for i in range(n):
        f = i / (n - 1.0)
        px = base[0] + (tip[0] - base[0]) * f + 0.010 * math.sin(t * 9.0 + i * 1.7)
        py = base[1] + (tip[1] - base[1]) * f + 0.010 * math.cos(t * 8.0 + i)
        pz = base[2] + (tip[2] - base[2]) * f + 0.010 * math.sin(t * 7.0 + i * 2.1)
        pulse = 0.5 + 0.5 * math.sin(t * 10.0 + i * 0.9)
        size = (0.010 + 0.014 * boost) * (0.7 + 0.5 * pulse)
        col = FIRE if i % 3 else GOLD
        draw_cube(Vector3(px, py, pz), size, size * 1.4, size,
                  Color(col.r, col.g, col.b,
                        int((55 + 120 * boost) * k * (0.4 + 0.6 * pulse))))
    for i in range(8):
        seed = (i * 0.61803398875) % 1.0
        life = (t * (0.8 + 0.5 * seed) + seed) % 1.0
        f = (seed + life * 0.5) % 1.0
        px = base[0] + (tip[0] - base[0]) * f
        py = base[1] + (tip[1] - base[1]) * f + life * 0.10
        pz = base[2] + (tip[2] - base[2]) * f
        env = math.sin(life * math.pi)
        col = _COLS[i % 4]
        draw_cube(Vector3(px, py, pz), 0.012, 0.020, 0.012,
                  Color(col.r, col.g, col.b,
                        int((70 + 100 * boost) * env * k)))
    draw_sphere(Vector3(tip[0], tip[1], tip[2]),
                (0.008 + 0.010 * boost) * k,
                Color(WHITE.r, WHITE.g, WHITE.b, int((45 + 70 * boost) * k)))
    end_blend_mode()
    rl_enable_depth_mask()

