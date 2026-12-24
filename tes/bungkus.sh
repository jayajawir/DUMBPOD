#!/bin/zsh
# Bungkus dua zip siap bagi. pakai: zsh tes/bungkus.sh FOLDER_HASIL
set -e; A="${0:A:h:h}"; H="${1:A}"; mkdir -p "$H"; T="$(mktemp -d)"
for os in Windows Mac; do
  P="$T/$os/DUMBPOD"; mkdir -p "$P/bekal"; cp -R "$A/extension" "$A/mesin" "$A/README.md" "$P/"; cp -R "$A/bekal/model" "$P/bekal/"; find "$P" \( -name __pycache__ -o -name .DS_Store \) -prune -exec rm -rf {} +
  if [[ $os == Windows ]]; then cp "$A/PASANG.bat" "$A/COPOT.bat" "$P/"; rm "$P/mesin/kebutuhan.txt"; else cp "$A/PASANG.command" "$P/"; chmod +x "$P/PASANG.command"; rm "$P"/mesin/{pasang.py,kebutuhan-windows.txt}; fi
  rm -f "$P/mesin/kebutuhan-windows.in" "$H/DUMBPOD-$os.zip"; (cd "$T/$os" && zip -qrX "$H/DUMBPOD-$os.zip" DUMBPOD)
done; rm -rf "$T"; ls -l "$H"
