@echo off
rem Merakit Pasang-DUMBPOD.exe di Windows. Dipakai GitHub Actions.
cd /d "%~dp0.."
if not exist hasil mkdir hasil
git archive --format=zip --prefix=DUMBPOD/ -o hasil\paket.zip HEAD PASANG.bat COPOT.bat README.md mesin extension bekal || exit /b 1
"%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /utf8output /codepage:65001 /win32icon:pemasang\dumbpod.ico /resource:hasil\paket.zip,paket /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /out:hasil\Pasang-DUMBPOD.exe pemasang\Pasang.cs || exit /b 1
