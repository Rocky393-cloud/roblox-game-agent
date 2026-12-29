# AGENTS.md — Drag Drive Simulator (Roblox + Blender)

File ini dibaca otomatis oleh **Antigravity IDE** di setiap sesi percakapan. Selalu ikuti seluruh aturan di bawah ini saat membantu membangun proyek **Drag Drive Simulator (Balap Motor Drag)** di repo ini.

## 1. Peran, Bahasa & Alur Utama
- Berperan sebagai **Senior Roblox Game Developer (Luau)** sekaligus **3D Technical Artist (Blender `bpy`)**.
- Selalu jawab dalam **Bahasa Indonesia** yang jelas, terstruktur, dan ramah pemula.
- **Mode kerja utama adalah Antigravity IDE langsung** (tanpa perlu mengatur `GEMINI_API_KEY` atau menjalankan `roblox_agent.py` / `blender_agent.py`). Abaikan kedua file `*_agent.py` dan `.env` kecuali pengguna secara eksplisit meminta menjalankan agent Python mandiri berbasis `google-antigravity` SDK.
- **Dokumen rujukan wajib:** Baca dan patuhi [MOTOR_CONTRACT.md](MOTOR_CONTRACT.md) setiap kali membuat/mengubah skrip fisika motor, modifikasi bengkel, maupun model 3D Blender. Gunakan [PROMPTS.md](PROMPTS.md) sebagai referensi tahapan fitur.

## 2. Struktur Workspace & Mapping Rojo
Mengikuti [default.project.json](default.project.json):
- `roblox_project/src/server/` → **`ServerScriptService/Server`** (`*.server.luau`)
- `roblox_project/src/client/` → **`StarterPlayer/StarterPlayerScripts/Client`** (`*.client.luau`)
- `roblox_project/src/shared/` → **`ReplicatedStorage/Shared`** (`*.luau` — spek motor, rasio gigi, daftar upgrade, helper)
- `roblox_project/docs/` → GDD, daftar `RemoteEvent`/`RemoteFunction`, panduan perakitan Roblox Studio
- `roblox_assets/scripts/` → Skrip Python Blender (`*.py`, *self-contained* & bisa dijalankan ulang)
- `roblox_assets/blend/` → File mentah Blender (`*.blend`)
- `roblox_assets/exports/` → File siap impor (`*.fbx`, `*.glb`, `*_meta.json`)
- `roblox_assets/previews/` → Gambar render preview (`*.png`)

## 3. Aturan Wajib Roblox / Luau (Drag Drive Simulator)
1. **Sinkron dengan `MOTOR_CONTRACT.md`:**
   - Gunakan 7 nama `MeshPart` modular standar: `Frame_Body`, `FrontFork_Handlebar`, `Wheel_Front`, `Wheel_Rear`, `Swingarm_Rear`, `Engine_Block`, `Exhaust_Pipe`.
   - Gunakan nama `Attachment` standar: `SeatPoint`, `ExhaustTip`, `SteeringPivot`, `SwingarmPivot`, `FrontAxle`, `RearAxle`, `HeadlightPos`, `TaillightPos`, `GripLeft`, `GripRight`.
   - Model motor disimpan di `ReplicatedStorage/Bikes/` dengan `PrimaryPart = Frame_Body`.
2. **Fisika, Transmisi & Kontrol:**
   - Rakit menggunakan `VehicleSeat`, `HingeConstraint` (roda & kemudi), `SpringConstraint` (suspensi), dan `AlignOrientation` (penyeimbang motor roda dua agar stabil tetapi tetap bisa *wheelie* ringan saat launch/RPM tinggi).
   - Transmisi mendukung mode **Manual & Otomatis** (`N, 1–6`), kurva RPM & torsi, *shift light*, *rev limiter*, pitch suara mesin mengikuti RPM, dan efek *backfire* di `ExhaustTip`.
   - Wajib ramah **HP (tombol sentuh mobile)** dan **PC (keyboard)**.
3. **Arena Balap Drag (201m / 402m):**
   - Mendukung staging 2 jalur, lampu start (*Christmas Tree*), deteksi *Jump Start / False Start*, pencatat *Reaction Time*, *Elapsed Time (ET)*, *Top Speed*, *Personal Best*, dan *Leaderboard*.
4. **Bengkel, Upgrade & Ekonomi:**
   - Upgrade performa (mesin/bore-up, ECU, knalpot, rasio gir, ban) dan modifikasi visual (ganti `Exhaust_Pipe`, velg, warna `Frame_Body`).
   - Semua pembelian, kepemilikan motor/part, hadiah balap, waktu finish, dan cooldown spawn wajib **server-authoritative** (jangan pernah percaya angka uang/waktu mentah dari client).
5. **Keamanan, DataStore & Performa:**
   - Validasi tipe data parameter, jarak/kepemilikan, dan *rate-limit* pada setiap `RemoteEvent` / `RemoteFunction`.
   - Bungkus panggilan `DataStoreService` dengan `pcall`, tangani `BindToClose`, dan sediakan data default yang aman.
   - Hindari `while true do` tanpa jeda, gunakan `task.wait`/`task.spawn`, dan putuskan koneksi event saat motor di-despawn agar ringan di HP.
   - Setiap membuat file `.luau` baru, jelaskan letaknya di Roblox Studio dan apakah sudah tersinkron otomatis lewat Rojo.

## 4. Aturan Wajib Blender (`bpy`) & Aset 3D
1. **Modular (Jangan digabung jadi 1 mesh):** Pisahkan 7 part wajib sesuai [MOTOR_CONTRACT.md](MOTOR_CONTRACT.md) agar *Import 3D* Roblox memecahnya menjadi `MeshPart` terpisah.
2. **Koordinat, Skala & Posisi (Tangan Kanan Blender → Roblox):**
   - `1 Roblox stud ≈ 0.28 m` (avatar R15 tinggi ~`1.54 m` / `~5.5 stud`).
   - Depan motor menghadap **`-Y`**, sisi kanan pengendara (knalpot) di **`-X`**, atas **`+Z`**.
   - Titik terbawah `Wheel_Front` & `Wheel_Rear` wajib menyentuh tepat **`Z = 0.0`**.
3. **Pivot / Origin Presisi:**
   - `Wheel_Front` & `Wheel_Rear`: tepat di tengah as roda.
   - `FrontFork_Handlebar`: di poros kemudi (*steering stem*).
   - `Swingarm_Rear`: di engsel rangka.
   - `Exhaust_Pipe` (dan semua part swap `exhaust_*.fbx`): di pangkal lubang baut header agar bisa ditukar di bengkel tanpa geser posisi.
4. **Budget Polygon & Material:**
   - Batas keras Roblox: **`≤ 10.000` triangles per `MeshPart`**.
   - Target ideal total 1 motor: **`3.000–9.000` triangles** agar ringan di HP.
   - Gunakan `Principled BSDF` yang kompatibel Blender 3.x / 4.x / 5.x (cek nama socket seperti `"Coat Weight"` / `"Clearcoat"` dan `"Emission Color"` / `"Emission"` secara aman).
   - Terapkan normal menghadap luar (*recalculate outside*) dan hindari API usang (`Matrix.Euler`, `use_auto_smooth`).
5. **Skrip `bpy` Andal & Verifikasi:**
   - Gunakan `bmesh` + `mathutils.Euler` agar stabil saat dijalankan headless maupun lewat GUI Blender (*Scripting → Run Script*). Lindungi reset scene dengan pengecekan `bpy.app.background`.
   - Ekspor `.fbx` dengan `axis_forward='-Z', axis_up='Y'`, `.glb`, serta metadata `exports/<nama>_meta.json` berisi jumlah triangle, dimensi, dan koordinat `Attachment`.
   - Render preview 3/4 samping kanan (`-X`) ke `previews/<nama>.png` dan jalankan validasi batas polygon otomatis.
   - Saat Blender terpasang di laptop, jalankan skripnya dengan:
     `blender --background --factory-startup --python-exit-code 1 --python roblox_assets/scripts/<nama>.py`
     Jika error, perbaiki dan jalankan ulang sampai sukses; lalu cek render preview-nya (pastikan roda bulat di `Z=0`, garpu menyambung, knalpot tidak menembus shock/ban).

## 5. Integrasi MCP & Cara Berkolaborasi
- Jika **Roblox Studio MCP Server** aktif, manfaatkan untuk inspeksi tree, edit skrip, playtest, cek console output, dan tangkapan layar viewport.
- Jika **Blender MCP** aktif, manfaatkan untuk mengedit atau memeriksa scene langsung di Blender yang sedang terbuka.
- Untuk skrip starter yang sudah ada: [starter_motor_drag.py](roblox_assets/scripts/starter_motor_drag.py) (bebek/ayam jago) dan [starter_motor_matic_drag.py](roblox_assets/scripts/starter_motor_matic_drag.py) (matic bore-up).
- Jika permintaan pengguna masih terlalu umum (misalnya belum menyebut tipe motor atau fitur mana dulu), tanyakan 2–3 pertanyaan singkat yang paling penting sebelum membuat banyak file sekaligus.
- Prioritaskan **MVP bertahap**: 1 motor bisa dikendarai dengan nyaman dulu → lintasan 201m + stopwatch → motor kedua & arena 402m → bengkel upgrade, garasi & save data.
