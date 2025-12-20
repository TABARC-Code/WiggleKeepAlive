## `IDIOTS_GUIDE.md`

```markdown

# The Idiot’s Guide to WiggleKeepAlive

This is the bit where you get a working result without becoming a part-time DevOps engineer.

If you already are a part-time DevOps engineer, I’m sorry. You did that to yourself.

## Step 0: What you are building

A tray app.
It sits near the clock.
It lies to Windows every so often so your screen stays awake.

It is not subtle. It is not deep. It is just persistent.

## Step 1: Put the repo somewhere sane

Example:
- C:\dev\WiggleKeepAlive

Do not put it on OneDrive unless you enjoy random file locks and weird sync conflicts.

## Step 2: Build the single-file EXE

Open Command Prompt in the repo folder and run:

```bat
build_exe_onefile.bat
When it finishes, you will have:

dist\WiggleKeepAlive.exe

If you do not have that file, stop and read the console output.
It’s usually telling you exactly what went wrong, in the tone of a disappointed Victorian headmaster.

Step 3: Run it
Double-click:

dist\WiggleKeepAlive.exe

You should see a tray icon appear.
If you don’t see it, click the little arrow near the clock to show hidden icons.

Step 4: Use it
Right-click the tray icon.

Menu options:

Pause: stops nudging

Run now: nudges immediately

Only when idle: means it only nudges if you have been idle for the threshold

Idle threshold: cycles 30, 60, 120, 300 seconds

Interval: cycles 15, 30, 60, 120 seconds

Run on startup: creates a Task Scheduler entry so it starts when you log in

Exit: closes it properly

Hotkey:

Ctrl+Alt+P toggles pause

If the hotkey does nothing, that’s Windows being precious about input hooks.
Use the tray menu, or run the exe as Administrator if you really need the hotkey.

Step 5: Make it start on login (Task Scheduler)
In the tray menu:

Run on startup: ON

This creates a scheduled task named WiggleKeepAlive.

To confirm:

Open Task Scheduler

Task Scheduler Library

Look for WiggleKeepAlive

To remove it:

tray menu: Run on startup: OFF

Step 6: Make settings stick
They already do.

Config location:

%APPDATA%\WiggleKeepAlive\config.json

If you want to reset everything:

Exit the app

Delete that file

Relaunch

Step 7: Signing (optional but recommended if you share the exe)
If this is only for your own machine, you can skip signing.
If you plan to hand it to other people, sign it unless you enjoy SmartScreen warnings.

What you need:

a code-signing certificate (PFX)

Then:

bat
Copy code
sign_exe.bat C:\path\to\cert.pfx YOUR_PFX_PASSWORD
Also, timestamping is included in the script.
Without it, your signature becomes worthless later. Windows loves time-based betrayal.

Common failures and what they mean
The tray icon appears then vanishes
Usually a crash. Run from a terminal to see the error output:

open cmd

run dist\WiggleKeepAlive.exe

Hotkey doesn’t work
keyboard module can require elevation.
Use tray controls, or run as admin.

Startup toggle does nothing
You are running the script, not the EXE.
Build onefile, run the exe, then toggle.

“pip install” fails on first run
Your Python install is broken, or pip is blocked, or corporate policy is doing corporate policy.
Install dependencies manually or use the EXE build path which bundles them.
