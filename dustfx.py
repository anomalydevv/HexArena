# -*- coding: utf-8 -*-
"""Toprak zemin etkileri: yurume tozu ve agir balta slam bulutu."""
import math
import random

from pyray import *

from config import C, cl
from state import g

_DUST = (C(134, 108, 78), C(112, 88, 62), C(154, 128, 94), C(92, 72, 52))


def active():
    return getattr(g, "map_name", "") == "Toprak Arena"


def _add(event):
    if len(g.dust_fx) > 10:
        g.dust_fx.pop(0)
    g.dust_fx.append(event)


def step(x, z, strength=1.0):
    if not active():
        return
    parts = []
    for _ in range(4 + int(3 * strength)):
        a = random.random() * math.tau
        sp = random.uniform(0.2, 1.0) * strength
        parts.append([math.cos(a) * sp, random.uniform(0.2, 0.9),
                      math.sin(a) * sp, random.uniform(0.04, 0.11),
                      random.uniform(0.35, 0.65)])
    _add({"kind": "step", "t": 0.0, "x": x, "z": z, "parts": parts,
          "seed": random.random() * 6.283})


def slam(x, z):
    if not active():
        return
    parts = []
    for _ in range(26):
        a = random.random() * math.tau
        sp = random.uniform(0.8, 3.4)
        parts.append([math.cos(a) * sp, random.uniform(0.6, 2.6),
                      math.sin(a) * sp, random.uniform(0.08, 0.22),
                      random.uniform(0.5, 1.0)])
    _add({"kind": "slam", "t": 0.0, "x": x, "z": z, "parts": parts,
          "seed": random.random() * 6.283})


def update(dt):
    for e in g.dust_fx:
        e["t"] += dt
    g.dust_fx = [e for e in g.dust_fx
                 if e["t"] < (0.55 if e["kind"] == "step" else 1.35)]


def draw_world(cube):
    if not g.dust_fx:
        return
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ALPHA)
    for e in g.dust_fx:
        t = e["t"]
        x, z = e["x"], e["z"]
        slam = e["kind"] == "slam"
        life = 1.35 if slam else 0.55
        fade = cl(1.0 - t / life, 0.0, 1.0)
        if fade <= 0.0:
            continue
        for vx, vy, vz, size, spin in e["parts"]:
            px = x + vx * t
            pz = z + vz * t
            py = 0.05 + vy * t - (1.2 if not slam else 2.2) * t * t
            if py < 0.02:
                py = 0.02
            s = size * fade
            col = _DUST[int((spin * 13.0) % len(_DUST))]
            draw_cube(Vector3(px, py, pz), s, s * 0.65, s,
                      C(col.r, col.g, col.b, int((120 if slam else 80) * fade)))
        if slam and t < 0.55:
            k = min(1.0, t / 0.55)
            a = int(110 * (1.0 - k))
            draw_circle_3d(Vector3(x, 0.04, z), 0.4 + 1.9 * k,
                           Vector3(1, 0, 0), 90.0,
                           C(168, 132, 88, a))
    end_blend_mode()
    rl_enable_depth_mask()
