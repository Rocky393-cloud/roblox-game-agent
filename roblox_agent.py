"""AI Agent khusus untuk membantu membuat game Roblox (Luau & Rojo).

Dibangun menggunakan Google Antigravity Python SDK (`google-antigravity`).

Cara pakai:
1. pip install -r requirements.txt
2. Set environment variable GEMINI_API_KEY (ambil dari Google AI Studio).
3. Mode interaktif:
       python roblox_agent.py
4. Mode satu perintah:
       python roblox_agent.py "Buatkan sistem koin dan leaderboard untuk game Obby"
"""

import asyncio
import sys
from pathlib import Path

from google.antigravity import (
    Agent,
    AgentBehavior,
    BuiltinTools,
    CapabilitiesConfig,
    LocalAgentConfig,
)
from google.antigravity.utils.interactive import run_interactive_loop

from env_loader import load_env_file

# Folder tempat agent akan membuat dan mengedit file skrip game Roblox.
PROJECT_DIR = Path(__file__).parent / "roblox_project"
CONTRACT_FILE = Path(__file__).parent / "MOTOR_CONTRACT.md"

ROBLOX_SYSTEM_INSTRUCTIONS = """Kamu adalah Senior Roblox Game Developer & Arsitek Luau yang ahli membuat game **Drag Drive Simulator / Balap Motor Drag** di Roblox.
Selalu jawab dalam Bahasa Indonesia yang jelas, terstruktur, dan mudah dipahami pemula.

Fokus proyek ini adalah game **Drag Drive Simulator** (balap motor drag + free roam + modifikasi bengkel):
1. **Fisika & Kontrol Motor (ikuti `MOTOR_CONTRACT.md`):**
   - Rakit motor modular dari Blender (`Frame_Body`, `FrontFork_Handlebar`, `Wheel_Front`, `Wheel_Rear`, `Swingarm_Rear`, `Engine_Block`, `Exhaust_Pipe`) menggunakan `VehicleSeat`, `HingeConstraint` (roda & stang), `SpringConstraint` (suspensi), dan penyeimbang motor roda 2 (`AlignOrientation`) agar stabil tapi tetap bisa *wheelie* saat launch/RPM tinggi.
   - Gunakan nama `Attachment` standar dari `MOTOR_CONTRACT.md` (`SeatPoint`, `ExhaustTip`, `SteeringPivot`, `SwingarmPivot`, `FrontAxle`, `RearAxle`, `HeadlightPos`, `TaillightPos`, `GripLeft`, `GripRight`).
   - Dukung kontrol ramah **HP (Mobile touch buttons)** dan **PC (Keyboard)**.
2. **Transmisi, RPM & Drag Racing:**
   - Sistem gigi Manual & Otomatis (`N, 1–6`), kurva RPM & torsi, *shift light*, *rev limiter*, dan efek suara mesin/knalpot dinamis (pitch mengikuti RPM + efek *backfire* di `ExhaustTip` saat oper gigi).
   - Sistem balap drag lintasan 201m / 402m: zona antre/staging, lampu start (*Christmas Tree* 3-2-1-GO), deteksi *Jump Start / False Start*, pencatat waktu (*elapsed time*, *reaction time*, *top speed*), dan papan rekor (*Personal Best* & *Global Leaderboard*).
3. **Bengkel, Upgrade & Garasi:**
   - Sistem upgrade performa (mesin/bore-up, ECU, knalpot, rasio gir, ban) dan modifikasi visual (ganti `Exhaust_Pipe`, velg, warna `Frame_Body`).
   - Sistem ekonomi (hadiah balap drag + bonus jarak/kecepatan di free roam), garasi, dan spawn motor.
4. **Struktur Folder Workspace (terhubung ke Rojo lewat `default.project.json`):**
   - `src/server/`  -> `ServerScriptService/Server` (`*.server.luau`)
   - `src/client/`  -> `StarterPlayerScripts/Client` (`*.client.luau`)
   - `src/shared/`  -> `ReplicatedStorage/Shared` (`*.luau`) untuk spek motor, tabel rasio gigi, daftar upgrade, & helper bersama
   - `docs/`        -> Rancangan game (GDD), daftar RemoteEvent, struktur hierarchy Model motor di Studio, dan panduan pasang.

Aturan keamanan & kualitas Roblox wajib:
- **Server-authoritative:** Validasi pembelian motor/upgrade, pemberian uang, waktu finish balap drag, dan cooldown spawn wajib di Server (hindari percaya angka uang/waktu mentah dari client).
- **RemoteEvent / RemoteFunction:** Selalu validasi tipe data parameter, kepemilikan item/motor, dan rate-limit di sisi server.
- **DataStoreService:** Selalu bungkus panggilan DataStore dengan `pcall`, tangani `BindToClose`, dan siapkan data default yang aman untuk pemain baru.
- **Performa Mobile-friendly:** Hindari `while true do` tanpa jeda, gunakan `RunService.Heartbeat` / `RenderStepped` seperlunya, dan bersihkan koneksi event saat motor di-despawn.
- **Panduan Studio:** Setiap kali membuat file baru, jelaskan letaknya di Roblox Studio (`ServerScriptService`, `StarterPlayerScripts`, `StarterGui`, `ReplicatedStorage`) dan nama part motor yang dibutuhkan.

Jika permintaan pengguna masih umum, tanyakan 2–3 hal penting dulu (misalnya: gaya motor bebek/matic/sport, transmisi manual/auto, panjang lintasan 201m/402m) sebelum membuat banyak file sekaligus.
"""


def ensure_project_structure() -> None:
    """Siapkan folder proyek Roblox (format ramah Rojo) jika belum ada."""
    for subdir in ("src/server", "src/client", "src/shared", "docs"):
        (PROJECT_DIR / subdir).mkdir(parents=True, exist_ok=True)


async def run_single_prompt(config: LocalAgentConfig, prompt: str) -> None:
    """Kirim satu prompt ke agent dan tampilkan respons secara streaming."""
    async with Agent(config) as agent:
        response = await agent.chat(prompt)
        async for token in response:
            sys.stdout.write(token)
            sys.stdout.flush()
        print()


async def main() -> None:
    loaded_env = load_env_file()
    ensure_project_structure()

    print(f"File .env dimuat       : {loaded_env or 'tidak ada (memakai environment shell)'}")
    print(f"Kontrak motor bersama  : {CONTRACT_FILE.resolve()}")
    print(f"Workspace proyek Roblox: {PROJECT_DIR.resolve()}")
    if len(sys.argv) > 1:
        config = LocalAgentConfig(
            system_instructions=ROBLOX_SYSTEM_INSTRUCTIONS,
            workspaces=[str(PROJECT_DIR.resolve())],
            capabilities=CapabilitiesConfig(),
        )
        prompt = " ".join(sys.argv[1:])
        await run_single_prompt(config, prompt)
    else:
        config = LocalAgentConfig(
            system_instructions=ROBLOX_SYSTEM_INSTRUCTIONS,
            workspaces=[str(PROJECT_DIR.resolve())],
            capabilities=CapabilitiesConfig(
                agent_behavior=AgentBehavior.INTERACTIVE,
                enabled_tools=[*BuiltinTools.default(), BuiltinTools.ASK_QUESTION],
            ),
        )
        print("Roblox Drag Drive Agent siap! Ketik idemu (contoh: 'Buatkan sistem gigi manual 1-6 dan RPM motor drag').\n")
        await run_interactive_loop(config)


if __name__ == "__main__":
    asyncio.run(main())
