# OLTI website workspace

The web front of OLTI (the boss's request 2; plan "Jalan A" approved by the user 2026-10-07, started 2026-10-12). Lives in D:\Zul\#WEBSITEOLTI (user's choice), Git remote https://github.com/zulbitbuzz/olti-web.git (private). The OLTI app itself lives in C:\Users\MSI\Documents\Codex\2026-09-23\referenced-chatgpt-conversation-this-is-an-4\outputs\OLTI_LOCAL (its CLAUDE.md has the full history and rules).

Rules:
- The OLTI app must never be disturbed: the website is a separate program (port 8080) that only talks to the LAN server through its protocol; changes to lan_server.py happen in the OLTI repo, restart it only while no editor job runs and ALWAYS via explorer.exe + the Startup shortcut (never from a Claude task).
- Start long-lived processes (this website too) only through MULAI_WEBSITE.vbs opened by explorer.exe, never as a child of a Claude task.
- Python standard library only; no packages installed into the OLTI admin Python.
- Secrets: the OLTI master key (bridge_v4.json) is read in memory only, never logged/printed/sent to a browser; passwords only as scrypt hashes; tokens only as SHA-256 hashes; data/ and config.json never in Git. Claude never types or sets anyone's password: people use one-time invitation links.
- An editor only ever gets their own data (calls are made with that editor's key); calls never send 'versi' (the Dasbor must not think a PC is online).
- Commit every change, push, tag published versions. No .bak files.
- Stages: 0 setup, 1 login, 2 view pages, 3 actions (server-side queue in lan_server, Buat naskah/video, judul, link film, Ubah naskah, pages replacing Google Sheets), 4 side-by-side test, 5 daily use (Telegram moves here; local files stay with the agent on each PC).

Log:
- 2026-10-12 stage 0-2 built: server.py (ThreadingHTTPServer, CSP script-src 'self', X-OLTI header + Origin check on POST, 1 MB bodies), oltiweb/auth.py (people admin/boss/ava..aldis, scrypt, invitations 7 days, 5 fails/15 min, sessions 12 h idle / 7 days), oltiweb/olti.py (lan_server client, editor keys by HMAC), oltiweb/api.py (Dasbor, Riwayat, Naskah, Kandidat with role filters), web/ (index.html, app.js, i18n.js ID/EN/KR, style.css dark/light), tools/undang.py. Tests 4/4. Real data read check: Dasbor 0.13 s, 365 scripts for admin, 81 for Ava only.
