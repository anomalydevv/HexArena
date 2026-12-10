# -*- coding: utf-8 -*-
"""LAN cok oyunculu: host-otoriter TCP senkron (oyuncular, botlar, round/bomba/skor).

Mimari:
  * Host  : tam oyun simulasyonunu calistirir (botlar, bomba, round, skor).
            Ayni anda MAX_CLIENTS arkadasi kabul eder; her oyuncunun takimini
            lobide ayri ayri secer.
  * Client: kendi hareketini yerel oynatir; diger oyuncu/bot/kosul durumunu
            host snapshot'larindan alir. Hasar cozumlemesi host tarafindadir:
            atis/bicak/bomba/skill olaylari host'a gonderilir, host yeniden oynatir.
  * Kimlik: her savascinin sabit `uid`'si vardir (host=0, arkadaslar=1..N,
            botlar=1000+). Snapshot'lar uid ile eslesir; boylece 2+ client
            ayni anda oynayabilir.
  * Protokol: satir tabanli JSON (TCP). Sadece stdlib kullanir; pyray'a
    bagimlilik yoktur.
"""
import json
import math
import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import playerdata
import netdiag
from state import g

SNAP_HZ = 30.0
PORT_DEFAULT = 7777
DISCOVERY_PORT = 47777
DISCOVERY_MAGIC = b"HEXARENA-DISCOVER-1"
MAX_CLIENTS = 9
SEATS = 10
TEAM_SIZE = 5
LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "netplay.log")


def _log(msg):
    try:
        with open(LOG_PATH, "a", encoding="utf-8", errors="replace") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


def _log_firewall():
    try:
        import subprocess

        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             "Get-NetFirewallProfile | Select-Object Name,Enabled | ConvertTo-Json -Compress"],
            timeout=4, stderr=subprocess.DEVNULL)
        _log("FIREWALL %s" % out.decode("utf-8", "replace").strip())
    except Exception as e:
        _log("FIREWALL QUERY FAIL %r" % (e,))


def _ensure_seats(n):
    seats = n.get("seats")
    if not isinstance(seats, list) or len(seats) != SEATS:
        seats = [None] * SEATS
        n["seats"] = seats
    host_name = (g.names[7] or "Host").strip()[:14] or "Host"
    host_seat = None
    for s in seats:
        if s and s.get("uid") == 0:
            host_seat = s
            break
    if host_seat is None:
        host_seat = {"uid": 0, "name": host_name}
        if seats[0] is None or seats[0].get("bot"):
            seats[0] = host_seat
        else:
            for i in range(SEATS):
                if seats[i] is None or seats[i].get("bot"):
                    seats[i] = host_seat
                    break
    else:
        host_seat["name"] = host_name
    return seats


def _seat_team(idx):
    return 0 if idx < TEAM_SIZE else 1


def _seat_of_uid(n, uid):
    for i, s in enumerate(_ensure_seats(n)):
        if s and s.get("uid") == uid:
            return i
    return -1


def _free_seat(n, uid, as_bot=False):
    seats = _ensure_seats(n)
    i = _seat_of_uid(n, uid)
    if i >= 0 and int(seats[i].get("uid", -1)) != 0:
        if as_bot:
            seats[i] = {"bot": True, "name": _bot_name(i), "diff": int(g.diff)}
            _log("SEAT FREE->BOT uid=%s seat=%d" % (uid, i))
        else:
            seats[i] = None
            _log("SEAT FREE uid=%s seat=%d" % (uid, i))


def _seat_human(n, uid, profile):
    seats = _ensure_seats(n)
    name = ((profile or {}).get("name") or "Arkadas").strip()[:14] or "Arkadas"
    i = _seat_of_uid(n, uid)
    if i >= 0:
        seats[i] = {"uid": uid, "name": name}
        return i
    for i in range(SEATS):
        if seats[i] is None:
            seats[i] = {"uid": uid, "name": name}
            _log("SEAT HUMAN uid=%s seat=%d team=%d name=%s"
                 % (uid, i, _seat_team(i), name))
            return i
    humans = [sum(1 for s in seats[:TEAM_SIZE] if s and not s.get("bot")),
              sum(1 for s in seats[TEAM_SIZE:] if s and not s.get("bot"))]
    team = 0 if humans[0] <= humans[1] else 1
    lo, hi = (0, TEAM_SIZE) if team == 0 else (TEAM_SIZE, SEATS)
    for i in range(lo, hi):
        if seats[i] and seats[i].get("bot"):
            seats[i] = {"uid": uid, "name": name}
            _log("SEAT HUMAN REPLACED BOT uid=%s seat=%d team=%d name=%s"
                 % (uid, i, _seat_team(i), name))
            return i
    return -1


def _bot_name(idx):
    return "BOT %d" % (idx + 1)


def _make_bot_seat(n, idx):
    seats = _ensure_seats(n)
    if not 0 <= idx < SEATS or seats[idx] is not None:
        return False
    seats[idx] = {"bot": True, "name": _bot_name(idx), "diff": int(g.diff)}
    _log("SEAT BOT ADD seat=%d team=%d name=%s diff=%d"
         % (idx, _seat_team(idx), seats[idx]["name"], seats[idx]["diff"]))
    return True


def seat_toggle_bot(idx):
    n = _net()
    if n.get("role") != "host":
        return
    seats = _ensure_seats(n)
    if not 0 <= idx < SEATS:
        return
    if seats[idx] is None:
        if _make_bot_seat(n, idx):
            _log("UI bot eklendi seat=%d" % idx)
    elif seats[idx].get("bot"):
        seats[idx] = None
        _log("SEAT BOT REMOVE seat=%d" % idx)


def seat_toggle_team(idx):
    """Host: bir oyuncuyu (host dahil) karsi takima tasir.

    Bos koltuk varsa oraya tasir; yoksa karsi takimdaki bir BOT ile veya
    baska bir oyuncuyla yer degistirir. Boylece takimlar dengelenebilir."""
    n = _net()
    if n.get("role") != "host":
        return
    seats = _ensure_seats(n)
    if not 0 <= idx < SEATS:
        return
    seat = seats[idx]
    if not seat or seat.get("bot"):
        return
    if _seat_team(idx) == 0:
        lo, hi, dst_team = TEAM_SIZE, SEATS, 1
    else:
        lo, hi, dst_team = 0, TEAM_SIZE, 0
    target = None
    for i in range(lo, hi):
        if seats[i] is None:
            target = i
            break
    if target is None:
        for i in range(lo, hi):
            if seats[i] and seats[i].get("bot"):
                target = i
                break
    if target is None:
        for i in range(lo, hi):
            if seats[i] and not seats[i].get("bot"):
                target = i
                break
    if target is None:
        return
    other = seats[target]
    seats[target] = seat
    seats[idx] = other
    _log("SEAT TEAM MOVE uid=%s seat=%d->%d team=%d"
         % (seat.get("uid"), idx, target, dst_team))


def _fill_seats(n):
    seats = _ensure_seats(n)
    added = 0
    for i in range(1, SEATS):
        if seats[i] is None:
            if _make_bot_seat(n, i):
                added += 1
    if added:
        _log("SEATS AUTO FILL bots=%d total=%d" % (added, SEATS))
    return added



def _net():
    if not hasattr(g, "net"):
        g.net = {}
    n = g.net
    n.setdefault("role", None)
    n.setdefault("active", False)
    n.setdefault("listening", False)
    n.setdefault("connecting", False)
    n.setdefault("link", None)
    n.setdefault("listener", None)
    n.setdefault("listening_port", PORT_DEFAULT)
    n.setdefault("ip", "")
    n.setdefault("port", PORT_DEFAULT)
    n.setdefault("port_s", str(PORT_DEFAULT))
    n.setdefault("mode", "host")
    n.setdefault("status", "")
    n.setdefault("error", "")
    n.setdefault("error_code", "")
    n.setdefault("error_title", "")
    n.setdefault("error_cause", "")
    n.setdefault("error_fix", [])
    n.setdefault("error_detail", "")
    n.setdefault("discovery_sock", None)
    n.setdefault("discovered", [])
    n.setdefault("remote", None)
    n.setdefault("settings", None)
    n.setdefault("roster", None)
    n.setdefault("uid", None)
    n.setdefault("remotes", [])
    n.setdefault("next_uid", 1)
    n.setdefault("seats", [])
    n.setdefault("port_note", "")
    n.setdefault("friend_team", 0)
    n.setdefault("self_team", 0)
    n.setdefault("scroll", 0.0)
    n.setdefault("content_h", 0.0)
    n.setdefault("events", [])
    n.setdefault("targets", {})
    n.setdefault("snap", None)
    n.setdefault("t_acc", 0.0)
    n.setdefault("round_seen", 0)
    n.setdefault("teleport", False)
    n.setdefault("remote_e", False)
    n.setdefault("cheat_guard", True)
    n.setdefault("last_hp", 100.0)
    n.setdefault("last_alive", True)
    n.setdefault("last_kills", 0)
    return n


def is_host():
    n = getattr(g, "net", None)
    return bool(n and n.get("active") and n.get("role") == "host")


def is_client():
    n = getattr(g, "net", None)
    return bool(n and n.get("active") and n.get("role") == "client")


def in_net():
    return is_host() or is_client()


def cheat_locked():
    """Istemci, sunucunun hile korumasina takiliyorsa hile kullanilamaz."""
    n = getattr(g, "net", None)
    if not n or n.get("role") != "client":
        return False
    return bool(n.get("cheat_guard", True))


def set_guard(on):
    """Host: hile korumasini ac/kapat ve istemcilere hemen bildir."""
    g.cheat_guard = bool(on)
    n = getattr(g, "net", None)
    if not n or n.get("role") != "host":
        return
    for r in list(n.get("remotes") or []):
        link = r.get("link")
        if link is not None and link.alive:
            try:
                link.send({"t": "guard", "on": 1 if g.cheat_guard else 0})
            except Exception:
                pass
    _log("HOST GUARD %s" % ("ON" if g.cheat_guard else "OFF"))


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ip = "127.0.0.1"
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        pass
    finally:
        s.close()
    if ip.startswith("127."):
        result = {}

        def _res():
            try:
                result["ip"] = socket.gethostbyname(socket.gethostname())
            except Exception:
                pass

        th = threading.Thread(target=_res, daemon=True)
        th.start()
        th.join(0.5)
        ip = result.get("ip", ip)
    return ip


def profile_local():
    pd = playerdata.data()
    return {
        "name": (g.names[7] or "Oyuncu").strip()[:14],
        "char": pd.get("character", "hex"),
        "gun_skin": pd.get("gun_skin", "none"),
        "knife": pd.get("knife", "knife"),
        "knife_skin": pd.get("knife_skin", "none"),
    }


def _fighter_by_uid(uid):
    for f in g.FS:
        if getattr(f, "uid", None) == uid:
            return f
    return None


class Link:
    def __init__(self, sock):
        self.sock = sock
        self.inbox = []
        self.lock = threading.Lock()
        self.wlock = threading.Lock()
        self.send_q = []
        self.alive = True
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._writer, daemon=True).start()

    def _reader(self):
        try:
            buf = b""
            self.sock.settimeout(None)
            while self.alive:
                chunk = self.sock.recv(65536)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        msg = json.loads(line.decode("utf-8", "replace"))
                    except Exception:
                        continue
                    if not isinstance(msg, dict):
                        continue
                    with self.lock:
                        self.inbox.append(msg)
        except Exception:
            pass
        self.alive = False

    def _writer(self):
        while self.alive:
            with self.wlock:
                batch, self.send_q = self.send_q, []
            for data in batch:
                try:
                    self.sock.sendall(data)
                except Exception:
                    self.alive = False
                    return
            time.sleep(0.004)

    def send(self, msg):
        if not self.alive:
            return
        try:
            data = (json.dumps(msg, separators=(",", ":")) + "\n").encode("utf-8")
        except Exception:
            return
        with self.wlock:
            self.send_q.append(data)

    def poll(self):
        with self.lock:
            msgs, self.inbox = self.inbox, []
        return msgs

    def close(self):
        self.alive = False
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


def close_all(msg=""):
    n = _net()
    ls = n.get("listener")
    if ls is not None:
        try:
            ls.close()
        except Exception:
            pass
    udp = n.get("discovery_sock")
    if udp is not None:
        try:
            udp.close()
        except Exception:
            pass
    for r in list(n.get("remotes") or []):
        link = r.get("link")
        if link is not None:
            link.close()
    link = n.get("link")
    if link is not None:
        link.close()
    n["listener"] = None
    n["discovery_sock"] = None
    n["discovered"] = []
    n["link"] = None
    n["listening"] = False
    n["connecting"] = False
    n["active"] = False
    n["role"] = None
    n["events"] = []
    n["remotes"] = []
    n["next_uid"] = 1
    n["seats"] = []
    n["port_note"] = ""
    n["roster"] = None
    n["uid"] = None
    n["snap"] = None
    n["targets"] = {}
    n["status"] = ""
    if msg:
        netdiag.set_error(n, "NET-201", msg)
    else:
        netdiag.clear_error(n)
    n["remote"] = None
    n["settings"] = None
    n["self_team"] = 0
    n["t_acc"] = 0.0
    n["round_seen"] = 0
    n["teleport"] = False
    n["remote_e"] = False


def leave_match(msg=""):
    close_all()
    g.paused = False
    g.market = False
    if msg:
        _net()["error"] = msg
    g.state = "main"


def host_close_match(reason="Host oyunu kapatti (sunucu sahibi cikti)."):
    """Host cikarken tum istemcilere haber verir, sonra sunucuyu kapatir."""
    n = _net()
    if n.get("role") == "host":
        for r in list(n.get("remotes") or []):
            link = r.get("link")
            if link is not None and link.alive:
                try:
                    link.send({"t": "host_closed", "msg": reason})
                except Exception:
                    pass
        _log("HOST CLOSE MATCH notify=%d" % len(n.get("remotes") or []))
        time.sleep(0.20)
    close_all()
    g.paused = False
    g.market = False
    g.state = "main"


def tick_idle():
    n = getattr(g, "net", None)
    if not n or not n.get("role"):
        return
    st = g.state
    if st in ("play", "end", "net"):
        return
    # Oyun ici duraklatma menusunden ayarlara girince mac devam etmeli;
    # aksi halde baglanti kapanip oyuncular atilir.
    if st == "settings" and n.get("active"):
        return
    close_all()


def _listen_on(port):
    ls = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            ls.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        ls.bind(("0.0.0.0", int(port)))
        ls.listen(MAX_CLIENTS)
        return ls, None
    except Exception as e:
        try:
            ls.close()
        except Exception:
            pass
        return None, e


def host_start(port):
    n = _net()
    close_all()
    n = _net()
    n["role"] = "host"
    try:
        requested = max(1024, min(65535, int(port)))
    except Exception:
        requested = PORT_DEFAULT
    candidates = [requested]
    for i in range(1, 21):
        p = requested + i
        if p <= 65535 and p not in candidates:
            candidates.append(p)
    for p in range(PORT_DEFAULT, PORT_DEFAULT + 20):
        if p not in candidates:
            candidates.append(p)
    # Son care: isletim sistemi bos bir port secsin. Boylece okul agi/filtre
    # belirli portlari kapatsa bile sunucu ACILABILIR. Istemciler bu portu
    # otomatik arama (UDP yayin) ile veya sunucunun bildirdigi port ile bulur.
    candidates.append(0)
    chosen = None
    last_err = None
    _log("HOST START requested=%d candidates=%d" % (requested, len(candidates)))
    for line in netdiag.env_lines():
        _log(line)
    for p in candidates:
        ls, err = _listen_on(p)
        if ls is not None:
            actual = int(ls.getsockname()[1])
            chosen = (actual, ls)
            if actual != requested:
                n["port_note"] = "PORT %d kullanilamadi; %d kullaniliyor" % (requested, actual)
                _log("PORT FALLBACK requested=%d chosen=%d" % (requested, actual))
            if p == 0:
                n["port_note"] = "Otomatik port %d (arkadaslar KATIL ile bulabilir)" % actual
                _log("PORT AUTO chosen=%d" % actual)
            break
        last_err = err
        _log("PORT BUSY port=%d error=%r" % (p, err))
    if chosen is None:
        code = netdiag.classify(last_err) if last_err is not None else "NET-107"
        if code not in ("NET-105", "NET-107"):
            code = "NET-107"
        netdiag.set_error(n, code, "tum portlar denendi last_err=%r" % (last_err,))
        n["role"] = None
        for line in netdiag.log_lines(code, "host bind failed last_err=%r" % (last_err,), "0.0.0.0"):
            _log(line)
        return False
    p, ls = chosen
    n["port"] = int(p)
    n["port_s"] = str(int(p))
    n["ip"] = local_ip()
    n["listener"] = ls
    n["listening"] = True
    n["next_uid"] = 1
    n["remotes"] = []
    _ensure_seats(n)
    _fill_seats(n)   # bos koltuklar basta BOT ile dolar; tiklayinca kapatilir
    n["events"] = []
    n["active"] = False
    n["status"] = "DINLENIYOR"
    _log("HOST LISTEN port=%d ip=%s seats=%d" % (p, n["ip"], SEATS))
    _log("HOST LOG FILE %s" % LOG_PATH)
    _log("HOST MACHINE %s" % socket.gethostname())
    _start_discovery(p)
    threading.Thread(target=_log_firewall, daemon=True).start()
    threading.Thread(target=_accept_loop, args=(ls,), daemon=True).start()
    _ensure_seats(n)
    return True


def _start_discovery(game_port):
    """Yakin aga sunucu varligini UDP yayiniyla duyurur (istege bagli, sessiz)."""
    n = _net()
    try:
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            u.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            u.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception:
            pass
        u.bind(("0.0.0.0", DISCOVERY_PORT))
        u.settimeout(0.5)
    except Exception as e:
        _log("DISCOVERY HOST OFF err=%r (oyun yine calisir)" % (e,))
        return
    n["discovery_sock"] = u
    reply = json.dumps({"game": int(game_port), "name": socket.gethostname()[:20]}).encode()

    def _loop():
        while n.get("discovery_sock") is u and n.get("listening"):
            try:
                data, addr = u.recvfrom(256)
            except socket.timeout:
                continue
            except Exception:
                return
            if data.startswith(DISCOVERY_MAGIC):
                try:
                    u.sendto(reply, addr)
                except Exception:
                    pass

    _log("DISCOVERY HOST ON udp=%d game=%d" % (DISCOVERY_PORT, game_port))
    threading.Thread(target=_loop, daemon=True).start()


def discover_hosts(timeout=1.8):
    """LAN'da yayin yapan sunuculari bulur: [{'ip','port','name'}, ...]."""
    found = {}
    try:
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            u.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception:
            pass
        u.settimeout(0.25)
    except Exception as e:
        _log("DISCOVERY CLIENT FAIL err=%r" % (e,))
        return []
    targets = [("255.255.255.255", DISCOVERY_PORT), ("127.0.0.1", DISCOVERY_PORT)]
    for ip in netdiag.local_ips():
        parts = ip.split(".")
        if len(parts) == 4 and not ip.startswith("127."):
            targets.append((".".join(parts[:3]) + ".255", DISCOVERY_PORT))
    end = time.time() + max(0.3, float(timeout))
    try:
        for t in targets:
            try:
                u.sendto(DISCOVERY_MAGIC, t)
            except Exception:
                pass
        while time.time() < end:
            try:
                data, addr = u.recvfrom(512)
            except socket.timeout:
                continue
            except Exception:
                break
            try:
                msg = json.loads(data.decode("utf-8", "replace"))
            except Exception:
                continue
            if isinstance(msg, dict) and "game" in msg:
                try:
                    port = int(msg["game"])
                except Exception:
                    continue
                found[(addr[0], port)] = {
                    "ip": addr[0], "port": port,
                    "name": str(msg.get("name", ""))[:20],
                }
    finally:
        u.close()
    out = list(found.values())
    _log("DISCOVERY CLIENT found=%r" % (out,))
    return out


def _accept_loop(ls):
    n = _net()
    while True:
        if n.get("role") != "host" or n.get("listener") is not ls:
            return
        try:
            conn, _addr = ls.accept()
        except Exception:
            return
        if n.get("role") != "host" or not n.get("listening"):
            try:
                conn.close()
            except Exception:
                pass
            return
        if len(n.get("remotes") or []) >= MAX_CLIENTS:
            try:
                conn.sendall((json.dumps({"t": "err", "code": "NET-108"}) + "\n").encode("utf-8"))
            except Exception:
                pass
            try:
                conn.close()
            except Exception:
                pass
            _log("CLIENT REJECTED server full")
            continue
        link = Link(conn)
        uid = int(n.get("next_uid", 1))
        n["next_uid"] = uid + 1
        n["remotes"].append({
            "uid": uid, "link": link, "profile": None, "team": 0,
            "events": [], "e": False, "last_hp": 100.0,
            "last_alive": True, "last_kills": 0,
        })
        n["status"] = "ARKADAS BAGLANIYOR"
        _log("CLIENT ACCEPT uid=%d addr=%r" % (uid, _addr))


def client_start(ip, port):
    n = _net()
    close_all()
    n = _net()
    ip = (ip or "").strip()
    if not ip:
        netdiag.set_error(n, "NET-001")
        for line in netdiag.log_lines("NET-001"):
            _log(line)
        return False
    n["role"] = "client"
    n["ip"] = ip
    try:
        n["port"] = max(1024, min(65535, int(port)))
    except Exception:
        n["port"] = PORT_DEFAULT
    n["port_s"] = str(int(n["port"]))
    n["status"] = "BAGLANIYOR"
    n["connecting"] = True
    _log("CLIENT START target=%s port=%d" % (n["ip"], n["port"]))
    for line in netdiag.env_lines():
        _log(line)
    threading.Thread(target=_connect_loop, args=(n["ip"], n["port"]), daemon=True).start()
    return True


def _try_connect(host, p, timeout):
    s = socket.create_connection((host, p), timeout=timeout)
    s.settimeout(None)
    return s


def _finish_connect(n, sock, host, chosen, requested):
    n["connecting"] = False
    if int(chosen) != int(requested):
        n["port_note"] = "PORT %d kapali; %d uzerinden baglandi" % (requested, chosen)
    n["ip"] = host
    n["port"] = int(chosen)
    n["port_s"] = str(int(chosen))
    n["link"] = Link(sock)
    n["status"] = "BAGLANDI"
    n["_wait_since"] = time.time()
    hello = profile_local()
    n["link"].send({"t": "hello", "p": hello})
    _log("CLIENT CONNECTED target=%s:%d port_used=%d" % (host, chosen, chosen))


def _fail_connect(n, code, attempts, extra=""):
    detail = "attempts=%d; %s" % (len(attempts), extra)
    for (host, p, exc) in attempts[-12:]:
        _log("CLIENT TRY FAIL %s:%s err=%r" % (host, p, exc))
    netdiag.set_error(n, code, detail)
    n["connecting"] = False
    for line in netdiag.log_lines(code, detail, "%s" % (n.get("ip") or "?")):
        _log(line)
    if n.get("role") == "client":
        n["role"] = None


def _connect_loop(ip, port):
    n = _net()
    requested = int(port)
    candidates = [requested]
    for i in range(1, 21):
        p = requested + i
        if p <= 65535 and p not in candidates:
            candidates.append(p)
    for p in range(PORT_DEFAULT, PORT_DEFAULT + 20):
        if p not in candidates:
            candidates.append(p)
    attempts = []
    discovered = []

    def _disc():
        discovered.extend(discover_hosts(1.8))

    threading.Thread(target=_disc, daemon=True).start()

    stop = threading.Event()

    def _one(host, p, timeout):
        if stop.is_set() or n.get("role") != "client":
            return None
        t0 = time.time()
        try:
            s = _try_connect(host, p, timeout)
        except Exception as e:
            attempts.append((host, p, e))
            _log("CLIENT TRY FAIL %s:%d err=%r %.2fs" % (host, p, e, time.time() - t0))
            return None
        if stop.is_set():
            try:
                s.close()
            except Exception:
                pass
            return None
        stop.set()
        return (s, host, p)

    found = None
    # 1) Kullanicinin IP'sinde port izgarasini PARALEL dene (hizli ve kapsamli).
    try:
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = {ex.submit(_one, ip, p, 2.0 if i == 0 else 0.6): p
                    for i, p in enumerate(candidates)}
            for f in as_completed(futs):
                r = f.result()
                if r:
                    found = r
                    for g in futs:
                        g.cancel()
                    break
    except Exception as e:
        _log("CLIENT SCAN ERROR err=%r" % (e,))
    # 2) Bulamadiysan otomatik arama (UDP yayin) sonucunu kullan.
    if found is None and n.get("role") == "client":
        n["status"] = "ARANIYOR"
        try:
            time.sleep(0.2)
        except Exception:
            pass
        hosts = list(discovered)
        if hosts:
            n["discovered"] = hosts
            # Tek tek dene: ayni sunucuya birden fazla baglanti acilmasin.
            for h in hosts[:8]:
                if n.get("role") != "client" or found is not None:
                    break
                host = h.get("ip")
                base = int(h.get("port") or 0)
                for q in [base] + [base + k for k in range(1, 6)]:
                    if n.get("role") != "client":
                        break
                    try:
                        s = _try_connect(host, q, 0.9)
                    except Exception as e:
                        attempts.append((host, q, e))
                        continue
                    found = (s, host, q)
                    break
            if found is not None:
                _log("CLIENT DISCOVERY HIT %s:%d" % (found[1], found[2]))
    if found is None:
        code = netdiag.pick_error([(p, e) for (_h, p, e) in attempts])
        extra = "discovery=%d" % (len(discovered),)
        if extra and not discovered and code == "NET-999":
            code = "NET-109"
        _fail_connect(n, code, attempts, extra)
        return
    sock, used_ip, chosen = found
    if n.get("role") != "client":
        try:
            sock.close()
        except Exception:
            pass
        return
    _finish_connect(n, sock, used_ip, chosen, requested)


def _host_status(n):
    prof = [r for r in (n.get("remotes") or [])
            if r.get("profile") and r.get("link") and r["link"].alive]
    if prof:
        n["status"] = "%d ARKADAS BAGLI" % len(prof)
    else:
        n["status"] = "DINLENIYOR"


def lobby_poll():
    """Lobi her karesinde cagrilir; 'start_client' dondurebilir."""
    n = _net()
    if n.get("role") == "host":
        changed = False
        for r in list(n.get("remotes") or []):
            link = r.get("link")
            if link is None:
                changed = True
                n["remotes"].remove(r)
                continue
            if not link.alive:
                _free_seat(n, r.get("uid"), as_bot=True)
                _log("CLIENT DISCONNECT LOBBY uid=%s -> BOT" % (r.get("uid"),))
                n["remotes"].remove(r)
                changed = True
                continue
            for msg in link.poll():
                if msg.get("t") == "hello":
                    prof = msg.get("p")
                    r["profile"] = prof if isinstance(prof, dict) else {}
                    seat = _seat_human(n, r.get("uid"), r["profile"])
                    if seat < 0:
                        _log("CLIENT NO SEAT uid=%s" % r.get("uid"))
                    else:
                        r["team"] = _seat_team(seat)
                        try:
                            link.send({"t": "lobby", "seat": seat,
                                       "team": _seat_team(seat)})
                        except Exception:
                            pass
                    changed = True
                    _log("CLIENT HELLO uid=%s name=%s seat=%s"
                         % (r.get("uid"), r["profile"].get("name"), seat))
        if changed:
            _host_status(n)
        return None
    link = n.get("link")
    if not link:
        return None
    if not link.alive:
        close_all("Baglanti koptu")
        return None
    since = n.get("_wait_since")
    if since and n.get("status") == "BAGLANDI" and time.time() - since > 5.0:
        waited = time.time() - since
        target = "%s:%s" % (n.get("ip"), n.get("port"))
        close_all()
        netdiag.set_error(n, "NET-106", "welcome yok (%.1fs) target=%s" % (waited, target))
        for line in netdiag.log_lines("NET-106", "handshake timeout %.1fs target=%s" % (waited, target), target):
            _log(line)
        return None
    for msg in link.poll():
        t = msg.get("t")
        if t == "err" and n.get("role") == "client":
            code = msg.get("code") or "NET-999"
            target = "%s:%s" % (n.get("ip"), n.get("port"))
            close_all()
            netdiag.set_error(n, code, "sunucu bildirdi target=%s" % target)
            for line in netdiag.log_lines(code, "server reported target=%s" % target, target):
                _log(line)
            return None
        if t == "lobby" and n.get("role") == "client":
            n["_wait_since"] = None
            n["lobby_seat"] = int(msg.get("seat", 0))
            n["self_team"] = int(msg.get("team", 0)) % 2
            n["status"] = "LOBIDE - SUNUCU BEKLENIYOR"
            continue
        if t == "welcome" and n.get("role") == "client":
            _read_welcome(msg)
            n["_wait_since"] = None
            n["status"] = "OYUN BASLIYOR"
            return "start_client"
    return None


def _read_welcome(msg):
    n = _net()
    n["remote"] = msg.get("host") or {}
    n["settings"] = msg.get("set") or {}
    n["roster"] = msg.get("roster") or []
    try:
        n["uid"] = int(msg.get("you", 0))
    except Exception:
        n["uid"] = 0


def _host_roster():
    n = _net()
    pd = playerdata.data()
    seats = _ensure_seats(n)
    roster = []
    remotes = list(n.get("remotes") or [])
    for idx, seat in enumerate(seats):
        if not seat:
            continue
        team = _seat_team(idx)
        if seat.get("bot"):
            roster.append({
                "seat": idx,
                "uid": -1000 - idx,
                "bot": True,
                "name": seat.get("name") or _bot_name(idx),
                "team": team,
                "diff": int(seat.get("diff", g.diff)),
            })
            continue
        uid = int(seat.get("uid", -1))
        if uid == 0:
            roster.append({
                "seat": idx, "uid": 0, "bot": False,
                "name": (g.names[7] or "Oyuncu").strip()[:14] or "Oyuncu",
                "team": team,
                "char": pd.get("character", "hex"),
                "gun_skin": pd.get("gun_skin", "none"),
                "knife": pd.get("knife", "knife"),
                "knife_skin": pd.get("knife_skin", "none"),
            })
            continue
        r = None
        for x in remotes:
            if int(x.get("uid", -1)) == uid:
                r = x
                break
        link = r.get("link") if r else None
        p = r.get("profile") if r else None
        if not p or link is None or not link.alive:
            seats[idx] = None
            _log("ROSTER MISSING HUMAN uid=%d seat=%d -> free" % (uid, idx))
            continue
        roster.append({
            "seat": idx, "uid": uid, "bot": False,
            "name": (p.get("name") or "Arkadas")[:14],
            "team": team,
            "char": p.get("char", "hex"),
            "gun_skin": p.get("gun_skin", "none"),
            "knife": p.get("knife", "knife"),
            "knife_skin": p.get("knife_skin", "none"),
        })
    return roster


def host_welcome():
    """Host: kadroyu (10 koltuk) tamamlar ve arkadaslara gonderir."""
    import random

    from world import MAPS

    n = _net()
    waiting = [r for r in list(n.get("remotes") or [])
               if r.get("link") is not None and r["link"].alive
               and not r.get("profile")]
    if waiting:
        _log("HOST START BLOCKED waiting_hello=%d" % len(waiting))
        return False
    profiled = [r for r in list(n.get("remotes") or [])
                if r.get("profile") and r.get("link") and r["link"].alive]
    for r in list(n.get("remotes") or []):
        if r not in profiled:
            _free_seat(n, r.get("uid"), as_bot=True)
            link = r.get("link")
            if link is not None and not link.alive:
                try:
                    link.close()
                except Exception:
                    pass
            n["remotes"].remove(r)
    ls = n.get("listener")
    if ls is not None:
        try:
            ls.close()
        except Exception:
            pass
    n["listener"] = None
    n["listening"] = False
    pick = g.map_pick if 0 <= g.map_pick < len(MAPS) else random.randrange(len(MAPS))
    g.map_pick = pick
    settings = {
        "ally": int(g.ally_bots),
        "enemy": int(g.enemy_bots),
        "diff": int(g.diff),
        "target": int(g.target),
        "map": int(pick),
        "names": list(g.names),
        "guard": 1 if getattr(g, "cheat_guard", True) else 0,
    }
    roster = _host_roster()
    host_entry = next((e for e in roster if int(e.get("uid", -1)) == 0), None)
    for r in profiled:
        r["events"] = []
        r["e"] = False
        r["last_hp"] = 100.0
        r["last_alive"] = True
        r["last_kills"] = 0
        r["link"].send({"t": "welcome", "set": settings, "roster": roster,
                        "you": int(r.get("uid", 0)), "host": host_entry})
    n["events"] = []
    n["active"] = True
    n["status"] = "OYUNDA"
    _log("HOST START map=%d target=%d roster=%d humans=%d"
         % (pick, g.target, len(roster), sum(1 for e in roster if not e.get("bot"))))
    return True


def client_begin():
    """Client: welcome paketindeki mac ayarlarini ve listeyi uygular."""
    from weapons import DIFFS

    n = _net()
    s = n.get("settings") or {}
    try:
        g.ally_bots = max(0, min(4, int(s.get("ally", 2))))
        g.enemy_bots = max(0, min(5, int(s.get("enemy", 3))))
        g.diff = max(0, min(len(DIFFS) - 1, int(s.get("diff", 2))))
        g.target = max(1, min(30, int(s.get("target", 12))))
        g.map_pick = int(s.get("map", -1))
    except Exception:
        pass
    names = s.get("names")
    if isinstance(names, list):
        for i, nm in enumerate(names[:len(g.names)]):
            if i != 7 and isinstance(nm, str):
                g.names[i] = nm
    roster = n.get("roster") or []
    me = n.get("uid")
    for e in roster:
        if int(e.get("uid", -1)) == int(me if me is not None else -1):
            n["self_team"] = int(e.get("team", 0)) % 2
            break
    n["active"] = True
    n["status"] = "OYUNDA"
    n["round_seen"] = -1
    n["teleport"] = True
    try:
        n["cheat_guard"] = bool(int(s.get("guard", 1)))
    except Exception:
        n["cheat_guard"] = True
    if n["cheat_guard"]:
        g.cheat = False
    n["snap"] = None
    n["targets"] = {}


def launch_match():
    """Lobinin sabitledigi oyuncu listesiyle maci kurar."""
    import match

    n = _net()
    if n.get("role") == "host":
        match.start_match(roster=_host_roster(), local_uid=0)
    elif n.get("role") == "client":
        roster = n.get("roster") or []
        if roster:
            match.start_match(roster=roster, local_uid=int(n.get("uid") or 0))
        else:
            match.start_match(n.get("remote"), remote_team=0,
                              self_team=int(n.get("self_team", 0)) % 2)


def _host_rematch():
    if not host_welcome():
        leave_match("Arkadas yok")
        return
    launch_match()


def end_again():
    n = _net()
    if not n.get("role"):
        return
    if n.get("role") == "host":
        _host_rematch()
    else:
        link = n.get("link")
        if link and link.alive:
            link.send({"t": "again"})


def end_poll():
    """Bitis ekraninda baglantilar canli kalsin: tekrar oyna isteklerini isler."""
    n = getattr(g, "net", None)
    if not n or not n.get("role") or not n.get("active"):
        return
    if n.get("role") == "host":
        for r in list(n.get("remotes") or []):
            link = r.get("link")
            if link is None:
                continue
            if not link.alive:
                n["remotes"].remove(r)
                continue
            for msg in link.poll():
                if msg.get("t") == "again":
                    _host_rematch()
                    return
        return
    link = n.get("link")
    if not link:
        return
    if not link.alive:
        leave_match("Baglanti koptu")
        return
    for msg in link.poll():
        t = msg.get("t")
        if t == "welcome":
            _read_welcome(msg)
            client_begin()
            launch_match()
            return
        if t == "snap" and g.state == "end":
            n["snap"] = msg
            n["round_seen"] = 0
            n["teleport"] = True
            launch_match()
            return


def _host_skill_c(f, cid):
    if cid == "titan":
        f.armor = min(100.0, f.armor + 70.0)
    elif cid == "nyx":
        f.ghost = max(getattr(f, "ghost", 0.0), 3.6)
    elif cid == "zephyr":
        f.vy = 12.0
        f.grounded = False
    elif cid == "hex":
        f.ghost = max(getattr(f, "ghost", 0.0), 2.6)


def _host_skill_g(f, cid):
    f.ult = 0.0
    if cid == "titan":
        f.hp = 100.0
        f.armor = max(f.armor, 75.0)
    elif cid == "nyx":
        f.ghost = 6.0
    elif cid == "volt":
        for o in g.FS:
            if o is not f and o.alive and o.team != f.team:
                o.glitch = 2.0
    elif cid == "hex":
        for o in g.FS:
            if o is not f and o.alive and o.team != f.team:
                if (o.x - f.x) ** 2 + (o.z - f.z) ** 2 <= 24.0 ** 2:
                    o.slow_t = max(getattr(o, "slow_t", 0.0), 1.4)
                    o.stun_t = max(getattr(o, "stun_t", 0.0), 0.5)
                o.glitch = 2.0


def _host_buy(f, key):
    from weapons import WEAPONS, slot_of

    if g.phase != "freeze" or not f.alive:
        return
    if key == "armor":
        if f.armor < 50.0 and f.money >= 150:
            f.money -= 150
            f.armor = 50.0
        return
    try:
        wi = int(key)
    except Exception:
        return
    if wi <= 0 or wi >= len(WEAPONS) or not (0 <= wi < len(f.mag)):
        return
    if wi in f.owned:
        f.slots[slot_of(wi)] = wi
        return
    price = int(WEAPONS[wi].price)
    if f.money < price:
        return
    f.money -= price
    f.owned.add(wi)
    f.slots[slot_of(wi)] = wi


def _drop_remote(r):
    n = _net()
    try:
        n["remotes"].remove(r)
    except Exception:
        pass
    uid = int(r.get("uid", -1))
    _free_seat(n, uid)
    _log("CLIENT DROP uid=%d" % uid)
    f = _fighter_by_uid(uid)
    if f is not None:
        import bomb

        if getattr(g, "bomb", None):
            if g.bomb.get("carrier") is f:
                bomb.drop(f)
            if g.bomb.get("defuser") is f:
                g.bomb["defuser"] = None
                g.bomb["defuse_t"] = 0.0
        if getattr(g, "spec", None) is f:
            g.spec = None
        if f in g.FS:
            g.FS.remove(f)
        n["events"].append({"k": "left", "u": uid})
    link = r.get("link")
    if link is not None:
        link.close()


_GUARD_SKILL_CD = {"x": 6.0, "c": 6.0, "v": 5.0, "g": 12.0}


def _guard_move_ok(r, f, x, y, z):
    """Hile korumasi acikken imkansiz isinlanma/speed hack pozisyonlarini reddeder."""
    if not getattr(g, "cheat_guard", True):
        return True
    n = _net()
    now = time.time()
    if n.get("teleport") or not f.alive:
        r["g_pos"] = (x, y, z)
        r["g_pos_t"] = now
        return True
    lp = r.get("g_pos")
    lt = r.get("g_pos_t", 0.0)
    if lp is None:
        r["g_pos"] = (x, y, z)
        r["g_pos_t"] = now
        return True
    step = min(1.0, max(0.03, now - lt))
    dist = math.hypot(x - lp[0], z - lp[2])
    if dist > step * 34.0 + 6.0:
        _log("GUARD REJECT MOVE uid=%s dist=%.1f step=%.2f" % (r.get("uid"), dist, step))
        return False
    r["g_pos"] = (x, y, z)
    r["g_pos_t"] = now
    return True


def _skill_allowed(r, k):
    """Hile korumasi acikken istemci yetenek spamini sinirlar."""
    if not getattr(g, "cheat_guard", True):
        return True
    need = _GUARD_SKILL_CD.get(k)
    if need is None:
        return True
    now = time.time()
    cd = r.setdefault("sk_t", {})
    if now - cd.get(k, 0.0) < need:
        _log("GUARD REJECT SKILL uid=%s k=%s" % (r.get("uid"), k))
        return False
    cd[k] = now
    return True


def host_pump(dt):
    """Host: her istemcinin paketlerini isle ve ilgili savasciya uygula."""
    n = _net()
    if not n.get("active"):
        return
    if n.get("_guard_round") != getattr(g, "round", 0):
        n["_guard_round"] = getattr(g, "round", 0)
        for r in list(n.get("remotes") or []):
            r.pop("g_pos", None)
            r.pop("g_pos_t", None)
    import bomb
    import knives
    import match as m
    from combat import shoot
    from weapons import WEAPONS

    for r in list(n.get("remotes") or []):
        link = r.get("link")
        if link is None:
            continue
        if not link.alive:
            _drop_remote(r)
            continue
        f = _fighter_by_uid(int(r.get("uid", -1)))
        if f is None:
            for _msg in link.poll():
                pass
            continue
        ev = r["events"]
        for msg in link.poll():
            t = msg.get("t")
            if t == "state":
                if f.alive:
                    px, pz = f.x, f.z
                    try:
                        nx = float(msg.get("x", f.x))
                        ny = float(msg.get("y", f.y))
                        nz = float(msg.get("z", f.z))
                        if g.phase != "freeze" and _guard_move_ok(r, f, nx, ny, nz):
                            f.x, f.y, f.z = nx, ny, nz
                        f.yaw = float(msg.get("yw", f.yaw))
                        f.pitch = float(msg.get("pt", f.pitch))
                        f.ads = float(msg.get("a", f.ads))
                        f.weapon = max(0, min(len(WEAPONS) - 1, int(msg.get("w", f.weapon))))
                        f.knife_active = bool(msg.get("k", 0))
                        mg = int(msg.get("mg", f.mag[f.weapon]))
                        rs = int(msg.get("rs", f.res[f.weapon]))
                        f.mag[f.weapon] = max(0, min(WEAPONS[f.weapon].mag, mg))
                        f.res[f.weapon] = max(0, min(9999, rs))
                    except Exception:
                        pass
                    dist = math.hypot(f.x - px, f.z - pz)
                    if dist > 0.001:
                        f.walk += min(0.6, dist * 4.0)
                r["e"] = bool(msg.get("e", 0))
            elif t == "shoot" and f.alive:
                f.ghost = 0.0
                try:
                    nx = float(msg.get("x", f.x))
                    ny = float(msg.get("y", f.y))
                    nz = float(msg.get("z", f.z))
                    if g.phase != "freeze" and _guard_move_ok(r, f, nx, ny, nz):
                        f.x, f.y, f.z = nx, ny, nz
                    f.yaw = float(msg.get("yw", f.yaw))
                    f.pitch = float(msg.get("pt", f.pitch))
                    f.weapon = max(0, min(len(WEAPONS) - 1, int(msg.get("w", f.weapon))))
                    f.knife_active = False
                    spread = max(0.0, min(2.0, float(msg.get("s", 1.0))))
                    dmgm = max(0.2, min(2.5, float(msg.get("d", 1.0))))
                    hp_before = sum(o.hp for o in g.FS if o.alive and o.team != f.team)
                    shoot(f, spread, dmgm)
                    hp_after = sum(o.hp for o in g.FS if o.alive and o.team != f.team)
                    if hp_after < hp_before:
                        ev.append({"k": "hit"})
                except Exception:
                    pass
            elif t == "slash" and f.alive:
                f.ghost = 0.0
                if msg.get("h"):
                    knives.try_heavy(f)
                else:
                    knives.try_slash(f)
            elif t == "use" and f.alive:
                if not bomb.try_pickup(f):
                    wi = m.pickup_drop(f)
                    if wi is not None:
                        ev.append({"k": "pick", "w": int(wi),
                                   "mg": int(f.mag[wi]), "rs": int(f.res[wi])})
            elif t == "buy" and f.alive:
                _host_buy(f, msg.get("k"))
            elif t == "skill" and f.alive:
                k = msg.get("k")
                cid = msg.get("c") or getattr(f, "char_cid", "hex")
                if not _skill_allowed(r, k):
                    pass
                elif k == "x":
                    m.remote_wave(f, cid)
                elif k == "v":
                    m.remote_dash(f, cid, float(msg.get("dx", 0.0)), float(msg.get("dz", 0.0)))
                elif k == "c":
                    _host_skill_c(f, cid)
                elif k == "g":
                    _host_skill_g(f, cid)
        if r.get("e") and f.alive and g.phase == "live":
            if f.team == 0:
                bomb.update_plant(f, dt)
            else:
                bomb.update_defuse(f, dt)
        if f.alive and f.hp < r.get("last_hp", 100.0) - 0.5:
            ev.append({"k": "hurt"})
        if r.get("last_alive", True) and not f.alive:
            ev.append({"k": "died"})
        if f.kills > r.get("last_kills", 0):
            vname, hs = "", False
            if g.feed and g.feed[-1][0] == f.name:
                vname, hs = g.feed[-1][2], bool(g.feed[-1][3])
            ev.append({"k": "kill", "n": vname, "hs": hs})
        r["last_hp"] = f.hp if f.alive else 100.0
        r["last_alive"] = f.alive
        r["last_kills"] = f.kills


def _pack_fighters():
    out = []
    for f in g.FS:
        out.append([
            round(f.x, 2), round(f.y, 2), round(f.z, 2),
            round(f.yaw, 3), round(f.pitch, 3),
            round(f.hp, 1), round(f.armor, 1), 1 if f.alive else 0,
            int(f.weapon), 1 if f.knife_active else 0, int(f.team),
            int(f.kills), int(f.deaths), int(f.wins), int(f.assists),
            round(f.ads, 2), int(getattr(f, "money", 0)),
            round(getattr(f, "ult", 0.0), 1),
            int(getattr(f, "uid", -1)),
            round(max(0.0, getattr(f, "ghost", 0.0)), 2),
        ])
    return out


def _pack_bomb():
    b = getattr(g, "bomb", None)
    if not b:
        return None
    carrier = b.get("carrier")
    defuser = b.get("defuser")
    try:
        ci = g.FS.index(carrier) if carrier in g.FS else -1
        di = g.FS.index(defuser) if defuser in g.FS else -1
    except Exception:
        ci = di = -1
    return {
        "ci": ci, "di": di,
        "cu": int(getattr(carrier, "uid", -1)) if carrier is not None else -1,
        "du": int(getattr(defuser, "uid", -1)) if defuser is not None else -1,
        "x": b.get("x", 0.0), "z": b.get("z", 0.0),
        "p": int(bool(b.get("planted"))), "d": int(bool(b.get("dropped"))),
        "s": b.get("site", ""), "t": b.get("timer", 0.0),
        "pt": b.get("plant_t", 0.0), "dt": b.get("defuse_t", 0.0),
        "ex": int(bool(b.get("exploded"))), "df": int(bool(b.get("defused"))),
        "tk": b.get("tick", 0.0),
    }


def host_tracer(x1, y1, z1, x2, y2, z2, col, actor=None):
    """Host: atis izini diger istemcilere olay olarak iletir."""
    n = getattr(g, "net", None)
    if not n or not n.get("active") or n.get("role") != "host":
        return
    try:
        c = [int(col.r), int(col.g), int(col.b), int(col.a)]
    except Exception:
        c = [255, 210, 120, 255]
    ev = {"k": "tr", "d": [round(x1, 2), round(y1, 2), round(z1, 2),
                           round(x2, 2), round(y2, 2), round(z2, 2), c]}
    uid = getattr(actor, "uid", None) if actor is not None else None
    remote = bool(actor is not None and getattr(actor, "remote", False))
    if remote:
        for r in list(n.get("remotes") or []):
            if int(r.get("uid", -1)) == int(uid):
                continue
            link = r.get("link")
            if link is not None and link.alive:
                r["events"].append(dict(ev))
    else:
        n["events"].append(ev)


def _pack_drops():
    return [[int(d.get("wi", 0)), round(d.get("x", 0.0), 2), round(d.get("z", 0.0), 2),
             round(d.get("yaw", 0.0), 2), int(d.get("mag", 0)), int(d.get("res", 0))]
            for d in g.drops[-24:]]


def _cap_events(ev):
    if len(ev) > 90:
        ev = ([e for e in ev if e.get("k") != "tr"][-20:] +
              [e for e in ev if e.get("k") == "tr"][-70:])
    return ev


def host_send(dt):
    n = _net()
    if not n.get("active") or n.get("role") != "host":
        return
    targets = [r for r in list(n.get("remotes") or [])
               if r.get("link") is not None and r["link"].alive]
    if not targets:
        return
    n["t_acc"] += dt
    if n["t_acc"] < 1.0 / SNAP_HZ:
        return
    n["t_acc"] = 0.0
    global_ev, n["events"] = _cap_events(n["events"]), []
    base = {
        "t": "snap",
        "f": _pack_fighters(),
        "ph": g.phase,
        "pt": round(g.phase_t, 2),
        "rt": round(g.round_t, 1),
        "r": g.round,
        "aw": g.atk_wins,
        "dw": g.dfn_wins,
        "tg": g.target,
        "hf": g.half,
        "sd": round(g.side_t, 1),
        "lw": g.last_winner,
        "ex": round(getattr(g, "explode_t", 0.0), 2),
        "exp": [round(v, 2) for v in getattr(g, "explode_pos", (0, 0, 0))],
        "b": _pack_bomb(),
        "dr": _pack_drops(),
        "fd": [list(x) for x in g.feed],
    }
    for r in targets:
        ev = global_ev + list(r.get("events") or [])
        r["events"] = []
        r["link"].send(dict(base, ev=_cap_events(ev)))


def host_end(winner):
    n = getattr(g, "net", None)
    if not n or n.get("role") != "host":
        return
    for r in list(n.get("remotes") or []):
        link = r.get("link")
        if link is not None and link.alive:
            link.send({"t": "end", "w": int(winner)})


def _apply_self(f, d, n):
    try:
        hp, armor = float(d[5]), float(d[6])
    except Exception:
        return
    was_alive = f.alive
    prev_hp = getattr(f, "hp", hp)
    f.hp, f.armor = hp, armor
    f.alive = bool(d[7])
    if was_alive and f.alive and hp < prev_hp - 0.5:
        f.slow_t = max(getattr(f, "slow_t", 0.0), 0.35)
        f.stun_t = max(getattr(f, "stun_t", 0.0), 0.12)
        g.cam_shake = max(getattr(g, "cam_shake", 0.0), 0.18)
    f.team = int(d[10])
    f.kills, f.deaths, f.wins = int(d[11]), int(d[12]), int(d[13])
    f.assists = int(d[14])
    try:
        g.money = int(d[16])
    except Exception:
        pass
    try:
        g.ult = max(0.0, min(100.0, float(d[17])))
    except Exception:
        pass
    try:
        if len(d) > 19:
            f.ghost = max(0.0, float(d[19]))
    except Exception:
        pass
    if was_alive and not f.alive:
        f.owned = {0}
        f.slots = [None, 0]
        f.weapon = 0
        f.knife_active = False
        f.inspect = False
        f.reload_t = 0.0
        f.cd = 0.0
    g.cursor_dead = not f.alive
    if n.get("teleport"):
        try:
            f.x, f.y, f.z = float(d[0]), float(d[1]), float(d[2])
            f.yaw, f.pitch = float(d[3]), float(d[4])
        except Exception:
            pass
        from weapons import WEAPONS as _W

        f.weapon = max(0, min(len(_W) - 1, int(d[8])))
        f.knife_active = bool(d[9])
        f.mag = [w.mag for w in _W]
        f.res = [w.res for w in _W]
        f.cd = 0.0
        f.reload_t = 0.0
        f.switch_t = 0.0
        f.vx = f.vz = f.vy = 0.0
        f.dash_t = 0.0
        f.dash = [0.0, 0.0]
        f.grounded = True
        g.x_ready = True
        g.x_cd = 0.0
        g.v_cd = 0.0
        g.c_cd = 0.0
        f.stun_t = 0.0
        f.slow_t = 0.0


def _apply_remote(f, d, n):
    try:
        uid = getattr(f, "uid", None)
        if uid is not None:
            n["targets"][uid] = (
                float(d[0]), float(d[1]), float(d[2]), float(d[3]), float(d[4]))
        f.hp, f.armor = float(d[5]), float(d[6])
        if f.alive and not d[7]:
            f.death_t = 0.0
        f.alive = bool(d[7])
        f.weapon = int(d[8])
        f.knife_active = bool(d[9])
        f.team = int(d[10])
        f.kills, f.deaths, f.wins = int(d[11]), int(d[12]), int(d[13])
        f.assists = int(d[14])
        f.ads = float(d[15])
        f.ult = float(d[17]) if len(d) > 17 else getattr(f, "ult", 0.0)
        if len(d) > 19:
            f.ghost = max(0.0, float(d[19]))
        if n.get("teleport"):
            f.x, f.y, f.z = float(d[0]), float(d[1]), float(d[2])
            f.yaw, f.pitch = float(d[3]), float(d[4])
    except Exception:
        pass


def _apply_bomb(d):
    b = getattr(g, "bomb", None)
    if not d or not b:
        return
    by = {}
    for f in g.FS:
        u = getattr(f, "uid", None)
        if u is not None:
            by[u] = f
    cu = int(d.get("cu", -2))
    du = int(d.get("du", -2))
    if cu != -2:
        b["carrier"] = by.get(cu)
        b["defuser"] = by.get(du) if du != -2 else None
    else:
        ci, di = d.get("ci", -1), d.get("di", -1)
        b["carrier"] = g.FS[ci] if 0 <= ci < len(g.FS) else None
        b["defuser"] = g.FS[di] if 0 <= di < len(g.FS) else None
    b["x"], b["z"] = d.get("x", 0.0), d.get("z", 0.0)
    b["site"] = d.get("s", "")
    b["timer"], b["plant_t"] = d.get("t", 0.0), d.get("pt", 0.0)
    b["defuse_t"], b["tick"] = d.get("dt", 0.0), d.get("tk", 0.0)
    b["planted"] = bool(d.get("p"))
    b["dropped"] = bool(d.get("d"))
    b["exploded"] = bool(d.get("ex"))
    b["defused"] = bool(d.get("df"))


def client_apply():
    n = _net()
    snap = n.get("snap")
    if not snap:
        return
    arr = snap.get("f") or []
    if snap.get("r") != n.get("round_seen"):
        n["round_seen"] = snap.get("r", 0)
        n["teleport"] = True
    tele = bool(n.get("teleport"))
    by = {}
    for f in g.FS:
        u = getattr(f, "uid", None)
        if u is not None:
            by[u] = f
    for d in arr:
        try:
            if len(d) < 19:
                continue
            f = by.get(int(d[18]))
            if f is None:
                continue
            if f is g.p:
                _apply_self(f, d, n)
            else:
                _apply_remote(f, d, n)
        except Exception:
            continue
    if tele:
        n["teleport"] = False
    g.phase = snap.get("ph", g.phase)
    g.phase_t = snap.get("pt", 0.0)
    g.round_t = snap.get("rt", 0.0)
    g.round = snap.get("r", g.round)
    g.atk_wins = snap.get("aw", g.atk_wins)
    g.dfn_wins = snap.get("dw", g.dfn_wins)
    g.target = snap.get("tg", g.target)
    g.half = snap.get("hf", g.half)
    g.side_t = max(0.0, float(snap.get("sd", g.side_t)))
    g.last_winner = snap.get("lw", None)
    g.explode_t = snap.get("ex", 0.0)
    g.explode_pos = tuple(snap.get("exp") or (0, 0, 0))
    g.feed = [list(x) for x in (snap.get("fd") or [])]
    dr = snap.get("dr")
    if isinstance(dr, list):
        g.drops = [{"wi": int(a[0]), "x": float(a[1]), "z": float(a[2]),
                    "yaw": float(a[3]), "mag": int(a[4]), "res": int(a[5])}
                   for a in dr if isinstance(a, list) and len(a) >= 6]
    _apply_bomb(snap.get("b"))
    for ev in snap.get("ev") or []:
        k = ev.get("k")
        if k == "hurt":
            g.hurt = min(1.0, max(g.hurt, 0.55))
        elif k == "died":
            g.cursor_dead = True
        elif k == "hit":
            g.hitm, g.hitm_k = 0.22, False
        elif k == "kill":
            g.hitm, g.hitm_k = 0.22, True
            g.streak += 1
            g.streak_t = 3.0
            g.killfx = 1.0
            g.killfx_hs = bool(ev.get("hs"))
            g.killfx_kid = g.p.knife
            g.killfx_wi = g.p.weapon
            g.killfx_knife = g.p.knife_active
            g.killfx_name = ev.get("n") or "?"
        elif k == "pick":
            from weapons import WEAPONS as _W, slot_of as _slot

            wi = int(ev.get("w", -1))
            if 0 <= wi < len(_W):
                p = g.p
                p.owned.add(wi)
                p.slots[_slot(wi)] = wi
                p.weapon = wi
                p.knife_active = False
                p.inspect = False
                p.switch_t = 0.35
                p.reload_t = 0.0
                p.mag[wi] = max(1, min(_W[wi].mag, int(ev.get("mg", _W[wi].mag))))
                p.res[wi] = max(0, int(ev.get("rs", _W[wi].res)))
        elif k == "tr":
            d = ev.get("d") or []
            if len(d) >= 7:
                from config import C as _C
                c = d[6]
                g.tracers.append([d[0], d[1], d[2], d[3], d[4], d[5], 0.07,
                                  _C(c[0], c[1], c[2], c[3])])
        elif k == "left":
            uid = int(ev.get("u", -1))
            f = by.get(uid)
            if f is not None and f is not g.p:
                if g.spec is f:
                    g.spec = None
                n["targets"].pop(uid, None)
                if f in g.FS:
                    g.FS.remove(f)


def client_lerp(dt):
    n = _net()
    k = min(1.0, dt * 18.0)
    umap = {}
    for f in g.FS:
        u = getattr(f, "uid", None)
        if u is not None:
            umap[u] = f
    for uid, t in list((n.get("targets") or {}).items()):
        f = umap.get(uid)
        if f is None or f is g.p:
            continue
        if not f.alive:
            f.death_t += dt
            continue
        if t[0] != 0 or t[2] != 0:
            f.x += (t[0] - f.x) * k
            f.y += (t[1] - f.y) * k
            f.z += (t[2] - f.z) * k
        da = math.atan2(math.sin(t[3] - f.yaw), math.cos(t[3] - f.yaw))
        f.yaw += da * k
        f.pitch += (t[4] - f.pitch) * k
        if math.hypot(t[0] - f.x, t[2] - f.z) > 0.03:
            f.walk = getattr(f, "walk", 0.0) + dt * 6.0


def client_send(dt, e_down):
    n = _net()
    link = n.get("link")
    if not link or not n.get("active"):
        return
    n["t_acc"] += dt
    if n["t_acc"] < 1.0 / SNAP_HZ:
        return
    n["t_acc"] = 0.0
    p = g.p
    link.send({
        "t": "state", "x": round(p.x, 2), "y": round(p.y, 2), "z": round(p.z, 2),
        "yw": round(p.yaw, 3), "pt": round(p.pitch, 3),
        "w": int(p.weapon), "k": 1 if p.knife_active else 0,
        "a": round(p.ads, 2), "e": 1 if e_down else 0,
        "mg": int(p.mag[p.weapon]), "rs": int(p.res[p.weapon]),
    })


def client_tick(dt, e_down):
    n = _net()
    link = n.get("link")
    if not link:
        return
    if n.get("cheat_guard", True) and getattr(g, "cheat", False):
        g.cheat = False
    for msg in link.poll():
        t = msg.get("t")
        if t == "snap":
            n["snap"] = msg
        elif t == "host_closed":
            text = msg.get("msg") or "Host oyunu kapatti."
            close_all()
            g.paused = False
            g.market = False
            g.alert = {"title": "HOST OYUNU KAPATTI", "text": text, "state": "main"}
            g.state = "main"
            return
        elif t == "guard":
            n["cheat_guard"] = bool(msg.get("on", 1))
            if n["cheat_guard"]:
                g.cheat = False
        elif t == "welcome":
            _read_welcome(msg)
            client_begin()
            launch_match()
            return
        elif t == "end":
            g.winner_team = int(msg.get("w", 0))
            if not g.match_rewarded:
                earned, mvp = playerdata.award_match(g.FS, g.p, g.winner_team == g.p.team)
                g.souls_earned = earned
                g.mvp = mvp.name
                g.match_rewarded = True
            g.state = "end"
            return
    if not link.alive:
        close_all()
        g.paused = False
        g.market = False
        g.alert = {"title": "HOST OYUNU KAPATTI",
                   "text": "Sunucu ile baglanti kesildi.",
                   "state": "main"}
        g.state = "main"
        return
    if g.state != "play":
        return
    client_apply()
    import match as m

    m.player_update(dt)
    m.wave_update(dt)
    client_lerp(dt)
    m._age_fx(dt)
    client_send(dt, e_down)


def client_shot(spread, dmgm):
    if in_net():
        g.p.ghost = 0.0
    n = getattr(g, "net", None)
    if not n or not n.get("active") or n.get("role") != "client":
        return
    link = n.get("link")
    if not link or not link.alive:
        return
    p = g.p
    link.send({"t": "shoot", "s": float(spread), "d": float(dmgm),
               "w": int(p.weapon), "x": round(p.x, 2), "y": round(p.y, 2),
               "z": round(p.z, 2), "yw": round(p.yaw, 3), "pt": round(p.pitch, 3)})


def client_slash(heavy):
    if in_net():
        g.p.ghost = 0.0
    n = getattr(g, "net", None)
    if not n or not n.get("active") or n.get("role") != "client":
        return
    link = n.get("link")
    if link and link.alive:
        link.send({"t": "slash", "h": 1 if heavy else 0})


def client_use():
    n = getattr(g, "net", None)
    if not n or not n.get("active") or n.get("role") != "client":
        return
    link = n.get("link")
    if link and link.alive:
        link.send({"t": "use"})


def client_buy(key):
    n = getattr(g, "net", None)
    if not n or not n.get("active") or n.get("role") != "client":
        return
    link = n.get("link")
    if link and link.alive:
        link.send({"t": "buy", "k": key})


def client_skill(kind, cid, dx=0.0, dz=0.0):
    n = getattr(g, "net", None)
    if not n or not n.get("active") or n.get("role") != "client":
        return
    link = n.get("link")
    if link and link.alive:
        link.send({"t": "skill", "k": kind, "c": cid,
                   "dx": round(float(dx), 3), "dz": round(float(dz), 3)})
