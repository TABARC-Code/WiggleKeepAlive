# Security

This tool simulates local user input (mouse movement and a NumLock key press) to prevent idle sleep or lock.

What it dose'nt do
- No networking
- No telemetry
- No persistence beyond config file
- No background services

Threat surface
- It runs on your machine and touches input APIs. That’s the entire point.
- The global hotkey library may require elevated permissions on some systems because Windows treats input hooks like contraband.

Practical advice
- Build from source if you care about integrity.
- If you distribute binaries, sign them and timestamp the signature.
