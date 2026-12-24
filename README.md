![DUMBPOD: masukin satu folder, kelar](logo/spanduk.png)

# DUMBPOD

Panel Premiere: pilih satu folder podcast, timeline tersusun sendiri (kamera, audio bersih, marker alasan). Semua AI jalan di laptopmu, tanpa langganan dan tanpa internet sesudah dipasang.

**[Unduh untuk Windows](../../releases/latest/download/Pasang-DUMBPOD.exe)** · **[Unduh untuk Mac](../../releases/latest/download/DUMBPOD-Mac.zip)**

## Langkah singkat

**Pasang di Windows 10/11 (sekali saja)**

1. Tutup Premiere, lalu klik dua kali **Pasang-DUMBPOD.exe**.
2. Kalau muncul "Windows protected your PC": **More info** > **Run anyway**. Ini muncul karena pemasangnya belum punya tanda tangan digital berbayar.
3. Klik **Pasang**, tunggu sampai **Selesai**. ffmpeg dan semua AI ikut terpasang.

**Pasang di Mac M1 ke atas (sekali saja)**

1. Buka file zip, tutup Premiere, lalu klik kanan **PASANG.command** > **Open**.
2. Kalau ditolak: System Settings > Privacy & Security > **Open Anyway**.
3. Tunggu sampai tulisan **SELESAI**.

Butuh internet sekali (sekitar 3 GB) dan ruang kosong 8 GB. Kalau terputus, buka lagi pemasangnya; yang sudah terunduh tidak diulang.

**Pakai**

1. Taruh semua video kamera dan rekaman mic satu episode di **satu folder**.
2. Di Premiere, buka project, lalu **Window > Extensions > DUMBPOD**.
3. Pilih gaya, klik **Pilih folder podcast**, tunggu. Timeline baru masuk sendiri; timeline lama tidak disentuh.
4. Tonton, terutama di marker **CEK**.

Panel hanya bertanya "ini suara siapa?" kalau pengenalnya benar-benar ragu. Hasil (XML + audio bersih) ada di folder `DUMBPOD` di dalam folder podcast. Kalau terhenti, klik lagi: lanjut dari langkah terakhir.

## Gaya
- **Calm**, kayak PutBal: ditahan lama, sahut-sahutan tetap ganti kamera. Giliran bersih = close-up bergantian, numpuk = wide.
- **Serius**, kayak Endgame-nya Gita Wirjawan: jarang pindah, jawaban pendek diabaikan.
- **Rame**, kayak podcast Deddy Corbuzier atau Vindes: cepat pindah, reaksi pendengar ikut kelihatan.

"Iya", "hmm", dan mengulang kata lawan bicara tidak memindahkan kamera, kecuali wajahnya ekspresif. Ganti gaya di folder yang sama sekitar satu menit, jadi timeline baru (v2, v3, ...). Angka tiap gaya dan penelitian di baliknya ada di `mesin/gaya.py`.

## Susunan yang didukung
- 2 orang: kamera lebar + close-up tiap orang.
- 3 orang atau lebih: kamera lebar + close-up tiap orang (Resister).
- 3 orang: kamera lebar + satu close-up untuk dua tamu + satu close-up host.
- Ada orang yang tidak punya close-up: saat dia bicara dipakai kamera lebar.
- Satu kamera berisi semua orang: jadi timeline dengan audio bersih, tanpa ganti kamera.
- Ukuran timeline selalu ikut video asli.
- Mic: satu file per orang, satu file multikanal, atau dua kanal di kamera.

Belum didukung: semua orang dalam satu mic campuran, dan satu kamera yang rekamannya terbagi beberapa file.

## Catatan pemasangan
- **Kecepatan di Windows:** kalau ada kartu NVIDIA (4 GB ke atas), pemasang otomatis memakainya (unduhan tambahan sekitar 1,3 GB). Tanpa itu AI jalan di prosesor: lebih lama, hasilnya setara.
- **Folder di jaringan/NAS (Windows):** sambungkan dulu jadi huruf drive (klik kanan > Map network drive).
- **Memperbarui:** unduh pemasang terbaru, buka lagi. **Mencopot (Windows):** buka pemasangnya, klik **Copot**.
- **Kalau .exe diblokir antivirus:** unduh [versi zip](../../releases/latest/download/DUMBPOD-Windows.zip), Extract All, lalu buka `PASANG.bat`.
- Pemasang menyalakan `PlayerDebugMode` Adobe supaya panel buatan sendiri (tanpa tanda tangan Adobe) boleh dibuka. Setelan ini berlaku untuk semua panel, jadi pasang panel lain hanya dari sumber yang dipercaya.

| AI lokal | Tugas |
|---|---|
| Whisper large-v3-turbo (Mac: mlx-whisper, Windows: faster-whisper) | teks per kata |
| AST AudioSet | mendengar ketawa |
| MediaPipe Face Landmarker | mengenali orang: ukuran wajah dan gerak bibir dicocokkan dengan mic |

## Isi folder
- `extension/`: panel. `mesin/`: otaknya (Python). `bekal/`: model wajah. `pemasang/`: jendela pemasang Windows. `tes/`: tes otomatis, dijalankan GitHub di Windows tiap ada perubahan.
- `mesin/dumbpod.py FOLDER [--gaya calm|serius|rame]`: jalan tanpa panel.
- Urutan: `kenali` > `audio` > `dengar` > `rencana2` + `aturan2` (2 sisi) atau `rencana3` (tiap orang satu kamera) > `tulis`.
- Aturan potong berasal dari skill putbal-edit. Koreksi baru: ubah di `aturan2.py` / `rencana3.py`, lalu buka pemasangnya lagi.
- Mac: data di `~/Library/Application Support/DUMBPOD`, file sementara di `~/Library/Caches/DUMBPOD`. Windows: semuanya di `%LOCALAPPDATA%\DUMBPOD`. Catatan proses terakhir: `catatan.txt`.
