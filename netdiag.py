# -*- coding: utf-8 -*-
"""LAN hata kodu katalogu, kullanici dostu aciklamalar ve teshis yardimcilari.

Bu modul yalnizca veri/teshis uretir; soket mantigi netplay.py'dedir.
Boylece hata kodlari tek yerde toplanir ve UI ayni aciklamayi gosterir.
"""
import errno
import os
import platform
import socket
import sys

# code -> (kisa baslik, olasi sebep, cozum onerileri)
ERRORS = {
    "NET-001": (
        "Sunucu adresi bos",
        "IP alani bos birakildi.",
        ["Arkadasinin SUNUCU OL ekranindaki IPv4 adresini gir (orn. 192.168.1.23).",
         "Ayni Wi-Fi/LAN'da oldugunuzdan emin ol."],
    ),
    "NET-002": (
        "Gecersiz sunucu adresi",
        "Girilen metin gecerli bir IPv4 adresi degil.",
        ["Sadece rakam ve nokta kullan (orn. 192.168.1.23).",
         "Sunucu ekranindaki adresi birebir kopyala."],
    ),
    "NET-101": (
        "Sunucu baglantiyi reddetti",
        "Bu portta dinleyen oyun yok: sunucu kapali, PORT farkli ya da sadece "
        "baska bir servis o portu kullaniyor.",
        ["Sunucuda SUNUCUYU AC'a basildigini ve 'DINLENIYOR' yazdigini kontrol et.",
         "Iki tarafta da ayni PORT numarasini kullan.",
         "Sunucunun netplay.log dosyasinda 'HOST LISTEN' satirini ara."],
    ),
    "NET-102": (
        "Baglanti zaman asimi",
        "Paketler sunucuya ulasmiyor. Genelde yanlis IP, farkli ag/VLAN ya da "
        "guvenlik duvari/okul filtresi cihazlar arasi trafigi engelliyordur.",
        ["IP'yi sunucudaki adresle karsilastir; ikiniz ayni Wi-Fi'de olun.",
         "Okul/misafir agi cihaz izolasyonu yapiyor olabilir; mobil hotspot dene.",
         "Sunucuda Windows Guvenlik Duvarinda oyun/Python'a izin ver."],
    ),
    "NET-103": (
        "Sunucuya agdan ulasilamiyor",
        "Hedef makineye giden yol yok: farkli alt ag, yanlis IP ya da ag izolasyonu.",
        ["Ikiniz de ayni aga (ayni router/Wi-Fi) bagli olun.",
         "IP'nin 169.254.* olmadigini kontrol et (bu adres internet yok demektir).",
         "Okul agi yerine telefon hotspot'u deneyin."],
    ),
    "NET-104": (
        "Adres cozulemedi",
        "Sunucu adi/IP cozumlenemedi; DNS veya ag yapilandirmasi sorunlu.",
        ["Adres yerine dogrudan IPv4 girin (orn. 192.168.1.23).",
         "Ag baglantisini yenileyin ve tekrar deneyin."],
    ),
    "NET-105": (
        "Isletim sistemi izin vermedi",
        "Guvenlik duvari veya yonetici kisitlamasi soketi engelledi.",
        ["Oyunu yonetici olarak degil, normal kullanici olarak calistirin.",
         "Guvenlik duvari isteminde 'Izine izin ver' secin.",
         "Baska bir port deneyin (SUNUCU OL ekranindaki PORT alani)."],
    ),
    "NET-106": (
        "Baglandi ama oyun cevap vermedi",
        "Portta oyun disinda bir servis var veya el sikisma paketleri engellendi.",
        ["Sunucunun gercekten HEX ARENA oldugundan emin olun (dogru PORT).",
         "Iki oyun surumunun ayni oldugundan emin olun.",
         "Guvenlik duvari/Python izinlerini kontrol edin."],
    ),
    "NET-107": (
        "Sunucu portu acilamadi",
        "Tum denenen portlar dolu ya da bu makinede dinleme izni yok.",
        ["SUNUCU OL ekraninda farkli bir PORT yazip tekrar deneyin.",
         "Guvenlik duvari/Python izinlerini kontrol edin.",
         "Baska bir bilgisayari sunucu yapmayi deneyin."],
    ),
    "NET-108": (
        "Sunucu dolu",
        "Maksimum oyuncu sayisina ulasildi.",
        ["Sunucunun lobisinde bos koltuk/oyuncu cikmasini bekleyin."],
    ),
    "NET-109": (
        "Sunucu otomatik aramada bulunamadi",
        "Yakin agda HEX ARENA sunucusu yayin yapmiyor (filtre veya sunucu kapali).",
        ["Sunucunun SUNUCUYU AC'a bastigindan emin olun.",
         "IP ve PORT'u elle girin.",
         "Hotspot/ayni ag ile tekrar deneyin."],
    ),
    "NET-201": (
        "Baglanti koptu",
        "Sunucu veya ag baglantisi kesildi.",
        ["Sunucunun hala acik oldugunu kontrol edin.",
         "Tekrar baglanin; ayarlar sunucudan yeniden gelecek."],
    ),
    "NET-999": (
        "Bilinmeyen ag hatasi",
        "Beklenmeyen bir soket hatasi olustu.",
        ["Tekrar deneyin; sorun surerse netplay.log dosyasini paylasin."],
    ),
}

# Windows Winsock hata kodlari -> errno esdegeri.
_WIN_ERRNO = {
    10061: errno.ECONNREFUSED,
    10060: errno.ETIMEDOUT,
    10065: errno.EHOSTUNREACH,
    10064: errno.EHOSTUNREACH,
    10051: errno.ENETUNREACH,
    10050: errno.ENETUNREACH,
    10049: errno.EADDRNOTAVAIL,
    10013: errno.EACCES,
    11001: None,  # WSAHOST_NOT_FOUND -> DNS
}


def info(code):
    return ERRORS.get(code, ERRORS["NET-999"])


def label(code):
    """Ornek: 'NET-101: Sunucu baglantiyi reddetti'."""
    return "%s: %s" % (code, info(code)[0])


def fixes(code):
    return list(info(code)[2])


def classify(exc):
    """Bir soket istisnasini en anlamli hata koduna esler."""
    if isinstance(exc, socket.gaierror):
        return "NET-104"
    if isinstance(exc, ConnectionRefusedError):
        return "NET-101"
    if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
        return "NET-101"
    num = getattr(exc, "errno", None)
    win = getattr(exc, "winerror", None)
    if win in _WIN_ERRNO:
        if _WIN_ERRNO[win] is None:
            return "NET-104"
        num = _WIN_ERRNO[win]
    if num is None and getattr(exc, "args", None):
        a = exc.args[0]
        if isinstance(a, int):
            num = a
    if num in _WIN_ERRNO:
        if _WIN_ERRNO[num] is None:
            return "NET-104"
        num = _WIN_ERRNO[num]
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return "NET-102"
    if num == errno.ECONNREFUSED:
        return "NET-101"
    if num == errno.ETIMEDOUT:
        return "NET-102"
    if num in (errno.EHOSTUNREACH, errno.ENETUNREACH, errno.EADDRNOTAVAIL):
        return "NET-103"
    if num == errno.EACCES:
        return "NET-105"
    return "NET-999"


def pick_error(errors):
    """Deneme listesindeki hatalardan en aciklayici kodu secer.

    errors: [(port/ip, exc), ...]
    Oncelik: reddedilme (sunucu ayakta) > zaman asimi > ag yok > belirsiz.
    """
    codes = [classify(e) for _t, e in errors]
    for c in ("NET-101", "NET-106", "NET-102", "NET-103", "NET-105", "NET-104"):
        if c in codes:
            return c
    return "NET-999"


def set_error(n, code, detail=""):
    """Hata kodunu ve dostca metni oturum sozlugune yazar (log netplay'de)."""
    if n is None:
        return
    title, cause, fx = info(code)
    n["error_code"] = code
    n["error_title"] = title
    n["error_cause"] = cause
    n["error_fix"] = fx
    n["error_detail"] = detail or ""
    n["error"] = label(code)


def clear_error(n):
    if n is None:
        return
    n["error_code"] = ""
    n["error_title"] = ""
    n["error_cause"] = ""
    n["error_fix"] = []
    n["error_detail"] = ""
    n["error"] = ""


def local_ips():
    """Makinenin IPv4 adresleri (teshis ve LAN yayini icin)."""
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ips.add(s.getsockname()[0])
        finally:
            s.close()
    except Exception:
        pass
    try:
        for _fam, _t, _p, _cn, sa in socket.getaddrinfo(
                socket.gethostname(), None, socket.AF_INET):
            ips.add(sa[0])
    except Exception:
        pass
    ips.discard("0.0.0.0")
    return sorted(ips)


def lan_ips(primary=""):
    """Paylasima uygun LAN IPv4 adresleri (sanal 127/169.254 haric), sirali.

    Okul/paylasim makinelerinde birden fazla ag karti (VirtualBox, VPN) olur;
    boylece sunucu sahibi dogru adresi arkadasina verebilir.
    """
    def rank(ip):
        if ip.startswith("192.168."):
            return 0
        if ip.startswith("10."):
            return 1
        if ip.startswith("172."):
            return 2
        return 3

    primary = (primary or "").strip()
    ips = [ip for ip in local_ips()
           if not ip.startswith("127.") and not ip.startswith("169.254.")]
    ips.sort(key=lambda ip: (0 if ip == primary else 1, rank(ip)))
    if primary in ips:
        ips.remove(primary)
        ips.insert(0, primary)
    return ips


def env_lines():
    """netplay.log'a yazilacak ortam/teshis satirlari."""
    return [
        "ENV os=%s %s python=%s" % (platform.system(), platform.release(),
                                    sys.version.split()[0]),
        "ENV host=%s ips=%s" % (socket.gethostname(), ",".join(local_ips()) or "-"),
    ]


def log_lines(code, detail="", target=""):
    """Hata kodunu ayrintili, log'a yazilabilir satirlara cevirir."""
    title, cause, fx = info(code)
    out = ["ERR %s target=%s title=%s" % (code, target or "-", title),
           "ERR %s surelyen=%s" % (code, cause)]
    if detail:
        out.append("ERR %s detail=%s" % (code, detail))
    for i, f in enumerate(fx, 1):
        out.append("ERR %s fix%d=%s" % (code, i, f))
    return out
