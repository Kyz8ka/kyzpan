#!/bin/bash
set -e
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "Python не найден. Установи: sudo pacman -S python python-pillow python-pyqt6"
  exit 1
fi

if ! "$PY" -c "import PyQt6, PIL" >/dev/null 2>&1; then
  echo "Не хватает зависимостей. Установи на Arch Linux:"
  echo "  sudo pacman -S python python-pillow python-pyqt6"
  exit 1
fi

exec "$PY" kyzpan.py
