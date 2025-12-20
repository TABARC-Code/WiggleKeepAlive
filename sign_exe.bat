@echo off
setlocal

set EXE=dist\WiggleKeepAlive.exe

if not exist "%EXE%" (
  echo EXE not found: %EXE%
  echo Build it first: build_exe_onefile.bat
  exit /b 1
)

if "%~1"=="" (
  echo Usage:
  echo   sign_exe.bat path\to\cert.pfx
  echo Example:
  echo   sign_exe.bat C:\certs\codesign.pfx
  exit /b 1
)

set PFX=%~1

if "%~2"=="" (
  echo Usage:
  echo   sign_exe.bat path\to\cert.pfx PFX_PASSWORD
  exit /b 1
)

set PFX_PASS=%~2

echo Signing: %EXE%
signtool sign /fd SHA256 /f "%PFX%" /p "%PFX_PASS%" ^
  /tr http://timestamp.digicert.com /td SHA256 ^
  "%EXE%"

echo.
echo Verifying signature
signtool verify /pa /v "%EXE%"

endlocal
