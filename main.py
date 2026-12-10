# -*- coding: utf-8 -*-
"""HEX ARENA - giris noktasi.

Kurulum:  pip install raylib
Calistir: python main.py

WASD hareket | Ctrl com | Space zipla | Mouse sol ates | Mouse sag nisan
R reload | 1 ana silah | 2 tabanca | 3 bicak | Y incele | Scroll slot
X / C / V skill | G ulti | E bomba kur/defuse | TAB skor | ESC duraklat
"""
if __name__ == "__main__":
    try:
        import updater
        if updater.check_and_update():
            import sys
            sys.exit(0)
    except Exception:
        pass
    try:
        from app import main
    except ImportError as exc:
        print("Oyun baslatilamadi: eksik paket olabilir.")
        print("Kurulum:  pip install -r requirements.txt")
        print("Hata:", exc)
        try:
            input("Kapatmak icin Enter'a basin...")
        except EOFError:
            pass
    else:
        main()
