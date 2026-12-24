@echo off
setlocal
title Mencopot DUMBPOD
echo.
echo  Ini menghapus panel DUMBPOD dan semua AI-nya dari laptop ini.
echo  Video, project, dan hasil di folder podcast TIDAK dihapus.
echo  Tutup dulu Premiere.
echo.
if "%LOCALAPPDATA%"=="" exit /b 1
if "%APPDATA%"=="" exit /b 1
if defined DUMBPOD_OTOMATIS goto hapus
choice /c YT /m "Lanjut? Y = ya, T = tidak"
if errorlevel 2 exit /b 0
:hapus
if exist "%LOCALAPPDATA%\DUMBPOD" rmdir /s /q "%LOCALAPPDATA%\DUMBPOD"
if exist "%APPDATA%\Adobe\CEP\extensions\com.masjaya.dumbpod" rmdir /s /q "%APPDATA%\Adobe\CEP\extensions\com.masjaya.dumbpod"
if exist "%LOCALAPPDATA%\DUMBPOD" goto sisa
if exist "%APPDATA%\Adobe\CEP\extensions\com.masjaya.dumbpod" goto sisa
echo  SELESAI. DUMBPOD sudah dicopot.
if not defined DUMBPOD_OTOMATIS pause
exit /b 0
:sisa
echo  Masih ada file yang dipakai. Tutup Premiere, lalu buka COPOT.bat lagi.
if not defined DUMBPOD_OTOMATIS pause
exit /b 1
