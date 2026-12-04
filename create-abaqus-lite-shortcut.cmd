@echo off
setlocal
cd /d "%~dp0"
set "compiler=%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%compiler%" set "compiler=%SystemRoot%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%compiler%" (
  echo The Windows .NET Framework 4 C# compiler is required to build Abaqus-Lite.exe.
  exit /b 1
)
"%compiler%" /nologo /target:winexe /optimize+ /reference:System.Windows.Forms.dll /reference:Microsoft.CSharp.dll /win32icon:"scripts\windows\Abaqus-Lite.ico" /out:"Abaqus-Lite.exe" "scripts\windows\AbaqusLite.cs"
if errorlevel 1 exit /b 1
if /i "%~1"=="--build-only" exit /b 0
start "" /wait "%~dp0Abaqus-Lite.exe" --create-shortcut
if errorlevel 1 exit /b 1
echo Abaqus-Lite is ready on your Windows desktop.
