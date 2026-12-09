# -*- coding: utf-8 -*-
"""Asil/Prime kaplama VFX'i: mor-altin enerji, kristal iz ve bitirici isik sutunu."""
import math
import random

from pyray import *

from config import C, cl
from state import g
from viewmodel import GLOVE, SLEEVE, VM
import weaponskin

SKIN = "prime"
BANNER = "ASIL HUKUM"

GOLD = C(255, 215, 0)
PURPLE = C(157, 0, 255)
VIOLET = C(198, 120, 255)
PEARL = C(255, 250, 255)
DEEP = C(52, 12, 88)

_COLS = (GOLD, PURPLE, VIOLET, PEARL)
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
    got = (zmin, zmax, (ymin + ymax) * 0.5, cl((ymax - ymin) * 0.52, 0.07, 0.12))
    _BOUNDS[wi] = got
    return got


def shot_fx(x, y, z, dx, dz):
    if len(g.prime_fx) > 16:
        g.prime_fx.pop(0)
    g.prime_fx.append({"kind": "shot", "t": 0.0, "x": x, "y": y, "z": z,
                       "dx": dx, "dz": dz, "seed": random.random() * math.tau})


def kill_burst(x, y, z):
    cfg = weaponskin.PRIME
    crystals = []
    for i in range(cfg.crystal_count):
        a = random.random() * math.tau
        elev = random.uniform(0.1, 1.4)
        sp = random.uniform(0.7, 3.8)
        crystals.append([math.cos(a) * math.cos(elev) * sp,
                         math.sin(elev) * sp + 1.8,
                         math.sin(a) * math.cos(elev) * sp,
                         random.uniform(0.035, 0.105),
                         random.uniform(-9.0, 9.0),
                         random.randrange(len(_COLS))])
    if len(g.prime_fx) > 4:
        g.prime_fx.pop(0)
    g.prime_fx.append({"kind": "kill", "t": 0.0, "x": x, "y": y, "z": z,
                       "crystals": crystals, "seed": random.random() * math.tau})


def update(dt):
    for e in g.prime_fx:
        e["t"] += dt
    g.prime_fx = [e for e in g.prime_fx
                  if e["t"] < (0.40 if e["kind"] == "shot" else 2.8)]


def draw_muzzle_fx(mpos, flash):
    k = cl(flash / 0.05, 0.0, 1.0)
    if k <= 0.0:
        return
    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    t = get_time()
    radius = weaponskin.PRIME.muzzle_radius
    for i in range(6):
        a = i * math.tau / 6.0 + t * 7.0
        d = radius * 0.45 + 0.05 * k
        draw_cube(Vector3(mpos[0] + math.cos(a) * d,
                          mpos[1] + math.sin(a) * d, mpos[2] + 0.02),
                  0.045 * k, 0.012 * k, 0.055 * k,
                  C(GOLD.r, GOLD.g, GOLD.b, int(210 * k)))
    draw_sphere(Vector3(mpos[0], mpos[1], mpos[2] + 0.01),
                radius * 0.95 + 0.05 * k,
                C(PURPLE.r, PURPLE.g, PURPLE.b, int(170 * k)))
    draw_sphere(Vector3(mpos[0], mpos[1], mpos[2] + 0.01),
                radius * 0.48 + 0.03 * k,
                C(PEARL.r, PEARL.g, PEARL.b, int(150 * k)))
    end_blend_mode()
    rl_enable_depth_test()
    rl_enable_depth_mask()


def draw_inspect(base, R, pivot, scale, t, k, wi, cube):
    if k <= 0.01:
        return
    z0, z1, yc, rad = _gun_bounds(wi)
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    # Mor enerji cekirdegi govde boyunca akar.
    for i in range(22):
        u = (i / 22.0 + t * 0.11) % 1.0
        a = i * 2.1 + t * 0.9
        rr = rad + 0.02 + 0.02 * math.sin(t * 1.8 + i)
        local = (math.cos(a) * rr, yc + math.sin(a) * rr * 0.7,
                 z0 + (z1 - z0) * u)
        pos = _place(local, base, R, pivot, scale)
        col = _COLS[i % len(_COLS)]
        size = (0.022 + 0.012 * (i % 3 == 0)) * scale
        draw_cube(Vector3(pos[0], pos[1], pos[2]), size, size * 0.45, size * 1.5,
                  C(col.r, col.g, col.b, int(150 * k)))
    # Altin hale.
    for i in range(3):
        local = (0.0, yc, z0 + (z1 - z0) * 0.5)
        pos = _place(local, base, R, pivot, scale)
        draw_circle_3d(Vector3(pos[0], pos[1], pos[2] + 0.02),
                       (0.16 + i * 0.07) * scale, Vector3(1, 0, 0), 90.0,
                       C(GOLD.r, GOLD.g, GOLD.b, int(45 * k)))
    end_blend_mode()
    rl_enable_depth_mask()


def blade_tip(tip, t, attack):
    """Bicak ucunda mor kristal parlamasi + altin kivilcimlar."""
    if attack <= 0.0:
        attack = 0.15
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(7):
        a = i * 1.3 + t * (8.0 + attack * 12.0)
        r = 0.018 + 0.012 * attack
        draw_cube(Vector3(tip[0] + math.cos(a) * r,
                          tip[1] + math.sin(a) * r,
                          tip[2] + 0.012 * math.sin(a * 1.7)),
                  0.010, 0.010, 0.022,
                  C(_COLS[i % len(_COLS)].r, _COLS[i % len(_COLS)].g,
                    _COLS[i % len(_COLS)].b, 190))
    draw_sphere(Vector3(tip[0], tip[1], tip[2]), 0.035 + 0.02 * attack,
                C(PURPLE.r, PURPLE.g, PURPLE.b, 150))
    end_blend_mode()
    rl_enable_depth_mask()


def draw_world(cube):
    if not g.prime_fx:
        return
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for e in g.prime_fx:
        t = e["t"]
        x, y, z = e["x"], e["y"], e["z"]
        seed = e["seed"]
        if e["kind"] == "shot":
            fade = cl(1.0 - t / 0.40, 0.0, 1.0)
            if fade <= 0.0:
                continue
            for i in range(6):
                u = i / 5.0
                px = x + e["dx"] * u * 0.7 + math.sin(t * 26.0 + i + seed) * 0.02
                pz = z + e["dz"] * u * 0.7 + math.cos(t * 22.0 + i) * 0.02
                py = y + 0.01 * math.sin(t * 18.0 + i)
                col = _COLS[i % len(_COLS)]
                draw_cube(Vector3(px, py, pz), 0.014 * fade, 0.006, 0.018 * fade,
                          C(col.r, col.g, col.b, int(180 * fade)))
            continue
        fade = cl(1.0 - (t - 1.9) / 0.9, 0.0, 1.0)
        if fade <= 0.0:
            continue
        # Gokten inen altin-mor isik sutunu.
        descend = cl(t / 0.35, 0.0, 1.0)
        top = y + weaponskin.PRIME.pillar_height * descend
        col = PURPLE if int(t * 12.0) % 2 else GOLD
        w = 0.52 + 0.10 * math.sin(t * 8.0 + seed)
        draw_cube(Vector3(x, (y + top) * 0.5, z), w,
                  max(0.05, top - y) * 0.5, w,
                  C(col.r, col.g, col.b, int(85 * fade)))
        draw_cube(Vector3(x, (y + top) * 0.5, z),
                  0.20, max(0.05, top - y) * 0.5, 0.20,
                  C(PEARL.r, PEARL.g, PEARL.b, int(160 * fade)))
        for side in (-1.0, 1.0):
            draw_cube(Vector3(x + side * 0.34, (y + top) * 0.5, z),
                      0.055, max(0.05, top - y) * 0.5, 0.055,
                      C(GOLD.r, GOLD.g, GOLD.b, int(120 * fade)))
        # Dagitilan kristal parcaciklari.
        for vx, vy, vz, size, spin, ci in e["crystals"]:
            px = x + vx * t
            pz = z + vz * t
            py = y + 0.9 + vy * t - 2.4 * t * t
            if py < y + 0.04:
                py = y + 0.04
            cf = cl(1.0 - (t - 1.4) / 1.4, 0.0, 1.0)
            if cf <= 0.0:
                continue
            c = _COLS[ci]
            draw_cube(Vector3(px, py, pz), size * cf, size * 0.6 * cf,
                      size * 1.7 * cf, C(c.r, c.g, c.b, int(200 * cf)))
        # Zemin halkasi.
        if t < 1.9:
            a = int(140 * cl(1.0 - t / 1.9, 0.0, 1.0))
            draw_circle_3d(Vector3(x, y + 0.04, z),
                           0.25 + 1.25 * min(1.0, t / 0.55),
                           Vector3(1, 0, 0), 90.0,
                           C(GOLD.r, GOLD.g, GOLD.b, a))
    end_blend_mode()
    rl_enable_depth_mask()
