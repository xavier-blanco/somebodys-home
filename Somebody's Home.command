#!/bin/sh
# Double-click / doble clic. Opens the game page in your browser. Abre la página del juego en el navegador.
cd "$(dirname "$0")" || exit 1
for p in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys;sys.exit(sys.version_info<(3,9))' 2>/dev/null; then
    "$p" app/app.py && echo "You can close this window. / Ya puedes cerrar esta ventana." && exit 0
    exit 1
  fi
done
echo "You need Python (free). Install it from https://www.python.org/downloads/ and open this again."
echo "Falta Python (gratuito). Instálalo desde https://www.python.org/downloads/ y vuelve a abrir esto."
