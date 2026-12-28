# Panduan Prompt Siap Pakai — Drag Drive Simulator (Roblox + Blender)

Kumpulan prompt siap copy-paste yang disusun berurutan dari awal sampai game **Drag Drive Simulator** bisa dimainkan. Cukup salin, ubah bagian di dalam `[kurung siku]` sesuai seleramu, lalu kirim ke agent yang sesuai.

---

## Tahap 1 — Merancang Game (`roblox_agent.py`)

### 1.1 Konsep & Arsitektur Awal
```text
Buatkan Game Design Document (GDD) singkat dan struktur folder Luau untuk game Roblox konsep "Drag Drive Simulator" tema balap motor drag Indonesia.
Fitur utama yang saya mau:
- Free roam di jalan lurus/kota + arena balap drag 201m dan 402m
- Motor bisa di-upgrade & dimodifikasi di bengkel (mesin, ECU, knalpot, rasio gir, warna body)
- Transmisi bisa pilih Manual atau Auto, ada speedometer + RPM + shift light
- Ramah dimainkan di HP (tombol sentuh) maupun PC
Simpan rancangannya ke docs/GDD.md dan daftar RemoteEvent ke docs/remotes.md.
```

---

## Tahap 2 — Membuat Motor 3D & Aset di Blender (`blender_agent.py`)

> **Penting:** Agent Blender sudah diatur agar selalu memisahkan part motor (`Frame_Body`, `FrontFork_Handlebar`, `Wheel_Front`, `Wheel_Rear`, `Swingarm_Rear`, `Engine_Block`, `Exhaust_Pipe`) supaya roda bisa berputar, stang bisa belok, dan knalpot bisa diganti-ganti di Roblox Studio.

### 2.1 Motor Drag Bebek / Underbone (Gaya Tronton / Drag Indonesia)
```text
Buatkan model 3D motor drag bebek / underbone gaya drag Indonesia (rangka ramping, ban kecil/drag, stang jepit rendah, jok tipis, knalpot racing stainless melengkung ke samping, blok mesin terlihat jelas).
Gaya visual: [semi-realistis low-poly / stylized Roblox], warna utama [biru metalik & hitam doff].
Pastikan semua part modular terpisah, pivot roda tepat di as tengah, ban menempel di Z=0, skala pas untuk karakter Roblox R15, render preview 3/4 samping, cek hasilnya, dan export ke exports/motor_drag_bebek.fbx.
```

### 2.2 Motor Matic Drag / Bore-Up
```text
Buatkan model 3D motor matic drag gaya street racing (body depan ramping, dek kaki datar, shock belakang tabung, CVT & knalpot racing brong, ban profil tipis).
Gaya visual: [semi-realistis low-poly], warna utama [merah candy & aksen karbon].
Pisahkan part modularnya (termasuk Exhaust_Pipe dan Wheel_Front/Wheel_Rear dengan pivot di as tengah), render preview, cek proporsinya, lalu export ke exports/motor_matic_drag.fbx.
```

### 2.3 Motor Sport 2-Tak / 250cc Drag
```text
Buatkan model 3D motor sport drag [2-tak rangka delta / 250cc naked drag] dengan tangki aerodinamis, stang jepit, swingarm agak panjang khas drag bike, dan knalpot perut/racing.
Warna utama: [hijau lime & hitam gloss].
Pisahkan semua part modular, jaga tiap MeshPart di bawah 5.000 triangles, render preview, cek hasilnya, dan export ke exports/motor_sport_drag.fbx.
```

### 2.4 Paket Part Modifikasi Bengkel (Knalpot & Velg)
```text
Buatkan 3 variasi knalpot racing terpisah untuk sistem modifikasi bengkel Roblox:
1. Knalpot standar racing hitam matte (exports/exhaust_street.fbx)
2. Knalpot stainless blue-moon / titanium pelangi (exports/exhaust_titanium.fbx)
3. Knalpot drag pendek suara gahar (exports/exhaust_drag_short.fbx)
Pastikan titik origin (0,0,0) ketiganya berada tepat di pangkal lubang baut silinder agar bisa langsung di-swap di Roblox Studio tanpa menggeser posisi. Render preview masing-masing.
```

### 2.5 Aset Arena Drag 201m / 402m
```text
Buatkan paket aset low-poly untuk arena balap drag Roblox:
1. Lampu Start "Christmas Tree" dengan lampu pre-stage, stage, 3 kuning, hijau, dan merah sebagai objek terpisah agar bisa dinyalakan lewat script Roblox (exports/drag_tree.fbx)
2. Gapura Start & Finish dengan papan banner (exports/drag_gate.fbx)
3. Pagar pembatas lintasan modular sepanjang 4 meter (exports/track_barrier.fbx)
Render preview masing-masing dan cek proporsinya terhadap skala Roblox R15.
```

### 2.6 Prompt Revisi Cepat (Kalau Hasil Render Kurang Pas)
```text
Buka kembali scripts/[nama_file].py lalu perbaiki:
- [Contoh: roda belakang terlalu kecil, perbesar diameter ban jadi 0.60m]
- [Contoh: stang terlalu tinggi, turunkan 8cm dan buat lebih menyudut ke bawah gaya drag]
- [Contoh: knalpot masih sedikit menyentuh swingarm, geser 4cm ke luar sumbu X]
Jalankan ulang di Blender, cek preview terbarunya, lalu timpa file FBX-nya.
```

---

## Tahap 3 — Sistem Motor, Transmisi & HUD di Roblox (`roblox_agent.py`)

### 3.1 Fisika Motor & Sistem Gigi (Manual / Auto)
```text
Buatkan sistem kontrol & fisika motor drag di Roblox menggunakan model motor modular dari Blender (Frame_Body, FrontFork_Handlebar, Wheel_Front, Wheel_Rear, Swingarm_Rear, Exhaust_Pipe).
Fitur yang dibutuhkan:
- Motor stabil tidak gampang terguling (pakai AlignOrientation), tapi bisa wheelie ringan saat akselerasi/launch RPM tinggi
- Sistem transmisi 6 gigi (mode Manual & Auto bisa dipilih pemain)
- Kurva torsi & RPM realistis per gigi, rev limiter, dan efek suara mesin (pitch mengikuti RPM) + efek backfire/percikan api di ujung Exhaust_Pipe saat pindah gigi
- Simpan konfigurasi spek tiap motor di src/shared/BikeConfig.luau agar gampang tambah motor baru
Jelaskan langkah memasang HingeConstraint, SpringConstraint, dan VehicleSeat di Roblox Studio.
```

### 3.2 HUD Speedometer & Kontrol Mobile + PC
```text
Buatkan LocalScript untuk membuat HUD berkendara Drag Drive Simulator yang keren dan responsif di HP maupun PC:
- Speedometer digital (KM/H), bar/jarum RPM, indikator gigi (N, 1-6), dan shift light yang berkedip saat waktu ideal oper gigi
- Tombol sentuh khusus pengguna HP: Gas, Rem, Belok Kiri/Kanan, Gigi Naik (+), Gigi Turun (-), dan toggle Auto/Manual
- Untuk pengguna PC: W/S gas-rem, A/D belok, E/Q oper gigi naik/turun
```

---

## Tahap 4 — Arena Balap Drag 201m & 402m (`roblox_agent.py`)

```text
Buatkan sistem balap drag 1v1 maupun solo time-attack untuk lintasan 201m dan 402m:
- Zona staging (garis start) untuk 2 jalur (Lane 1 & Lane 2)
- Kontrol lampu start "Christmas Tree" (Pre-stage -> Stage -> 3 lampu kuning -> Hijau GO)
- Deteksi Jump Start / False Start (lampu merah menyala & penalti/diskualifikasi jika motor melewati garis sebelum hijau)
- Hitung Reaction Time, waktu tempuh (ET), dan Top Speed di garis finis (wajib divalidasi di Server agar anti-cheat)
- Tampilkan pop-up hasil balapan & hadiah uang, lalu simpan Personal Best di Leaderboard
```

---

## Tahap 5 — Bengkel Upgrade, Garasi & Save Data (`roblox_agent.py`)

```text
Buatkan sistem Bengkel (Modifikasi & Upgrade), Garasi, dan penyimpanan DataStoreService:
- Upgrade performa bertingkat (Level 1–5): Mesin/Bore-Up, ECU (naikkan max RPM), Knalpot, Rasio Gir, dan Ban (grip launch)
- Modifikasi tampilan: ganti warna Frame_Body dan tukar model Exhaust_Pipe dari ReplicatedStorage
- Sistem Garasi: beli motor baru, pilih motor aktif, spawn motor di dekat pemain dengan cooldown anti-spam
- Semua pembelian, uang, daftar motor, dan level upgrade divalidasi di Server dan disimpan aman pakai DataStoreService (pcall + BindToClose)
```

---

## Checklist Singkat: Import Motor Blender ke Roblox Studio

1. Di **Roblox Studio**, klik menu **Avatar / Home > Import 3D** lalu pilih file `roblox_assets/exports/<nama_motor>.fbx`.
2. Pastikan opsi **Import as Single Mesh** **TIDAK** dicentang, supaya `Wheel_Front`, `Wheel_Rear`, `FrontFork_Handlebar`, `Frame_Body`, dan `Exhaust_Pipe` masuk sebagai `MeshPart` terpisah.
3. Centang **Anchored = false** nanti setelah semua *WeldConstraint* (untuk part diam seperti `Engine_Block` & `Exhaust_Pipe` ke `Frame_Body`) dan *HingeConstraint* (untuk `Wheel_Front`, `Wheel_Rear`, & `FrontFork_Handlebar`) terpasang.
4. Tambahkan **VehicleSeat** di posisi jok dan hubungkan ke `Frame_Body` pakai `WeldConstraint`.
5. Jalankan skrip dari `roblox_project/` sesuai panduan di `docs/`.
