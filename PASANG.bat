@echo off
setlocal
chcp 65001 >nul
title Memasang DUMBPOD
cd /d "%~dp0"
echo.
echo  Memasang DUMBPOD
echo  Biarkan jendela ini terbuka sampai ada tulisan SELESAI.
echo.
if not exist "%~dp0mesin\pasang.py" goto belumextract
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" goto arm
if "%LOCALAPPDATA%"=="" goto gagal
set "DATA=%LOCALAPPDATA%\DUMBPOD"
set "UV=%DATA%\bin\uv.exe"
set "UV_PYTHON_INSTALL_DIR=%DATA%\python"
set "UV_CACHE_DIR=%DATA%\uv-cache"
set "PYTHONUTF8=1"
set "PYTHONHOME="
set "PYTHONPATH="
if not exist "%DATA%\bin" mkdir "%DATA%\bin"

echo  1/4 Menyiapkan alat pemasang
if defined DUMBPOD_JENDELA echo @@lapor 0 3 Menyiapkan alat pemasang
if exist "%UV%" goto adauv
curl.exe -L --fail --retry 3 --progress-bar -o "%DATA%\bin\uv.zip" "https://files.pythonhosted.org/packages/bf/58/06a44d31faa6c149eb8ff52b5f8788a1a7ab49a99600d648c49c96d0f53d/uv-0.14.0-py3-none-win_amd64.whl"
if errorlevel 1 goto internet
certutil -hashfile "%DATA%\bin\uv.zip" SHA256 | findstr /i "bf2aa77b0798ddc74520593c4a89f37deca603761eec08a792587a934f42ecb3" >nul
if errorlevel 1 goto rusak
tar.exe -xf "%DATA%\bin\uv.zip" -C "%DATA%\bin"
if errorlevel 1 goto gagal
move /y "%DATA%\bin\uv-0.14.0.data\scripts\uv.exe" "%UV%" >nul
if errorlevel 1 goto gagal
del "%DATA%\bin\uv.zip"
:adauv

echo  2/4 Mengunduh mesin, sekitar 500 MB, sekali saja
if defined DUMBPOD_JENDELA echo @@lapor 3 22 Mengunduh mesin dan ffmpeg
if exist "%DATA%\venv\Scripts\python.exe" goto adavenv
"%UV%" venv --quiet --clear --managed-python --python 3.13 "%DATA%\venv"
if errorlevel 1 goto internet
:adavenv
"%UV%" pip install --python "%DATA%\venv\Scripts\python.exe" -r "%~dp0mesin\kebutuhan-windows.txt"
if errorlevel 1 goto internet

"%DATA%\venv\Scripts\python.exe" -u "%~dp0mesin\pasang.py"
if errorlevel 1 goto foto
if not defined DUMBPOD_OTOMATIS pause
exit /b 0

:belumextract
echo  File zip-nya belum dibuka. Klik kanan file zip DUMBPOD, pilih Extract All,
echo  lalu buka PASANG.bat dari folder hasilnya.
goto akhir
:arm
echo  BELUM BERHASIL: DUMBPOD butuh laptop dengan prosesor Intel atau AMD.
goto akhir
:rusak
del "%DATA%\bin\uv.zip"
:internet
echo.
echo  BELUM BERHASIL: unduhannya terputus. Cek internet, lalu buka PASANG.bat lagi.
echo  Yang sudah terunduh tidak diulang.
goto foto
:gagal
echo.
echo  BELUM BERHASIL.
:foto
echo  Kalau masih gagal, foto layar ini dan kirim ke Mas Jaya.
:akhir
echo.
if not defined DUMBPOD_OTOMATIS pause
exit /b 1
