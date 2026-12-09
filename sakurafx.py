# -*- coding: utf-8 -*-
"""Sakura Vandal kaplamasi: savrulan kiraz cicegi yapraklari, ates ve kill VFX'i."""
import math
import random

from pyray import *

from config import C, cl
from state import g
from viewmodel import GLOVE, SLEEVE, VM

SKIN = "sakura"
BANNER = "SAKURA FIRTINASI"

PINK = C(255, 150, 205)
ROSE = C(255, 92, 160)
WHITE = C(255, 242, 248)
GREEN = C(150, 215, 160)
ACCENT = C(255, 150, 210)

_COLS = (PINK, ROSE, WHITE, GREEN)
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


def _petal(cube, c, axis, ang, size, col):
    draw_model_ex(cube, Vector3(c[0], c[1], c[2]), axis, ang,
                  Vector3(size[0], size[1], size[2]), col)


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
    rad = cl((ymax - ymin) * 0.52, 0.07, 0.11)
    got = (zmin, zmax, yc, rad)
    _BOUNDS[wi] = got
    return got


def shot_fx(x, y, z, dx, dz):
    if len(g.sakura_fx) > 17:
        g.sakura_fx.pop(0)
    g.sakura_fx.append({"kind": "shot", "t": 0.0, "x": x, "y": y, "z": z,
                        "dx": dx, "dz": dz, "seed": random.random() * math.tau})


def kill_burst(x, y, z):
    petals = []
    for i in range(38):
        a = random.random() * math.tau
        elev = random.uniform(0.0, 1.35)
        sp = random.uniform(0.8, 3.6)
        petals.append([math.cos(a) * math.cos(elev) * sp,
                       math.sin(elev) * sp + 1.4,
                       math.sin(a) * math.cos(elev) * sp,
                       random.uniform(0.020, 0.060),
                       random.uniform(-8.0, 8.0),
                       random.randrange(len(_COLS))])
    if len(g.sakura_fx) > 4:
        g.sakura_fx.pop(0)
    g.sakura_fx.append({"kind": "kill", "t": 0.0, "x": x, "y": y, "z": z,
                        "petals": petals, "seed": random.random() * math.tau})


def update(dt):
    for e in g.sakura_fx:
        e["t"] += dt
    g.sakura_fx = [e for e in g.sakura_fx
                   if e["t"] < (0.38 if e["kind"] == "shot" else 2.6)]


def draw_muzzle_fx(mpos, flash):
    k = cl(flash / 0.05, 0.0, 1.0)
    if k <= 0.0:
        return
    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(5):
        a = i * 1.2566 + get_time() * 6.0
        off = 0.03 + 0.04 * (i % 2)
        draw_cube(Vector3(mpos[0] + math.cos(a) * off,
                          mpos[1] + math.sin(a) * off, mpos[2] + 0.02),
                  0.035 * k, 0.010 * k, 0.050 * k,
                  C(_COLS[i % len(_COLS)].r, _COLS[i % len(_COLS)].g,
                    _COLS[i % len(_COLS)].b, int(200 * k)))
    draw_sphere(Vector3(mpos[0], mpos[1], mpos[2]), 0.06 + 0.05 * k,
                C(PINK.r, PINK.g, PINK.b, int(120 * k)))
    end_blend_mode()
    rl_enable_depth_test()
    rl_enable_depth_mask()


def draw_inspect(base, R, pivot, scale, t, k, wi, cube):
    if k <= 0.01:
        return
    z0, z1, yc, rad = _gun_bounds(wi)
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    glows = []
    for i in range(26):
        u = (i / 26.0 + t * 0.10) % 1.0
        ang = i * 2.1 + t * (0.8 + 0.12 * (i % 3))
        rr = rad + 0.035 + 0.030 * math.sin(t * 1.6 + i)
        local = (math.cos(ang) * rr, yc + math.sin(ang) * rr * 0.8,
                 z0 + (z1 - z0) * u)
        pos = _place(local, base, R, pivot, scale)
        size = (0.030 + 0.018 * (i % 3 == 0)) * scale
        col = _COLS[i % len(_COLS)]
        _petal(cube, pos, Vector3(0, 1, 0), (t * 120.0 + i * 41.0) % 360.0,
               (size, size * 0.32, size * 1.25),
               C(col.r, col.g, col.b, int(160 * k)))
        if i % 5 == 0:
            glows.append((pos, size * 1.5, C(ROSE.r, ROSE.g, ROSE.b, int(65 * k))))
    for i in range(12):
        life = (t * 0.24 + i * 0.083) % 1.0
        a = i * 2.4 + t * 0.4
        rr = rad + 0.06
        local = (math.cos(a) * rr, yc + 0.10 - life * 0.28,
                 z0 + (z1 - z0) * (0.5 + 0.38 * math.sin(life * math.pi)))
        pos = _place(local, base, R, pivot, scale)
        _petal(cube, pos, Vector3(1, 0, 0), t * 80.0 + i * 37.0,
               (0.024 * scale, 0.008 * scale, 0.032 * scale),
               C(WHITE.r, WHITE.g, WHITE.b, int(120 * k)))
    for c, r, col in glows:
        draw_sphere(Vector3(c[0], c[1], c[2]), r, col)
    end_blend_mode()
    rl_enable_depth_mask()


def draw_world(cube):
    if not g.sakura_fx:
        return
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for e in g.sakura_fx:
        t = e["t"]
        x, y, z = e["x"], e["y"], e["z"]
        if e["kind"] == "shot":
            fade = cl(1.0 - t / 0.38, 0.0, 1.0)
            if fade <= 0.0:
                continue
            dx, dz, seed = e["dx"], e["dz"], e["seed"]
            for i in range(7):
                u = i / 6.0
                px = x + dx * u * 0.6 + math.sin(t * 30.0 + i + seed) * 0.03
                pz = z + dz * u * 0.6 + math.cos(t * 25.0 + i) * 0.03
                py = y + 0.02 * math.sin(t * 20.0 + i)
                size = (0.018 + 0.020 * math.sin((u + t) * math.pi)) * fade
                col = _COLS[(i + int(seed)) % len(_COLS)]
                draw_cube(Vector3(px, py, pz), size * 1.4, size * 0.4, size * 1.8,
                          C(col.r, col.g, col.b, int(170 * fade)))
            continue
        age = t
        fade = cl(1.0 - (age - 1.6) / 1.0, 0.0, 1.0)
        if fade <= 0.0:
            continue
        seed = e["seed"]
        for i, (vx, vy, vz, size, spin, ci) in enumerate(e["petals"]):
            px = x + vx * age + math.sin(age * 2.0 + spin) * 0.10
            pz = z + vz * age + math.cos(age * 2.2 + spin) * 0.10
            py = y + 0.9 + vy * age - 2.2 * age * age * 0.5
            if py < y + 0.03:
                py = y + 0.03
            pf = cl(1.0 - (age - 1.3) / 1.3, 0.0, 1.0)
            if pf <= 0.0:
                continue
            col = _COLS[ci]
            _petal(cube, (px, py, pz), Vector3(0, 1, 0), (age * spin * 55.0) % 360.0,
                   (size * pf, size * 0.32 * pf, size * 1.3 * pf),
                   C(col.r, col.g, col.b, int(190 * pf)))
        for i in range(10):
            a = seed + i * math.tau / 10.0 + age * 1.5
            r = (0.20 + 0.18 * min(1.0, age)) * (1.0 - 0.25 * math.sin(age * 3.0 + i))
            draw_cube(Vector3(x + math.cos(a) * r,
                              y + 0.15 + 0.55 * min(1.0, age / 0.8) + 0.05 * math.sin(a * 2),
                              z + math.sin(a) * r),
                      0.020, 0.007, 0.028,
                      C(PINK.r, PINK.g, PINK.b, int(130 * fade)))
        if age < 1.7:
            a = int(55 * cl(1.0 - age / 1.7, 0.0, 1.0))
            draw_circle_3d(Vector3(x, y + 0.04, z), 0.25 + 0.85 * min(1.0, age / 0.5),
                           Vector3(1, 0, 0), 90.0, C(PINK.r, PINK.g, PINK.b, a))
        draw_sphere(Vector3(x, y + 1.0, z), (0.08 + 0.14 * math.sin(age * 4.0)) * fade,
                    C(WHITE.r, WHITE.g, WHITE.b, int(90 * fade)))
    end_blend_mode()
    rl_enable_depth_mask()
