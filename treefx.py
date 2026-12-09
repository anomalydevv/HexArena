# -*- coding: utf-8 -*-
"""Cicek temali bicak kill efekti: kurbanin yerinde buyuyen sakura agaci."""
import math
import random

from pyray import *

from config import C, cl

TREES = []
LIFE = 9.0
GROW = 1.15

TRUNK = C(96, 64, 44)
TRUNK2 = C(124, 84, 58)
BRANCH = C(82, 56, 40)
LEAF = C(140, 205, 150)
DARK_LEAF = C(96, 164, 112)
PINK = C(255, 150, 205)
ROSE = C(255, 92, 160)
WHITE = C(255, 242, 248)


def _smooth(k):
    k = cl(k, 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


def kill_tree(x, y, z):
    """Kurbanin ayaklarinda agac buyumesi baslatir (en fazla 3 agac)."""
    if len(TREES) >= 3:
        TREES.pop(0)
    TREES.append({"x": x, "y": y, "z": z, "age": 0.0,
                  "seed": random.random() * math.tau})


def update(dt):
    for t in TREES:
        t["age"] += dt
    TREES[:] = [t for t in TREES if t["age"] < LIFE]


def _cube_at(cube, pos, size, col):
    draw_cube(Vector3(pos[0], pos[1], pos[2]), size[0], size[1], size[2], col)


def draw_world(cube):
    if not TREES:
        return
    for e in TREES:
        age = e["age"]
        g = _smooth(age / GROW)
        if g <= 0.0:
            continue
        fade = 1.0 - _smooth(cl((age - (LIFE - 1.4)) / 1.4, 0.0, 1.0))
        x, y, z, seed = e["x"], e["y"], e["z"], e["seed"]
        h = 1.55 * g
        sway = math.sin(age * 1.4 + seed) * 0.035 * g
        # govde
        segs = 6
        for i in range(segs):
            f = i / float(segs - 1)
            yy = y + h * f
            w = (0.20 - 0.13 * f) * g
            xx = x + sway * f * f
            _cube_at(cube, (xx, yy + 0.10 * g, z), (w, h / segs + 0.05, w),
                     TRUNK if i % 2 else TRUNK2)
        # dallar
        for i in range(4):
            a = seed + i * math.tau / 4.0 + 0.5
            by = y + h * (0.55 + 0.11 * i)
            bx = x + math.cos(a) * 0.34 * g + sway * 0.6
            bz = z + math.sin(a) * 0.34 * g
            _cube_at(cube, (bx, by, bz), (0.30 * g, 0.07 * g, 0.10 * g), BRANCH)
            _cube_at(cube, (bx + math.cos(a) * 0.14 * g,
                            by + 0.10 * g,
                            bz + math.sin(a) * 0.14 * g),
                     (0.12 * g, 0.24 * g, 0.10 * g), BRANCH)
        # yaprak / cicek taclari
        top = y + h * 0.92
        for i in range(26):
            a = i * 2.399 + seed + age * 0.25
            rr = (0.26 + 0.34 * ((i * 0.317) % 1.0)) * g
            px = x + math.cos(a) * rr + sway
            pz = z + math.sin(a) * rr
            py = top + 0.30 * math.sin(i * 1.7 + seed) * g + 0.18 * g
            size = (0.16 + 0.08 * (i % 3)) * g * fade
            col = PINK if i % 3 else (ROSE if i % 5 else LEAF)
            _cube_at(cube, (px, py, pz), (size, size * 0.72, size),
                     Color(col.r, col.g, col.b, int(210 * fade)))
        # tac orta kutlesi
        _cube_at(cube, (x + sway, top + 0.15 * g, z),
                 (0.52 * g * fade, 0.36 * g * fade, 0.50 * g * fade),
                 Color(LEAF.r, LEAF.g, LEAF.b, int(150 * fade)))
        # savrulan yapraklar
        rl_disable_depth_mask()
        begin_blend_mode(BLEND_ADDITIVE)
        for i in range(12):
            life = (age * 0.55 + i * 0.083) % 1.0
            a = i * 2.1 + seed + age * 1.3
            rad = (0.18 + 0.30 * life) * g
            px = x + math.cos(a) * rad
            pz = z + math.sin(a) * rad
            py = y + h + 0.10 - life * 0.6
            env = math.sin(life * math.pi)
            draw_cube(Vector3(px, py, pz), 0.030, 0.008, 0.040,
                      Color(PINK.r, PINK.g, PINK.b,
                            int(150 * env * g * fade)))
        a = int(60 * fade * g)
        draw_circle_3d(Vector3(x, y + 0.04, z), 0.32 + 0.55 * g,
                       Vector3(1, 0, 0), 90.0,
                       Color(PINK.r, PINK.g, PINK.b, a))
        draw_sphere(Vector3(x + sway, top + 0.3 * g, z),
                    (0.035 + 0.030 * g) * fade,
                    Color(WHITE.r, WHITE.g, WHITE.b, int(40 * fade)))
        end_blend_mode()
        rl_enable_depth_mask()
