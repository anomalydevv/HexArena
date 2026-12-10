# -*- coding: utf-8 -*-
"""HUD, bomba uyarilari, skor tablosu, market, magaza ve tum menu ekranlari."""
import math

from pyray import *

import bomb
import characters
import cheatpanel
import gamemodes
import icons
import killfx
import knives
import netplay
import playerdata
import physics
import skins
import updater
from config import C, CYAN, GOLD, RED, SH, SW, cfg, cl, lerpf
from match import nearest_drop, start_match
from modes import MODES
from state import g
from ui import R, RL, button, ctxt, mouse_in, panel, rtxt, slider, toggle, txt, tw
from weapons import DIFFS, WEAPONS, WNAMES_TR, slot_of
from world import MAPS, THEME

CROSS_NAMES = ["Nokta", "Sabit +", "Standart"]


def draw_crosshair(p, w, cx, cy):
    if not p.alive or p.knife_active or p.inspect:
        return
    if w.scope and p.ads > 0.85:
        return
    style = int(cfg.get("crosshair", 2))
    col = C(255, 255, 255, 220)
    if style == 0:
        draw_circle(cx, cy, 2, col)
        draw_circle(cx, cy, 1, WHITE)
        return
    if style == 1:
        gap = 7
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            draw_line_ex(Vector2(cx + dx * gap, cy + dy * gap), Vector2(cx + dx * (gap + 8), cy + dy * (gap + 8)), 2, col)
        draw_circle(cx, cy, 1, col)
        return
    gap = 6 + (lerpf(w.hip, w.ads, p.ads) + math.hypot(p.vx, p.vz) * 0.1 + p.heat) * 5
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        draw_line_ex(Vector2(cx + dx * gap, cy + dy * gap), Vector2(cx + dx * (gap + 8), cy + dy * (gap + 8)), 2, col)
    draw_circle(cx, cy, 1, col)


def _preview_crosshair(cx, cy):
    style = int(cfg.get("crosshair", 2))
    col = C(0, 230, 200, 230)
    if style == 0:
        draw_circle(cx, cy, 2, col)
    elif style == 1:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            draw_line_ex(Vector2(cx + dx * 7, cy + dy * 7), Vector2(cx + dx * 15, cy + dy * 15), 2, col)
    else:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            draw_line_ex(Vector2(cx + dx * 6, cy + dy * 6), Vector2(cx + dx * 14, cy + dy * 14), 2, col)
        draw_circle(cx, cy, 1, col)


def hud():
    p = g.p
    spec = g.spec if (not p.alive and g.spec is not None and g.spec.alive) else None
    v = spec if spec is not None else p
    vw = WEAPONS[v.weapon]
    cx, cy = SW // 2, SH // 2
    scoped = vw.scope and v.ads > 0.85 and v.alive and not v.knife_active and not v.inspect
    if scoped:
        draw_ring(Vector2(cx, cy), 300, 1600, 0, 360, 64, BLACK)
        draw_line_ex(Vector2(cx - 300, cy), Vector2(cx + 300, cy), 1, C(0, 0, 0, 200))
        draw_line_ex(Vector2(cx, cy - 300), Vector2(cx, cy + 300), 1, C(0, 0, 0, 200))
    draw_crosshair(v, vw, cx, cy)
    if g.hitm > 0:
        c = RED if g.hitm_k else WHITE
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            draw_line_ex(Vector2(cx + dx * 9, cy + dy * 9), Vector2(cx + dx * 18, cy + dy * 18), 3, c)
    if g.hit_t > 0:
        dx, dz = g.hit_from[0] - p.x, g.hit_from[1] - p.z
        a = dx * math.sin(p.yaw) + dz * math.cos(p.yaw)
        b = dx * (-math.cos(p.yaw)) + dz * math.sin(p.yaw)
        th = math.atan2(b, a)
        draw_line_ex(Vector2(cx + math.sin(th) * 120, cy - math.cos(th) * 120),
                     Vector2(cx + math.sin(th) * 150, cy - math.cos(th) * 150), 8, C(255, 40, 40, int(255 * min(1, g.hit_t))))
    # ust takim bilgisi
    if getattr(g, "game_mode", "bomb") == "bomb":
        panel(SW / 2 - 230, 10, 460, 56)
        ctxt("SALDIRICI %d   -   %d SAVUNMACI" % (g.atk_wins, g.dfn_wins), SW / 2, 14, 22, WHITE)
        alive = sum(1 for f in g.FS if f.alive)
        ctxt("ROUND %d   HEDEF %d   %d sn   CANLI %d" % (g.round, g.target, max(0, int(g.round_t)), alive), SW / 2, 39, 17, CYAN)
    # killfeed
    for i, f in enumerate(g.feed):
        s = "%s  [%s]  %s%s" % (f[0], f[1], f[2], "  (HS)" if f[3] else "")
        rtxt(s, SW - 20, 20 + i * 26, 20, WHITE if f[0] != p.name else GOLD)
    # bomba durumu
    b = g.bomb
    if b:
        if b["planted"]:
            t = max(0, int(math.ceil(b["timer"])))
            blink = int(get_time() * 6) % 2 == 0
            ctxt("BOMB PLANTED - T MINUS %d SECONDS" % t, SW / 2, 118, 34, RED if blink else WHITE)
            ctxt("BOLGE %s   |   SAVUNMACILAR DEFUSE EDIYOR" % b["site"], SW / 2, 158, 20, GOLD)
            if b["defuse_t"] > 0:
                dp = bomb.defuse_progress()
                R(SW / 2 - 160, 184, 320, 12, C(40, 40, 46))
                R(SW / 2 - 160, 184, 320 * dp, 12, CYAN)
        elif b["dropped"]:
            near = p.team == 0 and (p.x - b["x"]) ** 2 + (p.z - b["z"]) ** 2 < 2.2 ** 2
            ctxt("[F] SPIKE AL" if near else "SPIKE YERDE", SW / 2, 120, 30 if near else 26, GOLD)
        elif b["carrier"] is p:
            ctxt("SPIKE SENDE - %s BOLGESINE KUR (E)" % g.site_plan, SW / 2, 120, 26, GOLD)
        if b["plant_t"] > 0:
            pp = bomb.plant_progress()
            R(SW / 2 - 150, 118, 300, 14, C(40, 40, 46))
            R(SW / 2 - 150, 118, 300 * pp, 14, GOLD)
            ctxt("BOMBA KURULUYOR", SW / 2, 140, 22, WHITE)
    # bolge harfleri
    if getattr(g, "game_mode", "bomb") == "bomb":
        for letter, (sx, sz) in bomb.SITES.items():
            sp = get_world_to_screen_ex(Vector3(sx, 1.8, sz), g.cam, SW, SH)
            if sp.x > 0 and sp.y > 0:
                hot = THEME["accent"] if g.site_plan == letter else THEME["accent2"]
                ctxt(letter, sp.x, sp.y, 34, C(hot.r, hot.g, hot.b, 200 if g.site_plan == letter else 160))
    # oyuncu isimleri: kafanin ustunde (dusman isimleri duvar arkasi gorunmez)
    cam = g.cam
    cp = cam.position
    fx, fy, fz = cam.target.x - cp.x, cam.target.y - cp.y, cam.target.z - cp.z
    my_team = getattr(v, "team", -2)
    for f in g.FS:
        if f is v or not f.alive:
            continue
        dx, dy, dz = f.x - cp.x, (f.y + 2.15) - cp.y, f.z - cp.z
        if dx * fx + dy * fy + dz * fz <= 0.1:
            continue
        sp = get_world_to_screen_ex(Vector3(f.x, f.y + 2.15, f.z), cam, SW, SH)
        if not (0 <= sp.x <= SW and 0 <= sp.y <= SH):
            continue
        enemy = getattr(f, "team", -1) != my_team
        if getattr(f, "ghost", 0.0) > 0.0:
            continue
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if enemy and (dist > 48.0 or not physics.los(cp.x, cp.y, cp.z,
                                                     f.x, f.y + 1.55, f.z)):
            continue
        nm = (getattr(f, "name", "") or "")[:14]
        if not nm:
            continue
        col = C(255, 90, 100) if enemy else CYAN
        size = 15 if dist < 30.0 else 13
        w = tw(nm, size)
        R(sp.x - w / 2 - 4, sp.y - 2, w + 8, size + 5, C(8, 12, 16, 150))
        ctxt(nm, sp.x, sp.y, size, col)
    # sol alt: can
    panel(20, SH - 100, 270, 80)
    txt("CAN", 34, SH - 94, 18, GRAY)
    hp_max = max(100.0, getattr(g, "mode_max_hp", 100.0))
    R(34, SH - 70, 240, 14, C(40, 40, 46))
    R(34, SH - 70, 240 * min(1.0, max(0, v.hp) / hp_max), 14,
      C(80, 230, 110) if v.hp > hp_max * 0.35 else RED)
    rtxt("%d" % math.ceil(max(0, v.hp)), 274, SH - 94, 20, WHITE)
    R(34, SH - 46, 240, 8, C(40, 40, 46))
    R(34, SH - 46, 240 * v.armor / 100, 8, C(90, 160, 255))
    txt("$ %d" % g.money, 34, SH - 36, 20, GOLD)
    # sag alt: mermi / bicak
    if v.knife_active:
        icons.draw_knife(v.knife, SW - 452, SH - 96, 128, 51)
    else:
        icons.draw_weapon(v.weapon, SW - 452, SH - 96, 128, 51)
    panel(SW - 310, SH - 100, 290, 80)
    if v.knife_active:
        k = knives.by_id(v.knife)
        rtxt(k.name, SW - 34, SH - 96, 20, CYAN)
        rtxt("BICAK", SW - 34, SH - 70, 34, WHITE)
        rtxt("SOL TIK: KES  |  1-2: SILAH  |  SCROLL", SW - 34, SH - 28, 13, GRAY)
    else:
        rtxt(vw.name, SW - 34, SH - 96, 20, CYAN)
        rtxt("%d / %d" % (v.mag[v.weapon], v.res[v.weapon]), SW - 34, SH - 70, 38, WHITE if v.mag[v.weapon] > 0 else RED)
        rtxt("Y: INCELE  |  SCROLL: DEGISTIR", SW - 34, SH - 28, 13, GRAY)
        if v.reload_t > 0:
            ctxt("YENIDEN DOLDURULUYOR", SW / 2, SH / 2 + 80, 22, WHITE)
    if v.inspect and v.alive:
        ctxt("INCELEME   |   Y: BITIR", SW / 2, SH - 132, 18, CYAN)
    # skill bari
    ch = characters.get(g.char)
    skills = [(ch.x.key, ch.x.name), (ch.c.key, ch.c.name), (ch.v.key, ch.v.name), (ch.g.key, ch.g.name)]
    bx = SW / 2 - 4 * 82 / 2
    for i, (k, nm) in enumerate(skills):
        x = bx + i * 82
        y = SH - 104
        ready = False
        sub = ""
        if k == "X":
            ready = g.x_ready
            if ready:
                sub = "HAZIR"
            elif getattr(g, "x_cd", 0.0) > 0.0:
                sub = "%.0fs" % g.x_cd
            else:
                sub = "KULLANILDI"
        elif k == "C":
            if ch.c.kind == "soul":
                ready = g.soul_t > 0
                sub = "RUH AL!" if ready else "kill bekle"
            else:
                ready = g.c_cd <= 0
                sub = "HAZIR" if ready else "%.1fs" % g.c_cd
        elif k == "V":
            ready = g.v_cd <= 0
            sub = "HAZIR" if ready else "%.1fs" % g.v_cd
        else:
            if g.ult_t > 0:
                sub = "AKTIF"
            else:
                ready = g.ult >= 100
                sub = "HAZIR" if ready else "%d%%" % g.ult
        R(x, y, 76, 76, C(10, 14, 20, 220))
        if k == "G" and g.ult < 100 and g.ult_t <= 0:
            R(x, y + 76 * (1 - g.ult / 100), 76, 76 * g.ult / 100, C(255, 60, 140, 90))
        RL(x, y, 76, 76, CYAN if ready else C(90, 100, 110), 3 if ready else 2)
        ctxt(k, x + 38, y + 6, 30, WHITE if ready else GRAY)
        ctxt(nm[:11], x + 38, y + 40, 13, WHITE if ready else GRAY)
        ctxt(sub, x + 38, y + 58, 13, GOLD if ready else GRAY)
    if ch.c.kind == "soul" and g.soul_t > 0:
        ctxt("[C] RUHU AL  %.1f" % g.soul_t, SW / 2, SH / 2 + 110, 26, C(80, 255, 230))
    if p.ghost > 0:
        ctxt("GORUNMEZ %.1f" % p.ghost, SW / 2, 80, 26, C(80, 255, 230))
    if g.ult_t > 0:
        ctxt("%s AKTIF %.1f" % (ch.g.name, g.ult_t), SW / 2, 106, 24, RED)
    if getattr(g, "game_mode", "bomb") == "bomb":
        if g.phase == "freeze":
            ctxt("BASLAMAYA %d" % math.ceil(g.phase_t), SW / 2, 210, 44, WHITE)
            ctxt("B: Market   |   F: Spike   |   E: Bomba   |   1-2: Silah   |   3: Bicak   |   Y: Incele", SW / 2, 258, 22, CYAN)
        if g.phase == "roundend" and g.last_winner:
            ctxt("%s KAZANDI  (%s)" % (g.last_winner, g.round_reason), SW / 2, 210, 40, GOLD)
        if not p.alive and g.phase == "live":
            ctxt("ELENDIN", SW / 2, 210, 44, RED)
            if g.spec is not None:
                ctxt("IZLENIYOR: %s" % g.spec.name, SW / 2, 258, 24, CYAN)
            ctxt("SOL TIK / SCROLL / OK: takim arkadasi", SW / 2, 286, 16, GRAY)
    else:
        gamemodes.MANAGER.draw_hud()
    killfx.draw_kill_feed()
    killfx.draw_kill_effect()
    if g.assist_t > 0 and p.alive:
        ctxt("ASIST +1   %s" % g.assist_name, SW / 2, 310, 26, CYAN)
    d = nearest_drop(p, 2.0) if p.alive and g.phase != "freeze" else None
    if d is not None:
        ctxt("[F]  %s  AL" % WNAMES_TR[d["wi"]], SW / 2, SH - 156, 24, GOLD)
    if g.map_name:
        if getattr(g, "game_mode", "bomb") == "bomb":
            txt("HARITA: %s   YARI %d" % (g.map_name, g.half + 1), 10, 34, 16, THEME["accent"])
            txt("TARAF: %s" % ("SALDIRI" if p.team == 0 else "SAVUNMA"), 10, 52, 16, WHITE)
        else:
            txt("MOD: %s   |   %s" % (gamemodes.MANAGER.title, g.map_name),
                10, 34, 16, THEME["accent"])
    if g.side_t > 0:
        ctxt("TARAF DEGISTI - SEN: %s" % ("SALDIRI" if p.team == 0 else "SAVUNMA"),
             SW / 2, 340, 26, THEME["accent"])
    if cfg["fps"]:
        txt("%d FPS" % get_fps(), 10, 10, 18, C(255, 255, 255, 150))
    cheatpanel.draw()


def scoreboard():
    fs = sorted(g.FS, key=lambda f: (f.team, -f.kills, f.deaths))
    w, h = 880, 110 + len(fs) * 36
    x, y = SW / 2 - w / 2, SH / 2 - h / 2
    panel(x, y, w, h)
    ctxt("SKOR TABLOSU" + ("   -   " + g.map_name if g.map_name else ""), SW / 2, y + 12, 28, CYAN)
    hdr = y + 56
    for tx, s in ((x + 30, "#"), (x + 80, "ISIM"), (x + 390, "TAKIM"), (x + 490, "KILL"),
                  (x + 560, "ASIST"), (x + 640, "OLUM"), (x + 720, "K/D"), (x + 790, "KAZANILAN")):
        txt(s, tx, hdr, 18, GRAY)
    for i, f in enumerate(fs):
        yy = hdr + 28 + i * 36
        if f.player:
            R(x + 10, yy - 4, w - 20, 32, C(0, 230, 200, 40))
        col = WHITE if f.alive else C(150, 150, 150)
        team = "SALDIRI" if f.team == 0 else "SAVUNMA"
        tcol = C(120, 200, 255) if f.team == g.p.team else C(255, 120, 100)
        txt(str(i + 1), x + 30, yy, 22, col)
        txt(f.name + ("" if f.alive else "  (oldu)"), x + 80, yy, 22, col)
        txt(team, x + 390, yy, 18, tcol)
        txt(str(f.kills), x + 490, yy, 22, GOLD)
        txt(str(f.assists), x + 560, yy, 22, CYAN)
        txt(str(f.deaths), x + 640, yy, 22, col)
        txt("%.2f" % (f.kills / max(1, f.deaths)), x + 720, yy, 22, col)
        txt(str(f.wins), x + 790, yy, 22, col)


def market_ui():
    p = g.p
    R(0, 0, SW, SH, C(0, 0, 0, 160))
    w, h = 1060, 600
    x, y = SW / 2 - w / 2, SH / 2 - h / 2
    panel(x, y, w, h)
    ctxt("SILAH MARKETI", SW / 2, y + 14, 34, CYAN)
    rtxt("$ %d" % g.money, x + w - 30, y + 18, 28, GOLD)
    items = [("Kevlar Yelek", "armor", 150, "+50 zirh | hasarin yarisini emer")]
    for i in range(1, len(WEAPONS)):
        wd = WEAPONS[i]
        items.append((WNAMES_TR[i], i, wd.price,
                      "HASAR %d  |  SARJOR %d  |  x%d" % (wd.dmg, wd.mag, wd.pel)))
    cw, chh = 328, 74
    gx, gy = 14, 8
    x0, y0 = x + 22, y + 66
    for idx, (nm, key, price, desc) in enumerate(items):
        cx = x0 + (idx % 3) * (cw + gx)
        yy = y0 + (idx // 3) * (chh + gy)
        if key == "armor":
            owned = p.armor >= 50
        else:
            owned = key in p.owned
        R(cx, yy, cw, chh, C(16, 22, 30, 228))
        RL(cx, yy, cw, chh, C(0, 230, 200, 70), 1)
        if key == "armor":
            R(cx + 22, yy + 18, 36, 36, C(70, 110, 170))
            RL(cx + 22, yy + 18, 36, 36, C(140, 190, 255), 2)
            R(cx + 34, yy + 11, 12, 9, C(140, 190, 255))
            tx = cx + 70
        else:
            icons.draw_weapon(key, cx + 8, yy + 16, 96, 42)
            tx = cx + 112
        txt(nm, tx, yy + 4, 15, WHITE)
        txt(desc, tx, yy + 23, 10, GRAY)
        if key == "armor":
            lab = "SAHIP" if owned else "$ %d" % price
            enabled = not owned and g.money >= price
        elif owned and p.weapon == key and not p.knife_active:
            lab = "AKTIF"
            enabled = False
        elif owned:
            lab = "KUSAN"
            enabled = True
        else:
            lab = "$ %d" % price
            enabled = g.money >= price
        if button(cx + cw - 108, yy + 38, 96, 28, lab, 14, enabled=enabled):
            if key == "armor":
                g.money -= price
                p.armor = 50.0
                netplay.client_buy("armor")
            elif owned:
                p.slots[slot_of(key)] = key
                p.weapon = key
                p.knife_active = False
                p.inspect = False
                p.switch_t = 0.35
            else:
                g.money -= price
                p.owned.add(key)
                p.slots[slot_of(key)] = key
                p.weapon = key
                p.knife_active = False
                p.inspect = False
                p.switch_t = 0.35
                netplay.client_buy(key)
    ctxt("B / ESC: kapat   |   1-2: Silah   |   3: Bicak   |   Y: Incele   |   Market acikken oyun durur",
         SW / 2, y + h - 26, 17, GRAY)


def pause_ui():
    n = getattr(g, "net", None) or {}
    role = n.get("role")
    R(0, 0, SW, SH, C(0, 0, 0, 175))
    panel(SW / 2 - 300, 150, 600, 470)
    ctxt("DURAKLATILDI", SW / 2, 176, 46, CYAN)
    mode = getattr(g, "game_mode", "bomb")
    label = {"bomb": "BOMBA MODU", "wave": "DALGA", "combo": "KOMBO RUSH",
             "practice": "EGITIM"}.get(mode, str(mode).upper())
    ctxt(label + ("   |   LAN" if role else ""), SW / 2, 232, 17, GRAY)
    if role == "client":
        locked = netplay.cheat_locked()
        ctxt("HILE KORUMASI: " + ("ACIK" if locked else "KAPALI"),
             SW / 2, 256, 14, C(255, 90, 90) if locked else C(120, 200, 150))

    if getattr(g, "pause_confirm", ""):
        if g.pause_confirm == "host_close":
            ctxt("Sunucu sahibi olarak cikiyorsun.", SW / 2, 300, 20, WHITE)
            ctxt("Sunucu kapanacak ve tum oyunculara haber verilecek.", SW / 2, 330, 18, C(255, 166, 64))
        else:
            ctxt("Oyundan ayrilacaksin.", SW / 2, 300, 20, WHITE)
            ctxt("Baglanti kapatilacak.", SW / 2, 330, 18, C(255, 166, 64))
        ctxt("Emin misin?", SW / 2, 380, 22, GOLD)
        if button(SW / 2 - 260, 440, 240, 56, "EVET, CIK", 22):
            kind = getattr(g, "pause_confirm_prev", "") or g.pause_confirm
            g.paused = False
            g.pause_confirm = ""
            if kind == "host_close" or (role == "host" and kind != "client_leave"):
                netplay.host_close_match()
            else:
                netplay.leave_match("")
        if button(SW / 2 + 20, 440, 240, 56, "VAZGEC", 22, active=True):
            g.pause_confirm = ""
            g.pause_confirm_prev = ""
        return

    if button(SW / 2 - 160, 292, 320, 56, "DEVAM ET", 24, active=True):
        g.paused = False
    if button(SW / 2 - 160, 360, 320, 52, "AYARLAR", 22):
        g.back = "play"
        g.state = "settings"
    if role == "host":
        if button(SW / 2 - 160, 428, 320, 52, "SUNUCUYU KAPAT", 20):
            g.pause_confirm = "host_close"
            g.pause_confirm_prev = "host_close"
    elif role:
        if button(SW / 2 - 160, 428, 320, 52, "OYUNDAN AYRIL", 20):
            g.pause_confirm = "client_leave"
            g.pause_confirm_prev = "client_leave"
    else:
        if button(SW / 2 - 160, 428, 320, 52, "ANA MENU", 22):
            g.paused = False
            g.state = "main"


def alert_ui():
    a = g.alert or {}
    R(0, 0, SW, SH, C(0, 0, 0, 205))
    panel(SW / 2 - 330, SH / 2 - 150, 660, 300)
    ctxt(a.get("title", "BILGI"), SW / 2, SH / 2 - 108, 36, C(255, 90, 90))
    text = a.get("text", "")
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > 52:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur:
        lines.append(cur)
    for i, line in enumerate(lines[:4]):
        ctxt(line, SW / 2, SH / 2 - 42 + i * 26, 18, WHITE)
    if button(SW / 2 - 110, SH / 2 + 84, 220, 52, "TAMAM", 22, active=True):
        g.alert = None
        g.state = a.get("state", "main")


def title(s, sub=None):
    ctxt(s, SW / 2, 40, 64, CYAN)
    if sub:
        ctxt(sub, SW / 2, 110, 22, GRAY)


def screen_main():
    title("HEX ARENA", "Özel Maç - Bomba Modu")
    rtxt("RUH: %d" % playerdata.souls(), SW - 24, 22, 24, GOLD)
    labels = [("Özel Maç Kur", "setup"), ("Karakter Secimi", "char"), ("Magaza", "shop"), ("Ayarlar", "settings")]
    y = 220
    for i, (lab, target) in enumerate(labels):
        if button(SW / 2 - 160, y + i * 70, 320, 56, lab, 26):
            if target == "settings":
                g.back = "main"
            g.state = target
    if button(SW / 2 - 160, y + 4 * 70, 320, 56, "Cikis", 26):
        g.quit = True


def screen_modes():
    title("ÖZEL MODLAR", "Dalga, Kombo Rush ve Egitim modlarindan birini sec")
    cards = [
        ("DALGA / HAYATTA KALMA",
         ["Dalga dalga dusmanler gelir.", "Dalga bitince F1/F2/F3 ile",
          "hiz, hasar, can veya Asil enerji sec."], "wave", CYAN),
        ("KOMBO RUSH",
         ["Vurdukca kombo carpani artar.", "2.5 sn vurmazsan kombo sifirlanir.",
          "Skoru ve en uzun zinciri kir."], "combo", GOLD),
        ("EGITIM / SANDBOX",
         ["Sinirsiz can, direncli kuklalar.", "F5: silah skin   F6: bicak skin",
          "F7: bicak modeli degistir."], "practice", C(255, 150, 210)),
    ]
    for i, (nm, lines, key, col) in enumerate(cards):
        x, y, w, h = 70 + i * 400, 170, 360, 360
        panel(x, y, w, h)
        txt(nm, x + 20, y + 18, 22, col)
        for j, line in enumerate(lines):
            txt(line, x + 20, y + 64 + j * 26, 14, WHITE)
        if button(x + 40, y + 280, 280, 56, "BASLAT", 22, active=True):
            gamemodes.start_session(key)
    if button(SW / 2 - 250, 560, 220, 48, "BOMBA MODU", 18):
        gamemodes.start_session("bomb")
    if button(SW / 2 + 30, 560, 220, 48, "GERI", 18):
        g.state = "main"


def screen_char():
    title("KARAKTER SECIMI", "Secili karakterle maca cik")
    d = playerdata.data()
    n = len(characters.CHARACTERS)
    cw = (SW - 40) / n
    for i, ch in enumerate(characters.CHARACTERS):
        x = 20 + i * cw
        y = 150
        sel = g.char == i
        panel(x, y, cw - 12, 380)
        if sel:
            RL(x + 4, y + 4, cw - 20, 372, ch.color, 3)
        txt(ch.name, x + 18, y + 14, 28, ch.color)
        txt(ch.title, x + 18, y + 52, 14, GOLD)
        R(x + 18, y + 82, cw - 48, 1, C(70, 80, 95))
        skills = [ch.x, ch.c, ch.v, ch.g]
        for j, sk in enumerate(skills):
            yy = y + 102 + j * 54
            R(x + 18, yy, 38, 40, C(10, 15, 22, 230))
            RL(x + 18, yy, 38, 40, ch.color if sel else C(70, 80, 95), 2)
            ctxt(sk.key, x + 37, yy + 6, 22, WHITE)
            txt(sk.name[:18], x + 68, yy + 4, 14, WHITE)
            if sk.cd > 0:
                txt("CD %.0fs" % sk.cd, x + 68, yy + 24, 12, GRAY)
        if sel:
            button(x + 30, y + 322, 130, 40, "SECILI", 18, active=True, enabled=False)
        else:
            if button(x + 30, y + 322, 130, 40, "SEC", 18):
                g.char = i
                d["character"] = ch.cid
                playerdata.save()
    if button(SW / 2 - 130, 620, 260, 52, "Geri", 24):
        g.state = "main"


def screen_setup():
    title("ÖZEL MAÇ KUR", "Botları, tur hedefini ve zorluğu ayarla")
    panel(60, 130, 560, 540)
    txt("Oyun Modu", 90, 146, 20, WHITE)
    for i, (nm, tgt, _) in enumerate(MODES):
        if button(90 + i * 250, 176, 230, 42, "%s (Hedef %d)" % (nm, tgt), 17, active=(g.target == tgt)):
            g.mode = i
            g.target = tgt
    g.target = int(round(slider(90, 238, 480, "Tur hedefi", g.target, 1, 30, "%.0f")))
    txt("Zorluk", 90, 304, 20, WHITE)
    for i, (nm, _) in enumerate(DIFFS):
        if button(90 + i * 104, 336, 96, 38, nm, 14, active=(g.diff == i)):
            g.diff = i
    txt("Takım botları", 90, 394, 20, WHITE)
    txt("Müttefik bot:", 90, 432, 19, WHITE)
    if button(250, 426, 40, 36, "-", 22):
        g.ally_bots = max(0, g.ally_bots - 1)
    ctxt(str(g.ally_bots), 310, 432, 22, CYAN)
    if button(350, 426, 40, 36, "+", 22):
        g.ally_bots = min(4, g.ally_bots + 1)
    txt("Düşman bot:", 90, 480, 19, WHITE)
    if button(250, 474, 40, 36, "-", 22):
        g.enemy_bots = max(0, g.enemy_bots - 1)
    ctxt(str(g.enemy_bots), 310, 480, 22, CYAN)
    if button(350, 474, 40, 36, "+", 22):
        g.enemy_bots = min(5, g.enemy_bots + 1)
    txt("0 = bot kapalı", 410, 452, 14, GRAY)
    txt("Oyuncu adı:", 90, 528, 20, WHITE)
    name_field(7, 90, 560, 480)
    if button(90, 610, 220, 50, "MAÇI BAŞLAT", 20):
        g.game_mode = "bomb"
        gamemodes.MANAGER.stop()
        start_match()
    if button(330, 610, 220, 50, "Geri", 20):
        g.state = "main"
    panel(650, 130, 570, 540)
    txt("MAC KURALLARI", 675, 146, 24, CYAN)
    lines = [
        "Takımlar: %d bot müttefik + %d bot düşman." % (g.ally_bots, g.enemy_bots),
        "Tur hedefi: ilk %d roundu alan kazanır." % g.target,
        "Zorluk: %s (güç takımlara dengeli dağıtılır)." % DIFFS[g.diff][0],
        "Saldırıcılar yerdeki spike'ı alıp A veya B'ye kurar.",
        "Tur süresi: 60 saniye. Bomba: 30 saniye.",
        "11 round sonunda takımlar taraf değiştirir.",
        "Market: B (sadece freeze) | Bıçak: 3 | E: Bomba",
        "F: spike veya yerdeki silahı al | Y: silah incele",
    ]
    for i, s in enumerate(lines):
        txt(s, 675, 188 + i * 34, 17, GRAY if i % 2 else WHITE)
    txt("HARITA HAVUZU (5 HARITA)", 675, 470, 19, WHITE)
    picks = [("Rastgele", -1)] + [(m["short"], i) for i, m in enumerate(MAPS)]
    for i, (nm, idx) in enumerate(picks):
        bx = 670 + (i % 3) * 176
        by = 500 + (i // 3) * 46
        if button(bx, by, 166, 40, nm, 14, active=(g.map_pick == idx)):
            g.map_pick = idx
    txt("Rastgele: mac basinda havuzdan harita secilir.", 675, 598, 14, GRAY)
    cur = MAPS[g.map_pick]["name"] if 0 <= g.map_pick < len(MAPS) else "Rastgele"
    txt("Harita: %s" % cur, 675, 626, 17, GOLD)


def name_field(i, x, y, w):
    act = g.edit == i
    R(x, y, w, 38, C(20, 28, 38, 240))
    RL(x, y, w, 38, CYAN if act else C(0, 230, 200, 90), 2)
    txt(g.names[i] + ("_" if act and int(get_time() * 2) % 2 == 0 else ""), x + 10, y + 7, 22, WHITE)
    if is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        if mouse_in(x, y, w, 38):
            g.edit = i
    if act:
        while True:
            ch = get_char_pressed()
            if ch == 0:
                break
            if ch >= 32 and len(g.names[i]) < 14:
                g.names[i] += chr(ch)
        rep = is_key_pressed_repeat(KEY_BACKSPACE) if 'is_key_pressed_repeat' in globals() else is_key_pressed(KEY_BACKSPACE)
        if (rep or is_key_pressed(KEY_BACKSPACE)) and g.names[i]:
            g.names[i] = g.names[i][:-1]
        if is_key_pressed(KEY_ENTER):
            g.edit = -1


def screen_settings():
    if is_key_pressed(KEY_ESCAPE):
        g.state = g.back
        return
    title("AYARLAR")
    panel(300, 130, 680, 500)
    cfg["sens"] = slider(340, 150, 600, "Mouse hassasiyeti", cfg["sens"], 0.3, 3.0)
    cfg["fov"] = slider(340, 220, 600, "Gorus acisi (FOV)", cfg["fov"], 70, 110, "%.0f")
    cfg["bob"] = toggle(340, 300, "View bobbing (yurume sallanmasi)", cfg["bob"])
    cfg["sway"] = toggle(340, 340, "Silah sallanmasi (sway)", cfg["sway"])
    cfg["fx"] = toggle(340, 380, "Gercekci shader (bloom, tonemap, grain)", cfg["fx"])
    cfg["fps"] = toggle(340, 420, "FPS goster", cfg["fps"])
    style = int(cfg.get("crosshair", 2))
    txt("Crosshair", 340, 462, 22, WHITE)
    if button(460, 456, 220, 36, CROSS_NAMES[style], 18, active=True):
        cfg["crosshair"] = (style + 1) % 3
        d = playerdata.data()
        d["crosshair"] = cfg["crosshair"]
        playerdata.save()
    _preview_crosshair(900, 474)
    cfg["auto_update"] = toggle(340, 500, "Otomatik guncelleme (GitHub'dan indir)", cfg.get("auto_update", True))
    txt("WASD hareket | Ctrl comel | Space zipla | R reload | F silah al | 1-2 silah | 3 bicak | Y incele", 330, 534, 15, GRAY)
    txt("X / C / V skill | G ulti | Scroll slot | TAB skor | ESC duraklat | E bomba", 330, 558, 15, GRAY)
    txt("F11 veya Alt+Enter: tam ekran", 330, 582, 15, GRAY)
    txt("Surum: %s  (GitHub otomatik guncelleme)" % updater.local_version(),
        330, 606, 13, C(120, 200, 190))
    if button(SW / 2 - 130, 650, 260, 52, "Geri", 24):
        g.state = g.back


def screen_shop():
    title("MAGAZA", "Bicak, silah kaplamasi ve koleksiyon")
    rtxt("RUH: %d" % playerdata.souls(), SW - 24, 22, 24, GOLD)
    d = playerdata.data()
    tabs = [("BICAKLAR", 0), ("SILAH KAPLAMALARI", 1), ("BICAK KAPLAMALARI", 2)]
    tw_ = 296
    x0 = SW / 2 - (len(tabs) * tw_ + 10 * (len(tabs) - 1)) / 2
    for i, (lab, idx) in enumerate(tabs):
        if button(x0 + i * (tw_ + 10), 138, tw_, 38, lab, 16, active=(g.shop_tab == idx)):
            if g.shop_tab != idx:
                g.shop_scroll = 0.0
            g.shop_tab = idx
    if g.shop_tab == 0:
        rows = (len(knives.KNIVES) + 2) // 3
        step = 154
        vis = max(1, int((SH - 70 - 182) // step))
        max_row = max(0, rows - vis)
        wheel = get_mouse_wheel_move()
        if wheel != 0 and mouse_in(0, 182, SW, SH - 70 - 182):
            g.shop_scroll = cl(g.shop_scroll + (-1 if wheel > 0 else 1), 0, max_row)
        g.shop_scroll = cl(g.shop_scroll, 0, max_row)
        _shop_knives(d, g.shop_scroll * step)
        _shop_scroll_bar(rows, vis, max_row, 184, SH - 70 - 182)
    elif g.shop_tab == 1:
        _shop_gun_skins(d)
    else:
        _shop_knife_skins(d)
    if button(SW / 2 - 130, 650, 260, 48, "Geri", 24):
        g.state = "main"


def _shop_scroll_bar(rows, vis, max_row, track_y, track_h):
    if max_row <= 0:
        return
    R(SW - 18, track_y, 4, track_h, C(30, 38, 46, 180))
    frac = min(1.0, vis / float(rows))
    th = max(28, track_h * frac)
    ty = track_y + (track_h - th) * (g.shop_scroll / float(max_row))
    R(SW - 19, ty, 6, th, C(0, 230, 200, 220))
    txt("SCROLL", SW - 74, 162, 11, C(100, 140, 150))


def _shop_stage_bg(cx, cy):
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(9, 0, -1):
        draw_circle(int(cx), int(cy), int(16 * i), C(70, 180, 220, 2))
    end_blend_mode()


def _shop_knife_skins(d):
    ids = [k.kid for k in knives.KNIVES]
    kid = getattr(g, "preview_kid", "knife")
    if kid not in ids:
        kid = ids[0]
    g.preview_kid = kid
    ki = ids.index(kid)
    skin = getattr(g, "preview_knife", "none")
    x, y, w, h = 140, 184, 1000, 250
    panel(x, y, w, h)
    _shop_stage_bg(x + w / 2, y + h / 2)
    rt = getattr(g, "previewrt", None)
    if rt is not None:
        draw_texture_pro(rt.texture, Rectangle(0, 0, 1000, -250),
                         Rectangle(x, y, w, h), Vector2(0, 0), 0.0, WHITE)
    RL(x, y, w, h, C(255, 255, 255, 45), 1)
    txt("BICAK VITRINI", x + 18, y + 10, 13, CYAN)
    txt(knives.by_id(kid).name, x + 18, y + 28, 26, WHITE)
    txt("%d / %d" % (ki + 1, len(ids)), x + 18, y + 60, 11, GRAY)
    s = skins.knife_skin(skin)
    rtxt(s.name.upper(), x + w - 18, y + 16, 20, s.accent)
    owned = d.get("knife_skins", ["none"])
    rtxt("SAHIP" if skin in owned or skin == "none" else "SATIN ALINMADI",
         x + w - 18, y + 44, 11, GRAY)
    txt("Kartlarin uzerine gel: kaplamayi bicakta gor", x + 18, y + h - 24, 13,
        C(170, 182, 194))
    if button(84, 285, 38, 48, "<", 22):
        g.preview_kid = ids[(ki - 1) % len(ids)]
    if button(1158, 285, 38, 48, ">", 22):
        g.preview_kid = ids[(ki + 1) % len(ids)]
    rows = (len(skins.KNIFE_SKINS) + 2) // 3
    step = 194
    top, bottom = 442.0, 648.0
    vis = max(1, int((bottom - top) // step))
    max_row = max(0, rows - vis)
    wheel = get_mouse_wheel_move()
    if wheel != 0 and mouse_in(0, top, SW, bottom - top):
        g.shop_scroll = cl(g.shop_scroll + (-1 if wheel > 0 else 1), 0, max_row)
    g.shop_scroll = cl(g.shop_scroll, 0, max_row)
    _shop_skin_grid(d, "knife", g.shop_scroll * step, top, bottom)
    _shop_scroll_bar(rows, vis, max_row, top + 2, bottom - top - 2)


def _shop_gun_skins(d):
    wi = max(0, min(len(WEAPONS) - 1, int(getattr(g, "preview_weapon", 11))))
    g.preview_weapon = wi
    skin = getattr(g, "preview_skin", "none")
    x, y, w, h = 140, 184, 1000, 250
    panel(x, y, w, h)
    _shop_stage_bg(x + w / 2, y + h / 2)
    rt = getattr(g, "previewrt", None)
    if rt is not None:
        draw_texture_pro(rt.texture, Rectangle(0, 0, 1000, -250),
                         Rectangle(x, y, w, h), Vector2(0, 0), 0.0, WHITE)
    RL(x, y, w, h, C(255, 255, 255, 45), 1)
    txt("SILAH VITRINI", x + 18, y + 10, 13, CYAN)
    txt(WNAMES_TR[wi], x + 18, y + 28, 26, WHITE)
    txt("%d / %d" % (wi + 1, len(WEAPONS)), x + 18, y + 60, 11, GRAY)
    s = skins.gun_skin(skin)
    rtxt(s.name.upper(), x + w - 18, y + 16, 20, s.accent)
    owned = d.get("gun_skins", ["none"])
    rtxt("SAHIP" if skin in owned or skin == "none" else "SATIN ALINMADI",
         x + w - 18, y + 44, 11, GRAY)
    txt("Kartlarin uzerine gel: kaplamayi silahta gor", x + 18, y + h - 24, 13,
        C(170, 182, 194))
    if button(84, 285, 38, 48, "<", 22):
        g.preview_weapon = (wi - 1) % len(WEAPONS)
    if button(1158, 285, 38, 48, ">", 22):
        g.preview_weapon = (wi + 1) % len(WEAPONS)
    rows = (len(skins.GUN_SKINS) + 2) // 3
    step = 216
    top, bottom = 442.0, 648.0
    vis = max(1, int((bottom - top) // step))
    max_row = max(0, rows - vis)
    wheel = get_mouse_wheel_move()
    if wheel != 0 and mouse_in(0, top, SW, bottom - top):
        g.shop_scroll = cl(g.shop_scroll + (-1 if wheel > 0 else 1), 0, max_row)
    g.shop_scroll = cl(g.shop_scroll, 0, max_row)
    _shop_skin_grid(d, "gun", g.shop_scroll * step, top, bottom)
    _shop_scroll_bar(rows, vis, max_row, top + 2, bottom - top - 2)


def _shop_knives(d, scroll=0.0):
    owned = d.get("knives", ["knife"])
    top, bottom, step = 182.0, SH - 70.0, 154.0
    for i, k in enumerate(knives.KNIVES):
        x = 55 + (i % 3) * 395
        y = top + (i // 3) * step - scroll
        if y < top - 0.5 or y + 150 > bottom + 0.5:
            continue
        panel(x, y, 365, 150)
        icons.draw_knife(k.kid, x + 24, y + 4, 317, 68)
        txt(k.name, x + 22, y + 74, 20, k.color)
        txt(k.desc, x + 22, y + 96, 11, GRAY)
        is_owned = k.kid in owned
        if is_owned:
            if d.get("knife") == k.kid:
                button(x + 100, y + 112, 165, 34, "SECILI", 17, active=True, enabled=False)
            else:
                if button(x + 100, y + 112, 165, 34, "KUSAN", 17):
                    d["knife"] = k.kid
                    g.preview_kid = k.kid
                    playerdata.save()
        else:
            if button(x + 100, y + 112, 165, 34, "%d RUH" % k.price, 17,
                      enabled=playerdata.souls() >= k.price):
                if playerdata.spend(k.price):
                    owned.append(k.kid)
                    d["knives"] = owned
                    d["knife"] = k.kid
                    g.preview_kid = k.kid
                    playerdata.save()


def _wrap(s, x, y, w, size, col, limit=3):
    words = s.split()
    lines, cur = [], ""
    for word in words:
        test = (cur + " " + word).strip()
        if cur and tw(test, size) > w:
            lines.append(cur)
            cur = word
        else:
            cur = test
    if cur:
        lines.append(cur)
    for i, line in enumerate(lines[:limit]):
        txt(line, x, y + i * (size + 4), size, col)


def _equip_skin(d, kind, sid):
    if kind == "gun":
        d["gun_skin"] = sid
    else:
        d["knife_skin"] = sid
    playerdata.save()
    if g.p is not None:
        skins.apply(g.p, d)
        if sid == "prime":
            try:
                from weaponskin import APPLIER
                APPLIER.apply_weapon(g.p, kind)
            except Exception:
                pass


def _skin_card(s, kind, d, x, y, w, h):
    if mouse_in(x, y, w, h):
        if kind == "gun":
            g.preview_skin = s.sid
        else:
            g.preview_knife = s.sid
    panel(x, y, w, h)
    sw = min(154.0, w * 0.38)
    skins.draw_swatch(s.sid, x + 14, y + 16, sw, 96)
    if s.best:
        ctxt("EFSANE", x + 14 + sw / 2, y + 118, 14, GOLD)
    elif s.note:
        ctxt(s.note, x + 14 + sw / 2, y + 118, 12, s.accent)
    tx = x + sw + 28
    txt(s.name, tx, y + 14, 23, s.accent)
    _wrap(s.desc, tx, y + 46, w - (tx - x) - 18, 14, GRAY, 4)
    lk = "gun_skins" if kind == "gun" else "knife_skins"
    ck = "gun_skin" if kind == "gun" else "knife_skin"
    owned = list(d.get(lk, ["none"]) or ["none"])
    if "none" not in owned:
        owned.append("none")
    cur = d.get(ck, "none")
    if s.sid in owned:
        if cur == s.sid:
            button(x + w - 158, y + h - 50, 144, 38, "AKTIF", 17, active=True, enabled=False)
        else:
            if button(x + w - 158, y + h - 50, 144, 38, "KUSAN", 17):
                _equip_skin(d, kind, s.sid)
    else:
        if button(x + w - 158, y + h - 50, 144, 38, "%d RUH" % s.price, 17,
                  enabled=playerdata.souls() >= s.price):
            if playerdata.spend(s.price):
                owned.append(s.sid)
                d[lk] = owned
                _equip_skin(d, kind, s.sid)


def _grid_metrics(kind):
    if kind == "gun":
        cols, ch, gy, cw, gx, x0 = 3, 202, 14, 392, 18, 38
    else:
        cols, ch, gy, cw, gx, x0 = 3, 180, 14, 384, 14, 38
    items = skins.GUN_SKINS if kind == "gun" else skins.KNIFE_SKINS
    rows = (len(items) + cols - 1) // cols
    step = ch + gy
    view = SH - 278
    vis = max(1, int(view // step))
    max_row = max(0, rows - vis)
    return cols, ch, gy, cw, gx, x0, rows, step, max_row, vis


def _shop_skin_grid(d, kind, scroll=0.0, top=182.0, bottom=None):
    if bottom is None:
        bottom = SH - 94.0
    items = skins.GUN_SKINS if kind == "gun" else skins.KNIFE_SKINS
    cols, ch, gy, cw, gx, x0 = _grid_metrics(kind)[:6]
    y0 = top + 2 - scroll
    for i, s in enumerate(items):
        x = x0 + (i % cols) * (cw + gx)
        y = y0 + (i // cols) * (ch + gy)
        if y < top - 0.5 or y + ch > bottom + 0.5:
            continue
        _skin_card(s, kind, d, x, y, cw, ch)


def screen_end():
    R(0, 0, SW, SH, C(0, 0, 0, 170))
    fs = sorted(g.FS, key=lambda f: (-f.wins, -f.kills))
    wname = "SALDIRICILAR" if g.winner_team == 0 else "SAVUNMACILAR"
    ctxt("MAC BITTI", SW / 2, 70, 52, CYAN)
    ctxt("%s KAZANDI   %d - %d" % (wname, g.atk_wins, g.dfn_wins), SW / 2, 132, 34, GOLD)
    ctxt("MVP: %s   |   Kazanilan RUH: +%d   |   Toplam RUH: %d" % (g.mvp, g.souls_earned, playerdata.souls()),
         SW / 2, 178, 22, WHITE)
    for i, f in enumerate(fs):
        ctxt("%d. %s   %s   kazanılan %d   kill %d   asist %d   olum %d" % (
            i + 1, f.name, "SAL" if f.team == 0 else "SAV", f.wins, f.kills, f.assists, f.deaths),
            SW / 2, 225 + i * 30, 20, GOLD if f.player else WHITE)
    if button(SW / 2 - 240, 590, 220, 54, "Tekrar Oyna", 22):
        n = getattr(g, "net", None)
        if n and n.get("role"):
            import netplay
            netplay.end_again()
        else:
            mode = getattr(g, "game_mode", "bomb")
            if mode and mode != "bomb":
                gamemodes.start_session(mode)
            else:
                start_match()
    if button(SW / 2 + 20, 590, 220, 54, "Ana Menu", 22):
        g.state = "main"
