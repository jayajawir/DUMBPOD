#!/bin/zsh
# Pasang DUMBPOD: panel Premiere + AI lokal. Aman dijalankan berulang, yang sudah ada dilewati.
set -e
SINI="${0:A:h}"; DATA="${DUMBPOD_DATA:-$HOME/Library/Application Support/DUMBPOD}"; CEP="$HOME/Library/Application Support/Adobe/CEP/extensions/com.masjaya.dumbpod"
gagal(){ echo; echo "BELUM BERHASIL: $1"; echo "Foto layar ini dan kirim ke Mas Jaya."; exit 1; }
trap 'gagal "berhenti di tengah jalan (baris $LINENO)"' ERR
echo "Memasang DUMBPOD"; echo
[[ "$(uname -m)" == arm64 ]] || gagal "DUMBPOD butuh Mac dengan chip Apple (M1 ke atas)."
# macOS bisa menolak Terminal membaca Downloads/Desktop/Documents. File ini sendiri tetap terbuka karena diklik langsung.
if ! head -c 1 "$SINI/bekal/model/face_landmarker.task" >/dev/null 2>&1 || ! ls "$SINI/mesin" "$SINI/extension" >/dev/null 2>&1; then
  echo "BELUM BERHASIL: isi folder DUMBPOD tidak bisa dibaca."
  echo "Biasanya karena macOS belum mengizinkan Terminal membuka folder tempat DUMBPOD disimpan."; echo
  echo "Caranya:"
  echo "1. Di Finder tekan Cmd+Shift+H (folder rumah), lalu pindahkan folder DUMBPOD ke situ."
  echo "2. Buka PASANG.command dari folder yang baru."; echo
  echo "Kalau masih gagal, unduh ulang DUMBPOD, atau foto layar ini dan kirim ke Mas Jaya."
  exit 1
fi
mkdir -p "$DATA/bin" "$DATA/model/whisper" "$DATA/model/ast"
(( $(df -g "$DATA" | awk 'NR==2{print $4}') >= 8 )) || gagal "Ruang kosong Mac kurang. Sediakan minimal 8 GB."
[[ -f "$DATA/model/face_landmarker.task" ]] || cp "$SINI/bekal/model/face_landmarker.task" "$DATA/model/"
if [[ ! -x "$DATA/venv/bin/python" || ! -f "$DATA/venv/lengkap" ]] && ! "$DATA/venv/bin/python" -c 'import mlx_whisper,torch,transformers,mediapipe,cv2,soundfile,scipy' 2>/dev/null; then
  echo "1/3 Mengunduh mesin (sekitar 1 GB, sekali saja)"
  [[ -x "$DATA/bin/uv" ]] || curl -LsSf https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$DATA/bin" sh >/dev/null
  export UV_PYTHON_INSTALL_DIR="$DATA/python" UV_CACHE_DIR="$DATA/uv-cache"
  "$DATA/bin/uv" venv --quiet --clear --python 3.13 "$DATA/venv"
  "$DATA/bin/uv" pip install --python "$DATA/venv/bin/python" -r "$SINI/mesin/kebutuhan.txt"
  rm -rf "$DATA/uv-cache"; touch "$DATA/venv/lengkap"
else echo "1/3 Mesin sudah ada"; fi
if [[ ! -x "$DATA/bin/ffmpeg" ]]; then cp "$("$DATA/venv/bin/python" -c 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())')" "$DATA/bin/ffmpeg"; chmod +x "$DATA/bin/ffmpeg"; fi
ambil(){ # tujuan, url, sha256 (boleh kosong)
  [[ -s "$1" ]] && return 0
  curl -L --fail --retry 3 -C - --progress-bar -o "$1.unduh" "$2"
  [[ -z "$3" || "$(shasum -a 256 "$1.unduh" | cut -d' ' -f1)" == "$3" ]] || { rm -f "$1.unduh"; gagal "Unduhan rusak. Buka PASANG.command sekali lagi."; }
  mv "$1.unduh" "$1"; }
echo "2/3 AI lokal (sekitar 2 GB, sekali saja)"
W=https://huggingface.co/mlx-community/whisper-large-v3-turbo/resolve/a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb
A=https://huggingface.co/MIT/ast-finetuned-audioset-10-10-0.4593/resolve/f826b80d28226b62986cc218e5cec390b1096902
ambil "$DATA/model/whisper/config.json" $W/config.json ""
ambil "$DATA/model/whisper/weights.safetensors" $W/weights.safetensors 951ed3fc1203e6a62467abb2144a96ce7eafca8fa77e3704fdb8635ff3e7f8a6
ambil "$DATA/model/ast/config.json" $A/config.json ""
ambil "$DATA/model/ast/preprocessor_config.json" $A/preprocessor_config.json ""
ambil "$DATA/model/ast/model.safetensors" $A/model.safetensors ae0c1e2ad4e1381d851fa9bf298ba13ebc9c5a914cdee2dbe427a6583869924d
echo "3/3 Memasang panel di Premiere"
if [[ -z "$DUMBPOD_TANPA_PANEL" ]]; then
  mkdir -p "$CEP"; rsync -a --delete "$SINI/extension/" "$CEP/"; rsync -a --delete --exclude __pycache__ "$SINI/mesin/" "$CEP/mesin/"
  for v in 11 12 13; do defaults write com.adobe.CSXS.$v PlayerDebugMode 1; done    # izinkan panel buatan sendiri
fi
echo; echo "Mengetes AI lokal:"; "$DATA/venv/bin/python" -W ignore "$SINI/mesin/cek.py" 2>/dev/null || gagal "ada AI lokal yang tidak jalan (lihat tanda ✕)."
echo; echo "SELESAI. Tutup lalu buka lagi Premiere, kemudian Window > Extensions > DUMBPOD."
