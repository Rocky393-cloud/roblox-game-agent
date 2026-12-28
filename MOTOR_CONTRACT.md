# Kontrak Bersama Motor Modular — Blender ↔ Roblox Studio

Dokumen ini menjadi **standar wajib** untuk `blender_agent.py` (pembuat aset 3D) dan `roblox_agent.py` (penulis skrip fisika/modifikasi Luau) agar setiap motor buatan Blender **selalu langsung klop** saat dirakit di Roblox Studio.

---

## 1. Sistem Koordinat, Skala & Orientasi

| Properti | Standar di Blender | Standar di Roblox Studio (setelah Import FBX) |
| :--- | :--- | :--- |
| **Skala** | `1 meter` = `~3.57 stud` (`1 stud ≈ 0.28 m`) | Pertahankan skala `Import 3D` (cek tinggi jok ~`2.6–3.0 stud`) |
| **Arah Depan Motor** | **`-Y`** (depan motor menghadap ke `-Y`) | **`-Z`** (`Forward` / `LookVector`) — otomatis saat FBX export `axis_forward='-Z', axis_up='Y'` |
| **Sumbu Atas** | **`+Z`** | **`+Y`** |
| **Sisi Kanan / Kiri (Pengendara)** | Kanan: **`-X`**, Kiri: **`+X`** (knalpot biasanya di kanan `-X`) | Kanan: **`+X`**, Kiri: **`-X`** (otomatis dipetakan saat FBX export `axis_forward='-Z', axis_up='Y'`) |
| **Tinggi Tanah (Lantai)** | Titik terbawah `Wheel_Front` & `Wheel_Rear` tepat di **`Z = 0.0`** | Bagian bawah kedua ban tepat menempel permukaan lintasan |

### Dimensi Referensi (Proporsional Avatar Roblox R15, tinggi ±1.54 m / ~5.5 stud)

| Jenis Motor | Panjang Total | Wheelbase (Jarak As Roda) | Diameter Ban | Tinggi Jok | Lebar Stang |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Motor Drag Bebek / Ayam Jago** | ~1.95 m (~7.0 stud) | ~1.30 m (~4.6 stud) | ~0.60 m (depan & belakang) | ~0.78 m (~2.8 stud) | ~0.64 m |
| **Motor Matic Drag / Bore-Up** | ~1.84 m (~6.6 stud) | ~1.28 m (~4.6 stud) | ~0.50 m (ring 14/drag) | ~0.75 m (~2.7 stud) | ~0.66 m |
| **Motor Sport 2-Tak / 250cc Drag** | ~2.05 m (~7.3 stud) | ~1.40 m (~5.0 stud) | ~0.60–0.62 m | ~0.80 m (~2.9 stud) | ~0.66 m |

---

## 2. Daftar Part Wajib (Modular `MeshPart`)

Saat meng-export `.fbx`, **jangan gabungkan menjadi 1 mesh tunggal**. Setiap objek di bawah menjadi 1 `MeshPart` di dalam `Model` motor di Roblox Studio:

| Nama Part | Isi Geometri | Lokasi Origin / Pivot Wajib | Sifat Fisika / Constraint di Roblox |
| :--- | :--- | :--- | :--- |
| `Frame_Body` | Rangka utama, bodi/fairing, tangki/dek kaki, jok drag, lampu rem/belakang terpasang | `(0, 0, 0)` di lantai tengah (atau referensi utama rangka) | **PrimaryPart** referensi + di-weld ke `VehicleSeat` & `Engine_Block` |
| `FrontFork_Handlebar` | Garpu depan/shock, segitiga atas-bawah, spakbor depan, plat nomor/batok lampu, stang & handgrip | **Tepat di sumbu poros kemudi (*steering stem*)** | `HingeConstraint` (axis kemudi) ke `Frame_Body` agar bisa belok kiri/kanan |
| `Wheel_Front` | Ban & velg depan (termasuk jari-jari/palang & piringan cakram) | **Tepat di pusat as roda depan** `(0, y_front, r_front)` | `HingeConstraint` (sumbu putar X lokal) ke `FrontFork_Handlebar` |
| `Wheel_Rear` | Ban & velg belakang (termasuk jari-jari/palang, tromol/cakram, gear/sprocket) | **Tepat di pusat as roda belakang** `(0, y_rear, r_rear)` | `HingeConstraint` (sumbu putar X lokal) ke `Swingarm_Rear` |
| `Swingarm_Rear` | Lengan ayun belakang, shock belakang tabung (atau rumah CVT untuk matic) | **Tepat di poros engsel rangka** | `WeldConstraint` (rigid) atau `HingeConstraint` + `SpringConstraint` (suspensi) ke `Frame_Body` |
| `Engine_Block` | Blok mesin, silinder, radiator/karburator/filter (atau crankcase + cover CVT untuk matic) | Tengah dudukan mesin | `WeldConstraint` ke `Frame_Body` |
| `Exhaust_Pipe` | Leher pipa + tabung silencer knalpot racing + moncong ujung | **Tepat di pangkal lubang baut silinder / header flange** | `WeldConstraint` ke `Frame_Body` (mudah di-*swap* di Bengkel!) |

> **Penting untuk `Swap Knalpot` di Bengkel:** Semua model knalpot tambahan (`exports/exhaust_*.fbx`) **wajib** menaruh origin `(0,0,0)` di pangkal lubang baut header agar langsung menempel pas tanpa geser posisi.

### Batas Polygon (Mobile-Friendly)
- Batas keras Roblox: **≤ 10.000 triangles per `MeshPart`**.
- Target ideal proyek ini: **3.000 – 9.000 triangles total per motor** agar ringan saat banyak pemain kumpul di garis start drag.

---

## 3. Nama `Attachment` Wajib / Opsional di Roblox Studio

Setiap skrip `starter_*.py` juga menghasilkan file `roblox_assets/exports/<nama>_meta.json` yang mencatat koordinat akurat semua titik berikut (dalam satuan meter Blender & konversi perkiraan stud Roblox):

| Nama Attachment | Dipasang di Part | Fungsi |
| :--- | :--- | :--- |
| `SeatPoint` | `Frame_Body` | Posisi referensi `VehicleSeat` di jok drag |
| `ExhaustTip` | `Exhaust_Pipe` | Posisi `ParticleEmitter` asap & api *backfire* saat oper gigi |
| `HeadlightPos` | `FrontFork_Handlebar` | Posisi `SpotLight` / efek lampu depan |
| `TaillightPos` | `Frame_Body` | Posisi lampu rem / *Neon* belakang |
| `GripLeft` / `GripRight` | `FrontFork_Handlebar` | Posisi tangan karakter R15 (panduan animasi stang) |
| `SteeringPivot` | `Frame_Body` | Titik pasang `HingeConstraint` kemudi |
| `SwingarmPivot` | `Frame_Body` | Titik pasang engsel `Swingarm_Rear` |
| `FrontAxle` / `RearAxle` | `FrontFork_Handlebar` / `Swingarm_Rear` | Titik pasang `HingeConstraint` putaran roda |

---

## 4. Struktur Hierarchy Model Motor di Roblox Studio

```text
ReplicatedStorage/
└── Bikes/
    └── MotorDragBebek/          (Model, PrimaryPart = Frame_Body)
        ├── VehicleSeat          (WeldConstraint -> Frame_Body, Disabled saat dipajang)
        ├── Frame_Body           (MeshPart, CanCollide = true, Massless = false)
        │   ├── SeatPoint        (Attachment)
        │   ├── SteeringPivot    (Attachment)
        │   ├── SwingarmPivot    (Attachment)
        │   └── TaillightPos     (Attachment)
        ├── FrontFork_Handlebar  (MeshPart, HingeConstraint -> Frame_Body.SteeringPivot)
        │   ├── FrontAxle        (Attachment)
        │   ├── HeadlightPos     (Attachment)
        │   ├── GripLeft         (Attachment)
        │   └── GripRight        (Attachment)
        ├── Wheel_Front          (MeshPart, HingeConstraint -> FrontFork_Handlebar.FrontAxle)
        ├── Swingarm_Rear        (MeshPart, WeldConstraint atau Hinge+Spring -> Frame_Body)
        │   └── RearAxle         (Attachment)
        ├── Wheel_Rear           (MeshPart, HingeConstraint -> Swingarm_Rear.RearAxle)
        ├── Engine_Block         (MeshPart, WeldConstraint -> Frame_Body)
        └── Exhaust_Pipe         (MeshPart, WeldConstraint -> Frame_Body)
            └── ExhaustTip       (Attachment + ParticleEmitter Backfire & Smoke)
```

---

## 5. Checklist Import Cepat ke Roblox Studio

1. Buka **Roblox Studio** → **Avatar / Home → Import 3D**.
2. Pilih `roblox_assets/exports/<nama_motor>.fbx`.
3. **Pastikan `Import as Single Mesh` TIDAK dicentang**, agar 7 part di atas tetap terpisah.
4. Setelah masuk, atur `CollisionFidelity` pada `Wheel_Front` & `Wheel_Rear` ke `Hull` atau `Box`/`Cylinder` halus (atau gunakan part silinder transparan sebagai *wheel collider* fisika jika ingin laju super mulus!).
5. Pasang `VehicleSeat`, `WeldConstraint`, dan `HingeConstraint` sesuai struktur di atas, lalu sinkronkan skrip Luau dari `roblox_project/` menggunakan **Rojo** (`default.project.json`).
