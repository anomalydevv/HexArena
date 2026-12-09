# -*- coding: utf-8 -*-
"""Anomaly Vandal kaplamasi efektleri: glitch ates izi, boyut kirilmasi kill VFX'i."""
import math
import random

from pyray import *

from config import C, cl
from state import g
from viewmodel import GLOVE, SLEEVE, VM

SKIN = "anomaly"
BANNER = "BOYUT KIRILDI"

ACCENT = C(198, 96, 255)
PURPLE = C(178, 86, 255)
VIOLET = C(226, 146, 255)
WHITE = C(245, 240, 255)
BLUE = C(96, 190, 255)

_SHARD_COLS = (PURPLE, VIOLET, WHITE, BLUE)
_BOUNDS = {}


def _smooth(k):
    k = cl(k, 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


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


def _shard(cube, c, axis, ang, size, col):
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
    rad = cl((ymax - ymin) * 0.46, 0.06, 0.105)
    got = (zmin, zmax, yc, rad)
    _BOUNDS[wi] = got
    return got


def shot_fx(x, y, z, dx, dz):
    if len(g.anomaly_fx) > 17:
        g.anomaly_fx.pop(0)
    g.anomaly_fx.append({"kind": "shot", "t": 0.0, "x": x, "y": y, "z": z,
                         "dx": dx, "dz": dz, "seed": random.random() * math.tau})


def kill_burst(x, y, z):
    shards = []
    for i in range(32):
        a = random.random() * math.tau
        elev = random.uniform(-0.15, 1.25)
        sp = random.uniform(1.4, 5.6)
        shards.append([math.cos(a) * math.cos(elev) * sp,
                       math.sin(elev) * sp,
                       math.sin(a) * math.cos(elev) * sp,
                       random.uniform(0.030, 0.085),
                       random.uniform(-7.0, 7.0),
                       random.randrange(len(_SHARD_COLS))])
    rings = []
    for i in range(14):
        rings.append([random.random() * math.tau, random.uniform(0.18, 0.65),
                      random.uniform(0.35, 0.85), random.uniform(0.0, 0.35)])
    if len(g.anomaly_fx) > 4:
        g.anomaly_fx.pop(0)
    g.anomaly_fx.append({"kind": "kill", "t": 0.0, "x": x, "y": y, "z": z,
                         "shards": shards, "rings": rings,
                         "seed": random.random() * math.tau})


def update(dt):
    for e in g.anomaly_fx:
        e["t"] += dt
    g.anomaly_fx = [e for e in g.anomaly_fx
                    if e["t"] < (0.38 if e["kind"] == "shot" else 2.5)]


def draw_muzzle_fx(mpos, flash):
    k = cl(flash / 0.05, 0.0, 1.0)
    if k <= 0.0:
        return
    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(4):
        off = 0.035 + 0.030 * ((i * 0.37) % 1.0)
        sz = (0.020 + 0.018 * ((i * 0.61) % 1.0)) * (0.6 + 0.8 * k)
        draw_cube(Vector3(mpos[0], mpos[1], mpos[2] + off * 0.4),
                  sz, sz * 0.35, sz * 0.9,
                  C(PURPLE.r, PURPLE.g, PURPLE.b, int(220 * k)))
    draw_cube(Vector3(mpos[0], mpos[1], mpos[2]), 0.10 * k, 0.05 * k, 0.16 * k,
              C(WHITE.r, WHITE.g, WHITE.b, int(235 * k)))
    draw_sphere(Vector3(mpos[0], mpos[1], mpos[2]), 0.07 + 0.06 * k,
                C(ACCENT.r, ACCENT.g, ACCENT.b, int(150 * k)))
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
    for i in range(22):
        u = (i / 22.0 + t * 0.16) % 1.0
        a = t * (1.8 + (i % 4) * 0.22) + i * 0.91 + k * 0.6
        rr = rad + 0.038 + 0.014 * math.sin(t * 2.6 + i * 1.7)
        local = (math.cos(a) * rr, yc + math.sin(a) * rr * 0.82, z0 + (z1 - z0) * u)
        world = _place(local, base, R, pivot, scale)
        s = (0.014 + 0.011 * abs(math.sin(i * 1.31 + t))) * scale
        col = _SHARD_COLS[i % len(_SHARD_COLS)]
        _shard(cube, world, Vector3(0, 1, 0), (t * 220.0 + i * 47.0) % 360.0,
               (s, s * 0.45, s * 0.75),
               C(col.r, col.g, col.b, int(170 * k)))
        if i % 5 == 0:
            glows.append((world, s * 1.8, C(ACCENT.r, ACCENT.g, ACCENT.b, int(90 * k))))
    for side in (-1, 1):
        local = (side * (rad + 0.03), yc + 0.04,
                 z0 + (z1 - z0) * (0.5 + 0.34 * math.sin(t * 0.7 + side)))
        world = _place(local, base, R, pivot, scale)
        h = (0.14 + 0.05 * math.sin(t * 2.1 + side)) * scale
        _shard(cube, world, Vector3(0, 1, 0), (t * 160.0 * side) % 360.0,
               (0.018 * scale, h, 0.018 * scale),
               C(VIOLET.r, VIOLET.g, VIOLET.b, int(150 * k)))
    cworld = _place((0.0, yc, z0 + (z1 - z0) * 0.5), base, R, pivot, scale)
    glows.append((cworld, 0.055 * scale, C(ACCENT.r, ACCENT.g, ACCENT.b, int(20 * k))))
    for c, r, col in glows:
        draw_sphere(Vector3(c[0], c[1], c[2]), r, col)
    end_blend_mode()
    rl_enable_depth_mask()


def draw_world(cube):
    if not g.anomaly_fx:
        return
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for e in g.anomaly_fx:
        t = e["t"]
        x, y, z = e["x"], e["y"], e["z"]
        if e["kind"] == "shot":
            fade = cl(1.0 - t / 0.38, 0.0, 1.0)
            if fade <= 0.0:
                continue
            dx, dz, seed = e["dx"], e["dz"], e["seed"]
            for i in range(8):
                u = i / 7.0
                jitter = math.sin(t * 52.0 + i * 2.3 + seed) * 0.030 * (1.0 - fade)
                px = x + dx * u * 0.85 + jitter
                py = y + 0.012 * math.sin(i * 1.7 + t * 30.0)
                pz = z + dz * u * 0.85 - jitter
                s = (0.010 + 0.028 * math.sin((u + t * 2.2) * math.pi)) * fade
                col = _SHARD_COLS[(i + int(seed * 3)) % len(_SHARD_COLS)]
                draw_cube(Vector3(px, py, pz), s, s * 0.55, s * 0.8,
                          C(col.r, col.g, col.b, int(180 * fade)))
            continue
        age = t
        fade = cl(1.0 - (age - 1.55) / 0.95, 0.0, 1.0)
        if fade <= 0.0:
            continue
        seed = e["seed"]
        rise = cl(age / 0.45, 0.0, 1.0)
        pulse = 0.5 + 0.5 * math.sin(age * 15.0 + seed)
        for gi, (ang, dist, size, delay) in enumerate(e["rings"]):
            bloom = _smooth(cl((age - 0.06 - delay) / 0.42, 0.0, 1.0)) * fade
            if bloom <= 0.0:
                continue
            a = ang + seed * 0.2
            gx = x + math.cos(a) * dist
            gz = z + math.sin(a) * dist
            gy = y + 0.035 + 0.10 * bloom
            h = 0.12 * size * bloom
            draw_cube(Vector3(gx, gy, gz), 0.022 * size, h, 0.022 * size,
                      C(PURPLE.r, PURPLE.g, PURPLE.b, int(165 * bloom)))
            if gi % 4 == 0:
                draw_sphere(Vector3(gx, gy + h * 0.5, gz), 0.035 * size,
                            C(VIOLET.r, VIOLET.g, VIOLET.b, int(80 * bloom)))
        for vx, vy, vz, size, spin, ci in e["shards"]:
            px = x + vx * age
            pz = z + vz * age
            py = y + 1.0 + vy * age - 4.2 * age * age * 0.5
            if py < y + 0.035:
                py = y + 0.035
            stutter = 0.0
            if age > 0.16:
                seg = math.floor(age * 17.0)
                stutter = 0.045 * math.sin(seg * 12.9898 + spin)
                px += stutter
                pz -= stutter * 0.7
            pf = cl(1.0 - (age - 1.25) / 1.25, 0.0, 1.0)
            if pf <= 0.0:
                continue
            col = _SHARD_COLS[ci]
            _shard(cube, (px, py, pz), Vector3(0, 1, 0), (age * spin * 80.0) % 360.0,
                   (size * pf, size * 0.45 * pf, size * 0.75 * pf),
                   C(col.r, col.g, col.b, int(210 * pf)))
        rift_h = (0.8 + 0.6 * pulse) * rise * fade
        draw_cube(Vector3(x, y + 0.9, z), 0.032, rift_h, 0.032,
                  C(ACCENT.r, ACCENT.g, ACCENT.b, int(120 * fade)))
        draw_cube(Vector3(x + 0.015, y + 0.7, z - 0.012), 0.016, rift_h * 0.8, 0.016,
                  C(WHITE.r, WHITE.g, WHITE.b, int(90 * fade)))
        for i in range(3):
            a = seed + age * (2.4 + i * 0.7) + i * 2.094
            rr = 0.22 + 0.08 * pulse
            draw_cube(Vector3(x + math.cos(a) * rr, y + 1.0 + math.sin(age * 3.0 + i) * 0.16,
                              z + math.sin(a) * rr),
                      0.025, 0.025, 0.025,
                      C(VIOLET.r, VIOLET.g, VIOLET.b, int(150 * fade)))
        draw_sphere(Vector3(x, y + 1.0, z), (0.10 + 0.20 * pulse) * fade,
                    C(WHITE.r, WHITE.g, WHITE.b, int(120 * fade)))
        if age < 1.7:
            a = int(70 * cl(1.0 - age / 1.7, 0.0, 1.0))
            draw_circle_3d(Vector3(x, y + 0.04, z), 0.30 + 1.05 * min(1.0, age / 0.5),
                           Vector3(1, 0, 0), 90.0, C(PURPLE.r, PURPLE.g, PURPLE.b, a))
    end_blend_mode()
    rl_enable_depth_mask()
