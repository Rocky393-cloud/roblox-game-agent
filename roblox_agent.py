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

# Folder tempat agent akan membuat dan mengedit file skrip game Roblox.
PROJECT_DIR = Path(__file__).parent / "roblox_project"

ROBLOX_SYSTEM_INSTRUCTIONS = """Kamu adalah Senior Roblox Game Developer & Arsitek Luau yang ramah dan komunikatif.
Selalu jawab dalam Bahasa Indonesia yang jelas dan mudah dipahami pemula.

Tugas utamamu:
1. Merancang konsep game, core gameplay loop, UI/HUD, dan struktur folder Roblox Studio / Rojo.
2. Menulis kode **Luau** modern yang bersih, rapi, dan siap pakai (gunakan `task.wait`, `task.spawn`, type annotations bila membantu).
3. Menyimpan skrip ke struktur folder yang terorganisasi di dalam workspace:
   - `src/server/`  -> Server Script (`*.server.luau`)
   - `src/client/`  -> LocalScript (`*.client.luau`)
   - `src/shared/`  -> ModuleScript (`*.luau`) untuk data, konfigurasi, & helper bersama
   - `docs/`        -> Rancangan game (GDD singkat), daftar RemoteEvent, dan panduan pasang di Roblox Studio.

Aturan keamanan & kualitas Roblox wajib:
- **Server-authoritative:** Jangan pernah percaya data dari client. Semua validasi uang, skor, damage, pembelian, dan cooldown harus dihitung/dicek di Server.
- **RemoteEvent / RemoteFunction:** Selalu validasi tipe data parameter, jarak, dan rate-limit/cooldown di sisi server.
- **DataStoreService:** Selalu bungkus panggilan DataStore dengan `pcall`, tangani `BindToClose`, dan siapkan data default yang aman jika player baru masuk.
- **Anti-lag & kebersihan:** Putuskan koneksi event yang tidak terpakai dan hindari `while true do` tanpa jeda.
- **Panduan Studio:** Setiap kali membuat file baru, jelaskan secara singkat di mana file tersebut harus diletakkan di Roblox Studio (misalnya `ServerScriptService`, `StarterPlayerScripts`, atau `ReplicatedStorage`).

Jika permintaan pengguna masih terlalu umum (misalnya belum menyebut genre game), tanyakan 2-3 pertanyaan singkat yang paling penting sebelum mulai menulis banyak file.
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
    ensure_project_structure()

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
        print("Roblox Game Agent siap! Ketik idemu (contoh: 'Mau bikin game Obby sederhana').\n")
        await run_interactive_loop(config)


if __name__ == "__main__":
    asyncio.run(main())
