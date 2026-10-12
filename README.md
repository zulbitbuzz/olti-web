# Bitbuzz OLTI — Website

Website OLTI (Jalan A): aplikasi OLTI lengkap lewat browser. Pekerjaan berat (render, film, CapCut) tetap dikerjakan agent OLTI di PC editor.

- **Aplikasi PC**: aplikasi OLTI asli dari tiap PC (Buat naskah, Buat video, Antrean, Hasil, Pengaturan, Dasbor …), dibuka di dalam website. PC editor yang menyambung keluar ke website (agent OLTI v3.20+), jadi tidak ada yang masuk ke PC editor dan ini tetap jalan bila website pindah ke VPS/domain.
- **Ringkasan server**: Dasbor, Riwayat, Naskah, Kandidat langsung dari server LAN OLTI (juga saat PC editor mati).
- Video hasil bisa diputar dan diunduh di browser. Tombol yang harus di depan PC (Buka folder, Buka CapCut, login akun, pasang update) hanya di PC itu.
- Hak akses: admin semua PC; boss semua PC tapi hanya melihat; editor hanya PC-nya sendiri.
- Kategori: kotak pilihan kategori di atas menu (OLTI · Rekap film, Dubbing CN→KO, Website untuk admin). Kategori baru = satu entri di `KATEGORI` (`web/app.js`) plus halamannya.
- **Dubbing CN→KO**: video Mandarin → dubbing + subtitle Korea, dikerjakan di PC yang dipilih (skill `bitbuzz-cn-dubbing`). Di tiap PC harus menyala `MULAI_PANEL_DUBBING.vbs` (folder skill; taruh pintasannya di `shell:startup`). Semua orang yang login boleh memakai PC mana pun. Claude di PC itu menerjemahkan otomatis.
- Hanya memakai Python bawaan (tanpa paket tambahan). Kunci server OLTI hanya dibaca server website (dari `bridge_v4.json` folder admin), tidak pernah dikirim ke browser.

## Menyalakan
- Klik dua kali `MULAI_WEBSITE.vbs` (tanpa jendela). Alamat: `http://ZUL-KANTOR:8080` (lihat `config.json`).
- Log: `logs/web.log`.

## Akun
- Orang: admin, boss, ava, gista, ardi, jati, aldis. ID (min 3) dan password (min 5) dibuat sendiri lewat tautan undangan sekali pakai (7 hari); setelah itu masuk dengan ID + password.
- Buat tautan: halaman **Pengguna** (admin), atau `python tools/undang.py <nama>` di PC server.

## Memindah website ke PC lain / domain
1. Salin repo ini (Git) ke PC baru, salin `config.json` dan folder `data/` (akun dan sesi).
2. Sesuaikan `config.json`: `alamat_publik`, `olti_server`, `olti_folder_admin`; dan jalur Python di `MULAI_WEBSITE.vbs`.
3. PC editor mencari website di nama PC server OLTI port 8080. Bila website di alamat lain: isi `alamat_web` di `local_config.json` tiap PC (atau lewat update).
4. Untuk domain/internet: pasang HTTPS, set `"https_saja": true`, dan naikkan `password_minimal`.

## Tes
`python -m unittest discover tests`
