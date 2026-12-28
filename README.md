# Drag Drive Simulator — Roblox & Blender AI Agents (Google Antigravity SDK)

Paket dua AI agent berbahasa Indonesia berbasis **Google Antigravity Python SDK** (`google-antigravity`) yang sudah disesuaikan khusus untuk membuat game **Drag Drive Simulator (Balap Motor Drag)** di Roblox:

1. **`roblox_agent.py`** — Merancang sistem balap drag 201m/402m, fisika motor, transmisi manual/auto, bengkel upgrade, HUD mobile/PC, & skrip **Luau** (tersinkron ke Roblox Studio via **Rojo** `default.project.json`).
2. **`blender_agent.py`** — Membuat aset **motor 3D modular** di **Blender** (`Frame_Body`, `FrontFork_Handlebar`, `Wheel_Front`, `Wheel_Rear`, `Swingarm_Rear`, `Engine_Block`, `Exhaust_Pipe`) sesuai skala & polygon budget Roblox, lengkap dengan render preview `.png`, export `.fbx`/`.glb`, dan metadata `*_meta.json` (plus opsi Live Blender via `--mcp`).
3. **`MOTOR_CONTRACT.md`** — Kontrak standar bersama Blender ↔ Roblox (nama part, pivot/origin, arah hadap, skala stud, `Attachment`, dan struktur hierarchy di Studio).
4. **`PROMPTS.md`** — Kumpulan prompt siap copy-paste dari Tahap 1 sampai Tahap 5.
5. **Starter Motor 3D Siap Jalan** (di `roblox_assets/scripts/`):
   - **`starter_motor_drag.py`** — Motor drag bebek / ayam jago (biru metalik & hitam doff, velg jari-jari emas, knalpot racing stainless).
   - **`starter_motor_matic_drag.py`** — Motor matic drag / bore-up (merah candy & karbon, velg palang 5 bronze-gold, rumah CVT + shock tabung emas, knalpot brong).

---

## Persiapan di Laptop / PC

1. Buat virtual environment (Python 3.10+) dan install SDK:
   ```bash
   python3 -m venv .venv
   # Linux/macOS:
   source .venv/bin/activate
   # Windows PowerShell:
   # .venv\Scripts\Activate.ps1

   pip install -r requirements.txt
   ```

2. Buat file `.env` (salin dari `.env.example`) lalu isi `GEMINI_API_KEY` dari Google AI Studio (dan opsional `BLENDER_PATH` jika `blender` belum ada di PATH):
   ```bash
   # macOS / Linux:
   cp .env.example .env
   # Windows PowerShell:
   # Copy-Item .env.example .env
   ```
   Kedua agent (`roblox_agent.py` & `blender_agent.py`) otomatis membaca file `.env` saat dijalankan. File `.env` sudah masuk `.gitignore`, jadi API key kamu aman tidak ikut ter-upload ke GitHub.

---

## 1. Tes Cepat: Generate 2 Motor Starter di Blender

Pastikan **Blender** sudah terpasang di laptop. Kamu bisa menjalankan langsung salah satu atau kedua skrip:

```bash
# Motor Drag Bebek / Ayam Jago
blender --background --factory-startup --python-exit-code 1 --python roblox_assets/scripts/starter_motor_drag.py

# Motor Matic Drag / Bore-Up
blender --background --factory-startup --python-exit-code 1 --python roblox_assets/scripts/starter_motor_matic_drag.py
```

*(Atau lewat GUI Blender: buka tab **Scripting → Open**, pilih skripnya, lalu klik **Run Script**.)*

Hasilnya otomatis tersimpan di:
- `roblox_assets/blend/` — File `.blend` (bisa langsung dibuka & dipoles lagi)
- `roblox_assets/exports/` — File `.fbx`, `.glb`, dan `*_meta.json` (koordinat `Attachment` & triangle count)
- `roblox_assets/previews/` — Render preview `.png` 3/4 samping kanan

---

## 2. Menjalankan Roblox Game Agent (`roblox_agent.py`)

- **Mode ngobrol interaktif:**
  ```bash
  python roblox_agent.py
  ```
- **Mode satu perintah:**
  ```bash
  python roblox_agent.py "Buatkan sistem gigi manual 1-6 dan RPM motor drag sesuai MOTOR_CONTRACT.md"
  ```

### Sinkronisasi Otomatis ke Roblox Studio dengan Rojo
Project ini sudah dilengkapi **`default.project.json`**:
- `roblox_project/src/server/` → `ServerScriptService/Server`
- `roblox_project/src/client/` → `StarterPlayer/StarterPlayerScripts/Client`
- `roblox_project/src/shared/` → `ReplicatedStorage/Shared`

Jalankan `rojo serve` di folder root repo, lalu sambungkan lewat plugin **Rojo** di Roblox Studio.

---

## 3. Menjalankan Blender Asset Agent (`blender_agent.py`)

### Mode A: Headless Blender CLI (Default)
```bash
python blender_agent.py
```
Agent akan menulis skrip `bpy`, menjalankannya di Blender background, memeriksa preview `.png`, lalu export ke `roblox_assets/exports/`.

### Mode B: Live Blender via MCP (`--mcp`)
1. Pasang add-on **MCP for Blender** (`uvx mcp-for-blender install-addon`) lalu aktifkan di Blender (*Edit → Preferences → Add-ons*).
2. Jalankan:
   ```bash
   python blender_agent.py --mcp
   ```

---

## Tips MCP Tambahan di Laptop
- **Roblox Studio MCP Server (Resmi):** Aktifkan di Roblox Studio melalui **Assistant → `...` → Manage MCP Servers → Enable Studio as MCP server**, lalu gunakan *Quick Connect* untuk **Antigravity**.
- **Plugin `Blender` (Antigravity Marketplace):** Memakai *Blender Lab MCP* (untuk **Blender 5.1+**) bila memakai Antigravity App desktop.
- Lihat checklist lengkap import motor modular ke Roblox Studio di **`MOTOR_CONTRACT.md`** dan kumpulan prompt siap pakai di **`PROMPTS.md`**.
