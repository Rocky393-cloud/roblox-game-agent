# Roblox Game & Blender Asset Agents (Google Antigravity SDK)

Paket dua AI agent berbahasa Indonesia berbasis **Google Antigravity Python SDK** (`google-antigravity`) untuk membantu pembuatan game Roblox dari sisi kode maupun aset 3D:

1. **`roblox_agent.py`** — Merancang game & menulis skrip **Luau** siap pakai (struktur ramah Roblox Studio / Rojo).
2. **`blender_agent.py`** — Membuat aset 3D di **Blender** (skala & polygon budget Roblox, export `.fbx`/`.glb`, render preview `.png` untuk dicek langsung oleh agent, plus dukungan opsional Live Blender via MCP).

## Persiapan (Laptop / PC)

1. Buat virtual environment (Python 3.10+) dan install SDK:
   ```bash
   python3 -m venv .venv
   # Linux/macOS:
   source .venv/bin/activate
   # Windows PowerShell:
   # .venv\Scripts\Activate.ps1

   pip install -r requirements.txt
   ```

2. Pasang API Key Gemini dari Google AI Studio:
   ```bash
   # Linux/macOS:
   export GEMINI_API_KEY="api_key_kamu"
   # Windows PowerShell:
   # $env:GEMINI_API_KEY="api_key_kamu"
   ```

---

## 1. Menjalankan Roblox Game Agent (`roblox_agent.py`)

- **Mode ngobrol interaktif:**
  ```bash
  python roblox_agent.py
  ```
- **Mode satu perintah:**
  ```bash
  python roblox_agent.py "Buatkan sistem checkpoint dan leaderboard untuk game Obby"
  ```

Output tersimpan di `roblox_project/` (`src/server/`, `src/client/`, `src/shared/`, `docs/`).

---

## 2. Menjalankan Blender Asset Agent (`blender_agent.py`)

### Mode A: Headless Blender CLI (Default — otomatis jalan di background)
Pastikan **Blender** sudah terpasang. Jika perintah `blender` belum ada di PATH, set lokasinya:
```bash
# Contoh Windows PowerShell:
$env:BLENDER_PATH="C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"

# Contoh macOS:
export BLENDER_PATH="/Applications/Blender.app/Contents/MacOS/Blender"
```

Lalu jalankan:
- **Mode ngobrol interaktif:**
  ```bash
  python blender_agent.py
  ```
- **Mode satu perintah:**
  ```bash
  python blender_agent.py "Buatkan pedang low-poly gaya fantasy untuk Roblox, render preview dan export FBX"
  ```

Agent akan:
1. Menulis skrip Python Blender (`bpy`) di `roblox_assets/scripts/`.
2. Menjalankannya lewat `run_blender_script` (`blender --background --python ...`).
3. Memeriksa hasil render di `roblox_assets/previews/` menggunakan `inspect_preview_image`.
4. Menyimpan file `.blend` di `roblox_assets/blend/` dan file `.fbx`/`.glb` siap impor Roblox Studio di `roblox_assets/exports/`.

### Mode B: Live Blender via MCP (`--mcp`)
Jika ingin agent mengedit scene langsung di jendela Blender yang sedang terbuka:
1. Pasang add-on **MCP for Blender** (`uvx mcp-for-blender install-addon`) lalu aktifkan di Blender (*Edit > Preferences > Add-ons*).
2. Jalankan agent dengan flag `--mcp`:
   ```bash
   python blender_agent.py --mcp
   ```
   *(Opsional: atur `BLENDER_MCP_CMD` dan `BLENDER_MCP_ARGS` jika memakai server MCP Blender lain.)*

> **Tips alternatif tanpa ngoding Python:** Jika memakai **Antigravity App desktop**, kamu juga bisa langsung menginstal plugin resmi **Blender** dari Marketplace (*Plugins > Marketplace > Blender*) untuk mengontrol Blender dari chat Antigravity.
