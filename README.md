# Bitbuzz OLTI — Website

Website OLTI (Jalan A): tampilan dan data lewat browser, pekerjaan berat (render, film, CapCut) tetap dikerjakan agent OLTI di PC editor.

- Hanya memakai Python bawaan (tanpa paket tambahan).
- Data diambil dari **server LAN OLTI** (`lan_server.py` di folder OLTI admin) dengan protokol yang sama seperti aplikasi OLTI.
- Kunci server OLTI hanya dibaca server website (dari `bridge_v4.json` folder admin), tidak pernah dikirim ke browser.

## Menyalakan
- Klik dua kali `MULAI_WEBSITE.vbs` (tanpa jendela). Alamat: `http://ZUL-KANTOR:8080` (lihat `config.json`).
- Log: `logs/web.log`.

## Akun
- Orang: admin, boss, ava, gista, ardi, jati, aldis. Password dibuat sendiri lewat tautan undangan sekali pakai (7 hari).
- Buat tautan: `python tools/undang.py <nama>` di PC server, atau halaman **Pengguna** (admin).

## Memindah website ke PC lain / domain
1. Salin repo ini (Git) ke PC baru, salin `config.json` dan folder `data/` (akun dan sesi).
2. Sesuaikan `config.json`: `alamat_publik`, `olti_server`, `olti_folder_admin`; dan jalur Python di `MULAI_WEBSITE.vbs`.
3. Untuk domain/internet: pasang HTTPS dan set `"https_saja": true`.

## Tes
`python -m unittest discover tests`
