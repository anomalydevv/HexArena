#!/usr/bin/env sh
# HEX ARENA baslatici: gerekli Python paketini (raylib) yoksa kurar, oyunu acar.
cd "$(dirname "$0")" || exit 1

PY=python3
if ! command -v python3 >/dev/null 2>&1; then
    PY=python
fi
if ! command -v "$PY" >/dev/null 2>&1; then
    echo "Python bulunamadi. Once Python 3 kurun."
    exit 1
fi

if ! "$PY" -c "import raylib" >/dev/null 2>&1; then
    echo "raylib kuruluyor..."
    "$PY" -m pip install --user --quiet raylib || {
        echo "raylib kurulamadi. 'pip install raylib' komutunu deneyin."
        exit 1
    }
fi

exec "$PY" main.py
