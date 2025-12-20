# WiggleKeepAlive

A Windows tray utility that keeps your screen awake by faking the smallest possible amount of “user is alive” activity.

It wiggles the mouse by one pixel and back. It taps NumLock and puts it back how it found it. That’s it.

No services. No registry hacks. No drama.
Just a tiny lie repeated at intervals, the way enterprise software likes it.

## Features

- Tray icon menu
  - Pause or Resume
  - Run now
  - Only when idle: ON or OFF
  - Idle threshold cycling
  - Interval cycling
  - Run on startup: ON or OFF (Task Scheduler)
  - Exit
- Global pause hotkey: Ctrl+Alt+P
- Config persistence in %APPDATA%\WiggleKeepAlive\config.json
- Startup persistence via Task Scheduler, not the registry

## Install and run from source

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m wigglekeepalive
Note:
The script can also self-install dependencies on first run via pip.
If you don’t want that behaviour, remove ensure_dependencies() from main.py and install requirements normally.

Build a single-file EXE
bat
Copy code
build_exe_onefile.bat
Output:

dist\WiggleKeepAlive.exe

PyInstaller onefile extracts to a temp folder at runtime. That’s how it works. It’s not a bug, it’s a lifestyle.

Sign the EXE
You need a code-signing certificate. There is no free lunch here.

Install the Windows SDK (for signtool), then:

bat
Copy code
sign_exe.bat C:\path\to\cert.pfx YOUR_PFX_PASSWORD
Also: timestamp the signature. If you don’t, it will “expire” and Windows will treat you like a stranger again.

GitHub Actions build
Workflow:

.github/workflows/build-windows-onefile-exe.yml

It builds the onefile exe and uploads it as an artefact.
If you add secrets, it also signs the exe.

Secrets:

CERT_PFX_BASE64 base64 of your .pfx file

CERT_PASSWORD password for the .pfx

Config file
Location:

%APPDATA%\WiggleKeepAlive\config.json

Keys:

interval_seconds

idle_only

idle_threshold_seconds

hotkey

Startup task
The tray toggle creates a scheduled task:

Task name: WiggleKeepAlive

Trigger: ONLOGON

Run level: LIMITED (user context)

This toggle only works from the EXE build, because scheduling python.exe plus arguments is a quoting circus and I’m not enabling that particular kind of suffering.
