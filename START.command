#!/bin/bash
# Dvojnoj klik (Mac) ili: bash START.command
cd "$(dirname "$0")" || exit 1

echo "============================================"
echo "              FilmoraX"
echo "============================================"

# Najti Python
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
else
  echo "[ERROR] Python ne najden. Ustanovite Python 3."
  read -r -p "Nazhmite Enter..." _
  exit 1
fi
echo "Python: $PY"

echo "[1/5] Installing libraries..."
$PY -m pip install --quiet --upgrade pip
$PY -m pip install --quiet django pillow || $PY -m pip install --quiet --break-system-packages django pillow

echo "[2/5] makemigrations..."
$PY manage.py makemigrations
echo "[3/5] migrate..."
$PY manage.py migrate
echo "[4/5] loaddata..."
$PY manage.py loaddata cinema/fixtures/initial_data.json

echo "============================================"
echo " Sajt: http://127.0.0.1:8000/"
echo " Ctrl+C - ostanovit server"
echo "============================================"
( sleep 2; (open http://127.0.0.1:8000/ 2>/dev/null || xdg-open http://127.0.0.1:8000/ 2>/dev/null) ) &
$PY manage.py runserver
