# -*- coding: utf-8 -*-
"""Ates etme, hasar, oldurme, killfeed ve parcacik efektleri."""
import math
import random

import anomalyfx
import bomb
import florafx
import sakurafx
import dragonfx
import primefx
import weaponskin
import treefx
import skins
import netplay
from config import C, DEG
from fighter import look
from physics import ray_fighter, ray_walls
from state import g
from weapons import WEAPONS, WNAMES_TR


def feed_add(a, w, v, head):
    g.feed.append([a, w, v, head, 5.0])
    if len(g.feed) > 6:
        g.feed.pop(0)


def spark(x, y, z, col, n=5, sp=3.0):
    for _ in range(n):
        g.parts.append([x, y, z, (random.random() - .5) * sp, random.random() * sp, (random.random() - .5) * sp,
                        0.4 + random.random() * 0.3, col])


def drop_weapon(v):
    seen = set()
    cand = [None if v.knife_active else v.weapon]
    if v.slots:
        cand += list(v.slots)
    for wi in cand:
        if wi is None or wi in seen:
            continue
        seen.add(wi)
        g.drops.append({
            "wi": wi,
            "x": v.x + (random.random() - 0.5) * 0.5,
            "z": v.z + (random.random() - 0.5) * 0.5,
            "yaw": random.random() * 6.2832,
            "mag": v.mag[wi] if 0 <= wi < len(v.mag) else 0,
            "res": v.res[wi] if 0 <= wi < len(v.res) else 0,
        })
        if len(g.drops) > 24:
            g.drops.pop(0)
    if v.player:
        v.owned = {0}
        v.slots = [None, 0]
        v.weapon = 0
        v.knife_active = False
        v.inspect = False


def kill(v, a, wname, head):
    v.alive = False
    v.hp = 0
    v.deaths += 1
    v.death_t = 0.0
    if getattr(g, "game_mode", "bomb") != "bomb":
        try:
            import gamemodes
            gamemodes.MANAGER.on_enemy_defeated(v, a)
        except Exception:
            pass
    drop_weapon(v)
    if g.bomb and g.bomb["carrier"] is v:
        bomb.drop(v)
    if a is not None and a is not v:
        a.kills += 1
        a.round_kills += 1
        if not a.player or getattr(a, "remote", False):
            a.money = min(9000, a.money + 300)
        if getattr(a, "remote", False):
            a.ult = min(100.0, getattr(a, "ult", 0.0) + 34)
        helpers = []
        for h, amount in list(getattr(v, "dmg_by", {}).items()):
            if h is a or h is v or h.team != a.team or amount < 20.0:
                continue
            h.assists += 1
            helpers.append(h)
        if g.p in helpers:
            g.money += 100
            g.ult = min(100, g.ult + 10)
            g.assist_t = 2.5
            g.assist_name = v.name
    feed_add(a.name if a else "?", wname, v.name, head)
    if a is g.p and v is not a:
        g.money += 300
        g.ult = min(100, g.ult + 34)
        g.soul_t = 2.0
        g.soul_pos = (v.x, v.y + 1.0, v.z)
        g.hitm_k = True
        g.streak += 1
        g.streak_t = 3.2
        g.killfx = 1.0
        g.killfx_hs = bool(head)
        g.killfx_kid = g.p.knife
        g.killfx_wi = g.p.weapon
        g.killfx_knife = g.p.knife_active
        g.killfx_name = v.name
        if getattr(g.p, "gun_skin", "none") == florafx.SKIN:
            florafx.kill_burst(v.x, v.y + 0.02, v.z)
        if getattr(g.p, "gun_skin", "none") == anomalyfx.SKIN:
            anomalyfx.kill_burst(v.x, v.y + 0.02, v.z)
        if getattr(g.p, "gun_skin", "none") == sakurafx.SKIN:
            sakurafx.kill_burst(v.x, v.y + 0.02, v.z)
            treefx.kill_tree(v.x, v.y + 0.02, v.z)
        if getattr(g.p, "gun_skin", "none") == dragonfx.SKIN:
            dragonfx.kill_burst(v.x, v.y + 0.02, v.z,
                                math.atan2(g.p.x - v.x, g.p.z - v.z))
        if (getattr(g.p, "gun_skin", "none") == primefx.SKIN
                or getattr(g.p, "knife_skin", "none") == primefx.SKIN):
            primefx.kill_burst(v.x, v.y + 0.02, v.z)
            weaponskin.APPLIER.on_action(g.p, "kill")
        if (g.p.knife_active and getattr(g.p, "knife_skin", "none")
                in ("petalstorm", "sakura")):
            sakurafx.kill_burst(v.x, v.y + 0.02, v.z)
            treefx.kill_tree(v.x, v.y + 0.02, v.z)
        if g.p.knife_active and getattr(g.p, "knife", "") == "dragonsword":
            dragonfx.kill_burst(v.x, v.y + 0.02, v.z,
                                math.atan2(g.p.x - v.x, g.p.z - v.z))
        g.kills_show.append({"t": 2.8, "name": v.name, "w": g.p.weapon, "knife": g.p.knife_active,
                             "kid": g.p.knife, "wname": wname, "hs": bool(head)})
        if len(g.kills_show) > 4:
            g.kills_show.pop(0)
    if v is g.p:
        g.cursor_dead = True
        g.streak = 0
        g.streak_t = 0.0
        g.killfx = 0.0


def apply_damage(v, dmg, a, head, wname):
    if netplay.is_client():
        return
    if not v.alive or v.inv > 0 or g.phase in ("freeze", "roundend"):
        return
    if v is g.p and g.cheat:
        return
    if v is g.p and getattr(g, "mode_invuln", False):
        return
    if g.cheat and a is g.p and v is not g.p:
        dmg = 9999.0
    if v is g.p and g.ult_t > 0 and g.ult_kind == "ult_tank":
        dmg *= 0.5
    if v.armor > 0:
        ab = min(v.armor, dmg * 0.5)
        v.armor -= ab
        dmg -= ab
    v.hp -= dmg
    # Vurus hissi (Valorant tarzi): hasar alan yavaslar ve kisa sure sersemler.
    if dmg > 0:
        hit = min(0.16, dmg / 140.0)
        v.slow_t = max(getattr(v, "slow_t", 0.0), max(0.12, hit + 0.10))
        v.stun_t = max(getattr(v, "stun_t", 0.0), max(0.06, hit))
        if v is g.p:
            g.cam_shake = max(getattr(g, "cam_shake", 0.0), min(0.30, 0.06 + dmg * 0.004))
            if dmg >= 25.0:
                # Hafif nisan savrulmasi (aim punch), asiri degil.
                g.p.pitch += min(0.012, dmg * 0.00028)
                g.p.yaw += (random.random() - 0.5) * 0.008
    if a is g.p and v is not a:
        g.hitm = 0.22
        g.hitm_k = False
        g.ult = min(100, g.ult + dmg * 0.1)
    elif a is not None and getattr(a, "remote", False) and v is not a:
        a.ult = min(100.0, getattr(a, "ult", 0.0) + dmg * 0.1)
    if v is g.p:
        g.hurt = min(1.0, g.hurt + dmg / 55.0)
        if a is not None:
            g.hit_from = (a.x, a.z)
        g.hit_t = 1.3
    elif a is not None:
        v.last = (a.x, a.z)
        v.lost_t = 4.0
    if a is not None and a is not v and dmg > 0:
        v.dmg_by[a] = v.dmg_by.get(a, 0.0) + dmg
    if getattr(g, "game_mode", "bomb") != "bomb":
        try:
            import gamemodes
            gamemodes.MANAGER.on_player_hit(v, dmg, a, head)
        except Exception:
            pass
    if getattr(v, "dummy", False):
        v.hp = 1000.0
        v.alive = True
        return
    if v.hp <= 0:
        kill(v, a, wname, head)


def shoot(f, spread, dmgm=1.0):
    w = WEAPONS[f.weapon]
    ox, oy, oz = f.x, f.y + f.eh, f.z
    fx, fy, fz = look(f)
    n = math.hypot(fz, fx) + 1e-9
    rx, rz = -fz / n, fx / n
    ux, uy, uz = -rz * fy, rz * fx - rx * fz, rx * fy
    cs, sn = math.cos(f.yaw), math.sin(f.yaw)
    skin = getattr(f, "gun_skin", "none")
    tcol = skins.tracer_color(skin)
    if f.player:
        mx, my, mz = ox - cs * 0.0 + (-cs) * 0.22 + fx * 0.7, oy - 0.18 + fy * 0.7, oz + sn * 0.22 + fz * 0.7
    else:
        mx, my, mz = f.x + (-cs) * 0.3 + sn * 0.6, f.y + 1.25, f.z + sn * 0.3 + cs * 0.6
    if tcol is not None:
        spark(mx, my, mz, tcol, 2, 1.8)
    if skin == anomalyfx.SKIN:
        anomalyfx.shot_fx(mx, my, mz, fx, fz)
    if skin == sakurafx.SKIN:
        sakurafx.shot_fx(mx, my, mz, fx, fz)
    if skin == dragonfx.SKIN:
        dragonfx.shot_fx(mx, my, mz, fx, fz)
    if skin == primefx.SKIN:
        primefx.shot_fx(mx, my, mz, fx, fz)
    weaponskin.APPLIER.on_action(f, "fire")
    for _ in range(w.pel):
        a = spread * DEG * math.sqrt(random.random())
        ph = random.random() * 6.2832
        t = math.tan(a)
        dx = fx + (rx * math.cos(ph) + ux * math.sin(ph)) * t
        dy = fy + (0 * math.cos(ph) + uy * math.sin(ph)) * t
        dz = fz + (rz * math.cos(ph) + uz * math.sin(ph)) * t
        dl = math.sqrt(dx * dx + dy * dy + dz * dz)
        dx /= dl
        dy /= dl
        dz /= dl
        if (f is g.p and getattr(g, "cheat", False)
                and getattr(g, "cheat_wallbang", False)):
            tw_ = w.rng
        else:
            tw_ = ray_walls(ox, oy, oz, dx, dy, dz, w.rng)
        best, bt, bh = None, tw_, False
        for o in g.FS:
            if o is f or not o.alive or o.team == f.team:
                continue
            r = ray_fighter(ox, oy, oz, dx, dy, dz, o, bt)
            if r and r[0] < bt:
                best, bt, bh = o, r[0], r[1]
        ex, ey, ez = ox + dx * bt, oy + dy * bt, oz + dz * bt
        g.tracers.append([mx, my, mz, ex, ey, ez, 0.07, tcol])
        netplay.host_tracer(mx, my, mz, ex, ey, ez, tcol, f)
        if best is not None:
            fall = 1.0
            if bt > w.rng * 0.5:
                fall = max(0.25, 1 - (bt - w.rng * 0.5) / w.rng)
            dm = w.dmg * dmgm * fall * (w.head if bh else 1.0)
            if f is g.p:
                dm *= getattr(g, "mode_dmg_mult", 1.0)
            spark(ex, ey, ez, skins.hit_spark(skin), 4, 2.5)
            apply_damage(best, dm, f, bh, WNAMES_TR[f.weapon])
        elif bt < w.rng:
            spark(ex, ey, ez, C(255, 210, 120), 3, 3.0)



