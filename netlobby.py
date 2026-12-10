# -*- coding: utf-8 -*-
"""Birlikte Oyna lobisi: LAN sunucu/katil, kaydirilabilir mac ayarlari ve
arkadas takimi secimi. Host maci baslatmadan once arkadasini kendi veya
karsi takima atayabilir."""
from pyray import *

import characters
import gamemodes
import knives
import netdiag
import netplay
import playerdata
import skins
import ui
from config import C, CYAN, GOLD, SH, SW
from state import g
from ui import R, RL, button, ctxt, mouse_in, panel, slider, toggle, txt
from weapons import DIFFS
from world import MAPS

_MUTED = C(128, 136, 146)
_LOCAL_IP = None

_RX, _RY, _RW, _RH = 470, 110, 750, 590
_BODY_X = _RX + 22
_BODY_W = _RW - 72
_BODY_TOP = _RY + 78
_BODY_BOT = _RY + _RH - 70
_FOOT_Y = _RY + _RH - 58
_SCROLL_X = _RX + _RW - 14


def _vt(y, h, vp):
    return y + h > vp[0] and y < vp[1]


def _t(vp, s, x, y, size, col):
    if _vt(y, size, vp):
        txt(s, x, y, size, col)


def _c(vp, s, cx, y, size, col):
    if _vt(y, size, vp):
        ctxt(s, cx, y, size, col)


def _r(vp, x, y, w, h, col):
    if _vt(y, h, vp):
        R(x, y, w, h, col)


def _rl(vp, x, y, w, h, col, t=1):
    if _vt(y, h, vp):
        RL(x, y, w, h, col, t)


def _b(vp, x, y, w, h, label, size=18, active=False, enabled=True):
    return _vt(y, h, vp) and button(x, y, w, h, label, size, active=active, enabled=enabled)


def _sl(vp, x, y, w, label, val, lo, hi, fmt="%.0f"):
    if not _vt(y, 58, vp):
        return val
    return slider(x, y, w, label, val, lo, hi, fmt)


def _field(vp, edit_id, x, y, w, value, ok, maxlen, size=22):
    if not _vt(y, 40, vp):
        if g.edit == edit_id:
            g.edit = -1
        return value
    act = g.edit == edit_id
    R(x, y, w, 40, C(20, 28, 38, 240))
    RL(x, y, w, 40, CYAN if act else C(0, 230, 200, 90), 2)
    cur = value + ("_" if act and int(get_time() * 2) % 2 == 0 else "")
    txt(cur, x + 10, y + 8, size, WHITE)
    if is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        if mouse_in(x, y, w, 40):
            g.edit = edit_id
            for _ in range(8):
                if get_char_pressed() == 0:
                    break
        elif act:
            g.edit = -1
    if act:
        while True:
            ch = get_char_pressed()
            if ch == 0:
                break
            c = chr(ch)
            if ch >= 32 and ok(c) and len(value) < maxlen:
                value += c
        if is_key_pressed(KEY_BACKSPACE) and value:
            value = value[:-1]
        if is_key_pressed(KEY_ENTER) or is_key_pressed(KEY_ESCAPE):
            g.edit = -1
    return value


def _name_field(edit_id, x, y, w):
    act = g.edit == edit_id
    R(x, y, w, 40, C(20, 28, 38, 240))
    RL(x, y, w, 40, CYAN if act else C(0, 230, 200, 90), 2)
    cur = g.names[7] + ("_" if act and int(get_time() * 2) % 2 == 0 else "")
    txt(cur, x + 10, y + 8, 22, WHITE)
    if is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        if mouse_in(x, y, w, 40):
            g.edit = edit_id
            for _ in range(8):
                if get_char_pressed() == 0:
                    break
        elif act:
            g.edit = -1
    if act:
        while True:
            ch = get_char_pressed()
            if ch == 0:
                break
            if ch >= 32 and len(g.names[7]) < 14:
                g.names[7] += chr(ch)
        if is_key_pressed(KEY_BACKSPACE) and g.names[7]:
            g.names[7] = g.names[7][:-1]
        if is_key_pressed(KEY_ENTER) or is_key_pressed(KEY_ESCAPE):
            g.edit = -1


def _section(vp, x, y, title):
    _t(vp, title, x, y, 15, GOLD)
    _r(vp, x, y + 22, _BODY_W, 1, C(255, 255, 255, 32))
    return y + 34


def _guard_ui(vp, x, y):
    """Host: hile korumasini ac/kapat (istemciler hile kullanamaz)."""
    prev = bool(getattr(g, "cheat_guard", True))
    val = toggle(x, y, "HILE KORUMASI", prev)
    if val != prev:
        netplay.set_guard(val)
    col = C(120, 230, 160) if val else C(255, 166, 64)
    _t(vp, "ACIK - arkadaslar hile modunu kullanamaz." if val
       else "KAPALI - herkes hile acabilir.", x, y + 34, 12, col)
    return y + 54


def _content_settings(vp, x, y, live, show_bots=True):
    """Mac ayarlari bolumu; kullanilan yuksekligi dondurur."""
    y0 = y
    if show_bots:
        _t(vp, "Müttefik bot", x, y + 6, 16, WHITE)
        if live:
            if _b(vp, x + 150, y, 34, 30, "-", 18):
                g.ally_bots = max(0, g.ally_bots - 1)
            _c(vp, str(g.ally_bots), x + 212, y + 5, 19, CYAN)
            if _b(vp, x + 240, y, 34, 30, "+", 18):
                g.ally_bots = min(3, g.ally_bots + 1)
        else:
            _t(vp, str(g.ally_bots), x + 160, y + 5, 19, _MUTED)
        y += 44
        _t(vp, "Düşman bot", x, y + 6, 16, WHITE)
        if live:
            if _b(vp, x + 150, y, 34, 30, "-", 18):
                g.enemy_bots = max(0, g.enemy_bots - 1)
            _c(vp, str(g.enemy_bots), x + 212, y + 5, 19, CYAN)
            if _b(vp, x + 240, y, 34, 30, "+", 18):
                g.enemy_bots = min(5, g.enemy_bots + 1)
        else:
            _t(vp, str(g.enemy_bots), x + 160, y + 5, 19, _MUTED)
        y += 48
    _t(vp, "Zorluk", x, y + 6, 16, WHITE)
    y += 28
    bw, gap = 124, 8
    for i, (nm, _d) in enumerate(DIFFS):
        if _b(vp, x + i * (bw + gap), y, bw, 32, nm, 12,
              active=(g.diff == i), enabled=live):
            g.diff = i
    y += 44
    g.target = int(round(_sl(vp, x, y, min(400, _BODY_W), "Tur hedefi",
                             g.target, 1, 30, "%.0f")))
    y += 66
    _t(vp, "Harita", x, y + 6, 16, WHITE)
    y += 30
    picks = [("Rastgele", -1)] + [(m["short"], i) for i, m in enumerate(MAPS)]
    for i, (nm, idx) in enumerate(picks):
        bx = x + (i % 3) * 226
        by = y + (i // 3) * 40
        if _b(vp, bx, by, 218, 34, nm, 12, active=(g.map_pick == idx), enabled=live):
            g.map_pick = idx
    y += 2 * 40
    return y - y0


def _local_ip():
    global _LOCAL_IP
    if _LOCAL_IP is None:
        _LOCAL_IP = netplay.local_ip()
    return _LOCAL_IP


def _content_host_setup(n, vp, x, y):
    y0 = y
    y = _section(vp, x, y, "ADRES")
    _t(vp, "LAN uzerinden arkadasinla oyna. Sunucuyu sen kurarsin.", x, y, 14, _MUTED)
    y += 26
    main_ip = _local_ip()
    pnum = n.get("port_s", "7777")
    _t(vp, "%s:%s" % (main_ip, pnum), x, y, 34, GOLD)
    y += 48
    others = [ip for ip in netdiag.lan_ips(main_ip) if ip != main_ip][:3]
    for ip in others:
        _t(vp, "veya   %s:%s" % (ip, pnum), x, y, 14, C(210, 220, 230))
        y += 20
    if others:
        y += 6
    _t(vp, "Arkadasin KATIL sekmesine bu IP ve portu yazsin.", x, y, 13, _MUTED)
    y += 28
    _t(vp, "PORT", x, y, 14, _MUTED)
    y += 20
    n["port_s"] = _field(vp, 22, x, y, 170, n.get("port_s", "7777"), str.isdigit, 5)
    y += 52
    _t(vp, "Oneri: 1024-65535 arasi bos bir port sec.", x, y, 12, _MUTED)
    y += 32
    y = _guard_ui(vp, x, y + 4)
    y = _section(vp, x, y + 6, "MAC AYARLARI")
    y += _content_settings(vp, x, y, True, False) + 8
    _t(vp, "10 koltuk: arkadaslar otomatik oturur, bos koltuga bot eklenir.", x, y, 12, _MUTED)
    y += 24
    _t(vp, "Port sorunlari netplay.log dosyasina detaylica yazilir.", x, y, 12, _MUTED)
    y += 24
    y = _error_block(n, vp, x, y + 6)
    return y - y0


def _content_join(n, vp, x, y):
    y0 = y
    y = _section(vp, x, y, "SUNUCU ADRESI")
    _t(vp, "SUNUCU IP", x, y, 14, _MUTED)
    y += 20
    n["ip"] = _field(vp, 23, x, y, 300, n.get("ip", ""),
                     lambda c: c.isdigit() or c == ".", 15)
    y += 48
    _t(vp, "PORT", x, y, 14, _MUTED)
    y += 20
    n["port_s"] = _field(vp, 22, x, y, 120, n.get("port_s", "7777"), str.isdigit, 5)
    y += 52
    _t(vp, "Arkadasin SUNUCU OL deyip verdigi adresi gir.", x, y, 13, _MUTED)
    y += 28
    _t(vp, "Takimini sunucu secer; ayni veya karsi takimda oynarsin.", x, y, 12, _MUTED)
    y += 24
    _t(vp, "Baglaninca mac ayarlari sunucudan gelir.", x, y, 12, _MUTED)
    y += 24
    y = _error_block(n, vp, x, y + 8)
    return y - y0


def _seat_box(vp, x, y, w, h, idx, seat):
    if not _vt(y, h, vp):
        return
    hov = mouse_in(x, y, w, h)
    if seat is None:
        _r(vp, x, y, w, h, C(26, 12, 14, 225))
        _rl(vp, x, y, w, h, C(255, 60, 80, 150 if hov else 80), 1)
        _t(vp, str(idx + 1), x + 6, y + 3, 10, _MUTED)
        cx, cy = x + w / 2, y + h / 2 - 8
        draw_line_ex(Vector2(cx - 16, cy - 16), Vector2(cx + 16, cy + 16), 3.0, C(255, 70, 90))
        draw_line_ex(Vector2(cx + 16, cy - 16), Vector2(cx - 16, cy + 16), 3.0, C(255, 70, 90))
        _c(vp, "BOT KAPALI", x + w / 2, y + 62, 11, C(255, 120, 130))
        if hov and is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
            netplay.seat_toggle_bot(idx)
    elif seat.get("bot"):
        _r(vp, x, y, w, h, C(28, 24, 12, 225))
        _rl(vp, x, y, w, h, C(255, 205, 70, 130 if hov else 70), 1)
        _t(vp, str(idx + 1), x + 6, y + 3, 10, _MUTED)
        _c(vp, (seat.get("name") or "BOT")[:14], x + w / 2, y + 24, 14, GOLD)
        _c(vp, "BOT", x + w / 2, y + 46, 10, GOLD)
        _c(vp, "KAPAT", x + w / 2, y + 64, 9,
           C(255, 205, 70, 180) if hov else C(255, 205, 70, 80))
        if hov and is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
            netplay.seat_toggle_bot(idx)
    else:
        _r(vp, x, y, w, h, C(16, 24, 32, 235))
        _rl(vp, x, y, w, h, C(0, 230, 200, 100 if hov else 70), 1)
        _t(vp, str(idx + 1), x + 6, y + 3, 10, _MUTED)
        _c(vp, (seat.get("name") or "OYUNCU")[:14], x + w / 2, y + 24, 14, CYAN)
        tag = "SEN" if int(seat.get("uid", -1)) == 0 else "OYUNCU"
        _c(vp, tag, x + w / 2, y + 46, 10, _MUTED)
        _c(vp, "TAKIM DEGISTIR", x + w / 2, y + 64, 9,
           C(0, 230, 200, 180) if hov else C(0, 230, 200, 80))
        if hov and is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
            netplay.seat_toggle_team(idx)


def _content_seats(n, vp, x, y):
    y0 = y
    seats = netplay._ensure_seats(n)
    humans = sum(1 for s in seats if s and not s.get("bot"))
    bots = sum(1 for s in seats if s and s.get("bot"))
    _t(vp, "KADRO  %d/10   INSAN: %d   BOT: %d" % (humans + bots, humans, bots),
       x, y, 15, GOLD)
    y += 28
    bw, gap = 126, 12
    for team in (0, 1):
        lo, hi = team * netplay.TEAM_SIZE, (team + 1) * netplay.TEAM_SIZE
        occ = sum(1 for i in range(lo, hi) if seats[i])
        label = "TAKIM 1  SALDIRI" if team == 0 else "TAKIM 2  SAVUNMA"
        _t(vp, "%s   (%d/%d)" % (label, occ, netplay.TEAM_SIZE), x, y, 14, WHITE)
        y += 22
        for i in range(lo, hi):
            _seat_box(vp, x + (i - lo) * (bw + gap), y, bw, 84, i, seats[i])
        y += 84 + 16
    _t(vp, "BOT koltuga tikla: kapat (kirmizi X) | Kirmizi X'e tikla: BOT ac | oyuncuya tikla: karsi takima tasi.",
       x, y, 12, _MUTED)
    y += 22
    return y - y0


def _content_host_live(n, vp, x, y):
    y0 = y
    y = _section(vp, x, y, "SUNUCU")
    main_ip = n.get("ip") or _local_ip()
    pnum = int(n.get("port", 7777))
    _t(vp, "%s:%d" % (main_ip, pnum), x, y, 32, GOLD)
    y += 44
    others = [ip for ip in netdiag.lan_ips(main_ip) if ip != main_ip][:3]
    for ip in others:
        _t(vp, "veya   %s:%d" % (ip, pnum), x, y, 14, C(210, 220, 230))
        y += 20
    if others:
        y += 6
    _t(vp, "Arkadaslarin KATIL alanina bu adresi girsin.", x, y, 13, _MUTED)
    y += 28
    if n.get("port_note"):
        _t(vp, n["port_note"], x, y, 13, C(255, 166, 64))
        y += 22
    y = _guard_ui(vp, x, y + 2)
    y += _content_seats(n, vp, x, y) + 8
    y = _section(vp, x, y, "MAC AYARLARI")
    y += _content_settings(vp, x, y, True, False) + 8
    _t(vp, "Bos koltuklar mac basinda BOT ile doldurulur.", x, y, 12, _MUTED)
    y += 22
    _t(vp, "Port sorunlari netplay.log dosyasina detaylica yazilir.", x, y, 12, _MUTED)
    y += 22
    return y - y0


def _error_block(n, vp, x, y):
    """Son hata kodunu, sebebini ve cozum onerilerini gosterir."""
    code = n.get("error_code")
    if not code:
        return y
    y = _section(vp, x, y, "SON HATA")
    _t(vp, netdiag.label(code), x, y, 15, C(255, 90, 90))
    y += 24
    if n.get("error_cause"):
        _t(vp, n["error_cause"], x, y, 13, C(220, 170, 170))
        y += 22
    for i, fx in enumerate((n.get("error_fix") or [])[:3], 1):
        _t(vp, "%d) %s" % (i, fx), x, y, 13, C(205, 215, 225))
        y += 21
    _t(vp, "Teknik ayrinti: netplay.log", x, y, 12, _MUTED)
    y += 20
    return y


def _content_client(n, vp, x, y):
    y0 = y
    y = _section(vp, x, y, "BAGLANTI")
    _t(vp, "%s:%d" % (n.get("ip", "?"), int(n.get("port", 7777))), x, y, 32, GOLD)
    y += 44
    _t(vp, "DURUM: %s" % (n.get("status") or "BAGLANIYOR"), x, y, 17, WHITE)
    y += 34
    if n.get("port_note"):
        _t(vp, n["port_note"], x, y, 13, C(255, 166, 64))
        y += 22
    _t(vp, "Sunucu maci baslatinca otomatik giris yapilir.", x, y, 13, _MUTED)
    y += 26
    _t(vp, "Sunucu takimini ve bot ayarlarini belirler.", x, y, 13, _MUTED)
    y += 26
    y = _error_block(n, vp, x, y + 6)
    return y - y0


def _scroll(n, vp, content_h):
    view_h = vp[1] - vp[0]
    max_s = max(0.0, content_h - view_h)
    if mouse_in(_RX, vp[0], _RW, view_h):
        wh = get_mouse_wheel_move()
        if wh:
            n["scroll"] = float(n.get("scroll", 0.0)) - wh * 56.0
    n["scroll"] = max(0.0, min(max_s, float(n.get("scroll", 0.0))))
    return n["scroll"], max_s


def _clip(vp):
    top, bot = vp
    ui.set_clip(_BODY_X, top, _BODY_W, bot - top)
    sc = ui.VIEW_SCALE
    begin_scissor_mode(int(ui.VIEW_OX + _BODY_X * sc), int(ui.VIEW_OY + top * sc),
                       int(_BODY_W * sc), int((bot - top) * sc))


def _unclip():
    end_scissor_mode()
    ui.clear_clip()


def _scrollbar(vp, scroll, max_s):
    if max_s <= 0.0:
        return
    view_h = vp[1] - vp[0]
    R(_SCROLL_X, vp[0], 4, view_h, C(255, 255, 255, 30))
    bar_h = max(40.0, view_h * view_h / (view_h + max_s))
    bar_y = vp[0] + (view_h - bar_h) * (scroll / max_s)
    R(_SCROLL_X, bar_y, 4, bar_h, CYAN)


def _left_panel(n):
    panel(60, 110, 380, 590)
    txt("OYUNCU", 90, 126, 20, GOLD)
    txt("Ad", 90, 160, 15, _MUTED)
    _name_field(21, 90, 182, 320)
    d = playerdata.data()
    ch = characters.get(g.char)
    kn = knives.by_id(d.get("knife", "knife"))
    gs = skins.gun_skin(d.get("gun_skin", "none"))
    ks = skins.knife_skin(d.get("knife_skin", "none"))
    txt("KARAKTER: %s" % ch.name, 90, 248, 16, WHITE)
    txt("BICAK: %s" % kn.name, 90, 274, 16, WHITE)
    txt("SILAH KAPLAMA: %s" % gs.name, 90, 300, 16, WHITE)
    txt("BICAK KAPLAMA: %s" % ks.name, 90, 326, 16, WHITE)
    txt("Senin skin ve karakterin sana,", 90, 374, 14, _MUTED)
    txt("arkadasinki ona uygulanir.", 90, 394, 14, _MUTED)
    txt("Takimlari sunucu secer: ayni veya", 90, 438, 14, _MUTED)
    txt("karsi takimda oynayabilirsiniz.", 90, 458, 14, _MUTED)
    txt("Hasar ve kill sunucuda cozulur:", 90, 502, 14, _MUTED)
    txt("atis/bicak olaylari host'a gider.", 90, 522, 14, _MUTED)
    if button(90, 590, 320, 46, "ANA MENU", 18):
        netplay.close_all()
        g.state = "main"
        return True
    return False


def _tabs(n):
    mode = n.get("mode", "host")
    if button(_RX + 22, _RY + 14, 220, 44, "SUNUCU OL", 18, active=(mode == "host")):
        if mode != "host":
            n["mode"] = "host"
            n["scroll"] = 0.0
    if button(_RX + 258, _RY + 14, 220, 44, "KATIL", 18, active=(mode == "join")):
        if mode != "join":
            n["mode"] = "join"
            n["scroll"] = 0.0


def _name_ready():
    nm = (g.names[7] or "").strip()
    return bool(nm) and nm.casefold() != "oyuncu"


def _footer_setup(n, mode):
    ready = _name_ready()
    if not ready:
        txt("LUTFEN KENDI ISMINI YAZ (isim zorunlu).", _RX + 30, _FOOT_Y - 24, 13,
            C(255, 166, 64))
    if mode == "host":
        if button(_RX + 30, _FOOT_Y, 320, 46, "SUNUCUYU AC", 20, enabled=ready):
            try:
                pnum = int(n.get("port_s") or netplay.PORT_DEFAULT)
            except Exception:
                pnum = netplay.PORT_DEFAULT
            netplay.host_start(max(1024, min(65535, pnum)))
        txt("Port acilinca bu ekran sunucu durumuna gecer.", _RX + 368, _FOOT_Y + 16, 12, _MUTED)
    else:
        if button(_RX + 30, _FOOT_Y, 300, 46, "KATIL", 20, enabled=ready):
            addr = (n.get("ip") or "").strip()
            if not addr:
                netdiag.set_error(n, "NET-001")
            else:
                try:
                    pnum = int(n.get("port_s") or netplay.PORT_DEFAULT)
                except Exception:
                    pnum = netplay.PORT_DEFAULT
                netplay.client_start(addr, max(1024, min(65535, pnum)))
        txt("Sunucu adresi arkadasindan alinir.", _RX + 348, _FOOT_Y + 16, 12, _MUTED)


def _footer_host_live(n):
    remotes = [r for r in list(n.get("remotes") or [])
               if r.get("link") is not None and r["link"].alive]
    waiting = [r for r in remotes if not r.get("profile")]
    ready = not waiting
    label = "MACI BASLAT" if ready else "BAGLANMA BEKLENIYOR"
    if button(_RX + 30, _FOOT_Y, 330, 46, label, 18, enabled=ready):
        _begin_host()
        return True
    if button(_RX + 376, _FOOT_Y, 200, 46, "IPTAL", 18):
        netplay.close_all()
        return False
    return True


def _footer_client(n):
    if button(_RX + 30, _FOOT_Y, 260, 46, "IPTAL", 18):
        netplay.close_all()


def screen_net():
    n = netplay._net()
    R(0, 0, SW, SH, C(3, 5, 7, 180))
    ctxt("BIRLIKTE OYNA", SW / 2, 26, 50, CYAN)
    ctxt("LAN uzerinden arkadaslarinla ayni veya karsi takimda oyna", SW / 2, 82, 16, _MUTED)
    res = netplay.lobby_poll()
    if res == "start_host":
        _begin_host()
        return
    if res == "start_client":
        _begin_client()
        return
    if _left_panel(n):
        return

    panel(_RX, _RY, _RW, _RH)
    role = n.get("role")
    vp = (_BODY_TOP, _BODY_BOT)
    if not role:
        mode = n.get("mode", "host")
        ctx = "lobby-" + mode
        _tabs(n)
        if n.get("_ui_ctx") != ctx:
            n["_ui_ctx"] = ctx
            n["scroll"] = 0.0
            n["content_h"] = 0.0
        scroll, _max_s = _scroll(n, vp, float(n.get("content_h", 0.0)))
        y = vp[0] + 8 - scroll
        _clip(vp)
        if mode == "host":
            h = _content_host_setup(n, vp, _BODY_X, y)
        else:
            h = _content_join(n, vp, _BODY_X, y)
        _unclip()
        n["content_h"] = h
        _scrollbar(vp, scroll, max(0.0, h - (vp[1] - vp[0])))
        _footer_setup(n, mode)
    elif role == "host":
        ctx = "host-live"
        if n.get("_ui_ctx") != ctx:
            n["_ui_ctx"] = ctx
            n["scroll"] = 0.0
            n["content_h"] = 0.0
        scroll, _max_s = _scroll(n, vp, float(n.get("content_h", 0.0)))
        y = vp[0] + 8 - scroll
        _clip(vp)
        h = _content_host_live(n, vp, _BODY_X, y)
        _unclip()
        n["content_h"] = h
        _scrollbar(vp, scroll, max(0.0, h - (vp[1] - vp[0])))
        _footer_host_live(n)
    else:
        ctx = "client-live"
        if n.get("_ui_ctx") != ctx:
            n["_ui_ctx"] = ctx
            n["scroll"] = 0.0
            n["content_h"] = 0.0
        scroll, _max_s = _scroll(n, vp, float(n.get("content_h", 0.0)))
        y = vp[0] + 8 - scroll
        _clip(vp)
        h = _content_client(n, vp, _BODY_X, y)
        _unclip()
        n["content_h"] = h
        _scrollbar(vp, scroll, max(0.0, h - (vp[1] - vp[0])))
        _footer_client(n)
    if n.get("error") or n.get("error_code"):
        code = n.get("error_code") or ""
        title = n.get("error_title") or n.get("error") or "BILINMEYEN HATA"
        head = ("[%s] %s" % (code, title)) if code else title
        cx = 250.0
        ctxt(head[:52], cx, 646, 15, C(255, 90, 90))
        fx = n.get("error_fix") or []
        hint = fx[0] if fx else "Ayrinti icin netplay.log dosyasina bak."
        ctxt(hint[:64], cx, 668, 13, C(255, 155, 155))


def _begin_host():
    netplay._net()["last_hp"] = 100.0
    if not netplay.host_welcome():
        netplay.close_all()
        return
    g.game_mode = "bomb"
    gamemodes.MANAGER.stop()
    netplay.launch_match()


def _begin_client():
    netplay.client_begin()
    g.game_mode = "bomb"
    gamemodes.MANAGER.stop()
    netplay.launch_match()
