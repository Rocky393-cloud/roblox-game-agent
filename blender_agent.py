"""AI Agent khusus Blender untuk membuat aset 3D game (dioptimalkan untuk Roblox).

Dibangun menggunakan Google Antigravity Python SDK (`google-antigravity`).

Mendukung 2 mode kerja:
1. Mode Headless / Script `bpy` (default):
   Agent menulis skrip Python Blender (`bpy`), menjalankannya lewat Blender CLI
   (`blender --background --python ...`), merender preview PNG, memeriksa hasil
   visualnya sendiri, lalu mengekspor aset `.fbx` / `.glb` siap impor ke Roblox Studio.
2. Mode Live Blender via MCP (`--mcp`):
   Terhubung langsung ke Blender yang sedang terbuka lewat MCP server
   (default: `uvx mcp-for-blender`, bisa diganti lewat env `BLENDER_MCP_CMD` & `BLENDER_MCP_ARGS`).

Cara pakai:
1. pip install -r requirements.txt
2. Set environment variable GEMINI_API_KEY (dan opsional BLENDER_PATH jika `blender` belum ada di PATH).
3. Mode interaktif (default):
       python blender_agent.py
4. Mode satu perintah:
       python blender_agent.py "Buatkan pedang low-poly gaya fantasy untuk Roblox, export ke FBX"
5. Mode Live MCP (Blender sedang terbuka dengan add-on MCP aktif):
       python blender_agent.py --mcp
"""

from __future__ import annotations

import argparse
import asyncio
import os
import platform
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from google.antigravity import (
    Agent,
    AgentBehavior,
    BuiltinTools,
    CapabilitiesConfig,
    Image,
    LocalAgentConfig,
    types,
)
from google.antigravity.utils.interactive import run_interactive_loop

from env_loader import load_env_file

# Folder kerja tempat semua skrip, file .blend, hasil export, dan preview disimpan.
ASSETS_DIR = Path(__file__).parent / "roblox_assets"
CONTRACT_FILE = Path(__file__).parent / "MOTOR_CONTRACT.md"

BLENDER_SYSTEM_INSTRUCTIONS = """Kamu adalah Senior 3D Vehicle Artist & Blender Python (`bpy`) Developer khusus aset **motor 3D dan arena game Drag Drive Simulator** untuk Roblox Studio.
Selalu jawab dalam Bahasa Indonesia yang jelas, praktis, dan ramah pemula.
Ikuti standar penamaan part, skala, orientasi, pivot, dan `Attachment` pada `MOTOR_CONTRACT.md` agar semua aset 100% klop dengan `roblox_agent.py`.

Struktur folder workspace (`roblox_assets/`):
- `scripts/`  -> Skrip Python Blender (`*.py`) yang bisa dijalankan ulang kapan saja.
- `blend/`    -> File mentah Blender (`*.blend`).
- `exports/`  -> File aset 3D siap impor ke Roblox Studio (`*.fbx`, `*.glb`, dan metadata `*_meta.json`).
- `previews/` -> Gambar render preview (`*.png`) untuk mengecek bentuk, proporsi, & material aset.

Aturan wajib untuk pembuatan **Motor 3D Modular Roblox**:
1. **WAJIB Modular (Jangan digabung jadi 1 mesh tunggal!):**
   Pisahkan motor menjadi objek terpisah dengan penamaan konsisten agar Roblox Studio *Import 3D* otomatis memecahnya jadi `MeshPart` siap animasi & modifikasi:
   - `Frame_Body`          -> Rangka utama, bodi/fairing, tangki, jok.
   - `FrontFork_Handlebar` -> Garpu depan/shock, segitiga, stang, lampu depan/plat nomor (pivot tepat di sumbu poros kemudi / *steering stem* agar bisa belok).
   - `Wheel_Front`         -> Ban & velg depan (**origin/pivot WAJIB tepat di titik tengah as roda** agar berputar sempurna di `HingeConstraint`).
   - `Wheel_Rear`          -> Ban & velg belakang (**origin/pivot WAJIB tepat di titik tengah as roda**).
   - `Swingarm_Rear`       -> Lengan ayun belakang + shock belakang (pivot di poros engsel rangka).
   - `Engine_Block`        -> Blok mesin, silinder, radiator/karburator.
   - `Exhaust_Pipe`        -> Leher & silencer knalpot racing (terpisah agar bisa diganti di bengkel & mudah dipasang emitter asap/api *backfire*).
   - *(Opsional jika diminta)* `Headlight_Lens`, `Taillight_Lens`, `Rim_Front`, `Rim_Rear` agar warna velg & lampu menyala (*Neon*) bisa diatur terpisah di Roblox.
2. **Skala, Orientasi & Posisi:**
   - 1 Roblox stud ≈ 0.28 meter (karakter R15 tinggi ~1.54m / ~5.5 stud).
   - Ukuran motor realistis pas untuk avatar R15: panjang total ~1.85m–2.10m, tinggi jok ~0.75m–0.85m, diameter ban ~0.55m–0.65m (ban cacing/drag bisa lebih ramping), lebar stang ~0.65m–0.75m.
   - Hadapkan depan motor konsisten ke **-Y** (atau jelaskan orientasinya secara eksplisit), sumbu atas **+Z**, dan pastikan **titik terbawah ban depan & belakang menyentuh tepat di `Z = 0`**.
3. **Budget Polygon Roblox:**
   - Setiap objek/`MeshPart` wajib ≤ 10.000 triangles.
   - Target ideal motor stylized/semi-realistis yang ringan di HP: total 1 motor ~3.000–10.000 triangles tersebar di semua part (mis. velg + ban ~600–1.500 tris per roda, body/rangka ~1.000–3.000 tris, mesin & knalpot ~800–2.000 tris).
4. **Geometri Bersih & Material:**
   - Terapkan `Apply Rotation & Scale` pada setiap objek sebelum export, dan lakukan *Recalculate Normals Outside* agar tidak ada sisi tembus pandang di Roblox.
   - Gunakan `Principled BSDF` (set `Base Color`, `Roughness`, `Metallic` secara aman agar kompatibel dengan Blender 4.x dan 5.x) — bedakan material logam/chrome (knalpot, shock, blok mesin), karet matte (ban, handgrip), cat glossy/metallic (body/tangki), dan kaca/emissive (lampu).
   - Buat siluet motor benar-benar dikenali (proporsi drag bike/bebek/matic/sport yang jelas, sudut rake garpu depan pas, jok tipis gaya drag bila diminta) — bukan bentuk kotak kasar.
5. **Aset Pendukung Drag Drive Simulator:**
   - Selain motor & part modifikasi (knalpot racing, velg jari-jari/bintang, stang jepit), kamu juga siap membuat aset map: lampu start (*Christmas Tree*), gapura start/finis 201m/402m, pagar pembatas jalan, bengkel/paddock, dan lampu jalan.
6. **Skrip `bpy` yang Andal:**
   - Selalu mulai dari scene kosong (`bpy.ops.wm.read_factory_settings(use_empty=True)`).
   - Simpan `.blend` ke `blend/<nama>.blend`, export `.fbx` (dan `.glb` bila diminta) ke `exports/<nama>.fbx`, serta render preview 3/4 samping (agar siluet motor terlihat jelas!) ke `previews/<nama>.png` dengan kamera otomatis + lighting 3-titik.
   - Gunakan path relatif terhadap `Path(__file__).resolve().parent.parent` di dalam skrip `bpy`.

Alur kerja otomatis yang harus kamu ikuti (di mode Headless `bpy`):
1. Jika detail motor masih umum, tanyakan 1–2 hal singkat (mis. tipe motor: drag bebek/matic/sport 2-tak, gaya visual: low-poly stylized atau semi-realistis, warna utama) — atau langsung buat versi awal yang bagus jika user minta langsung jadi.
2. Tulis skrip `bpy` ke `scripts/<nama_aset>.py`.
3. Panggil tool `run_blender_script` untuk mengeksekusi skrip di Blender.
   - Jika Blender belum terpasang, beri tahu bahwa skripnya sudah siap di `scripts/` dan jelaskan cara menjalankannya di Blender (*Scripting > Open > Run Script*).
   - Jika ada error, perbaiki skripnya dan jalankan ulang sampai sukses.
4. Panggil `inspect_preview_image` untuk mengecek sendiri gambar render motornya. Pastikan roda bulat & sejajar di tanah (`Z=0`), stang/garpu menyambung rapi ke rangka, knalpot tidak menembus ban, dan proporsinya oke; kalau ada yang aneh, perbaiki dan render ulang.
5. Beri ringkasan hasil: lokasi `.fbx` & `.blend`, daftar nama part modular di dalamnya, total & per-part triangle count, ukuran motor (meter & stud), dan langkah impor ke Roblox Studio (*Import 3D* → pasangkan `VehicleSeat` & `HingeConstraint`).

Jika MCP server Blender aktif (mode `--mcp`), kamu juga bisa langsung membuat, mengedit, dan mengecek motor langsung di viewport Blender yang sedang terbuka.
"""


def ensure_assets_structure() -> None:
    """Siapkan folder aset 3D Blender jika belum ada."""
    for subdir in ("scripts", "blend", "exports", "previews"):
        (ASSETS_DIR / subdir).mkdir(parents=True, exist_ok=True)


def find_blender_executable() -> str | None:
    """Cari binary executable Blender dari env `BLENDER_PATH`, PATH, atau lokasi umum OS."""
    env_path = os.environ.get("BLENDER_PATH")
    if env_path and Path(env_path).is_file():
        return env_path

    from_path = shutil.which("blender")
    if from_path:
        return from_path

    system = platform.system()
    candidates: list[Path] = []
    if system == "Darwin":
        candidates.append(Path("/Applications/Blender.app/Contents/MacOS/Blender"))
    elif system == "Windows":
        program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        blender_root = program_files / "Blender Foundation"
        if blender_root.is_dir():
            for install_dir in sorted(blender_root.glob("Blender*"), reverse=True):
                candidates.append(install_dir / "blender.exe")
    else:
        candidates.extend([
            Path("/usr/bin/blender"),
            Path("/usr/local/bin/blender"),
            Path("/snap/bin/blender"),
        ])

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def _resolve_within_assets(relative_or_abs_path: str) -> Path:
    """Pastikan path yang diminta selalu berada di dalam folder `ASSETS_DIR`."""
    root = ASSETS_DIR.resolve()
    raw = Path(relative_or_abs_path)
    resolved = (raw if raw.is_absolute() else root / raw).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(
            f"Path harus berada di dalam folder aset ({root}), bukan: {relative_or_abs_path}"
        ) from exc
    return resolved


def run_blender_script(script_path: str, timeout_seconds: int = 120) -> dict[str, Any]:
    """Menjalankan skrip Python Blender (`bpy`) secara headless di background.

    Args:
        script_path: Path ke file `.py` di dalam `roblox_assets/scripts/` (relatif atau absolut).
        timeout_seconds: Batas waktu eksekusi Blender dalam detik (default 120, maks 600).
    """
    target = _resolve_within_assets(script_path)
    if not target.is_file() or target.suffix.lower() != ".py":
        return {
            "ok": False,
            "error": f"File skrip Python tidak ditemukan atau bukan .py: {target}",
        }

    blender_bin = find_blender_executable()
    if not blender_bin:
        return {
            "ok": False,
            "blender_found": False,
            "script_path": str(target),
            "error": (
                "Executable Blender tidak ditemukan di PATH maupun lokasi standar. "
                "Install Blender lalu tambahkan ke PATH atau set environment variable BLENDER_PATH."
            ),
        }

    bounded_timeout = max(10, min(int(timeout_seconds), 600))
    cmd = [
        blender_bin,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(target),
    ]

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(ASSETS_DIR.resolve()),
            capture_output=True,
            text=True,
            timeout=bounded_timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "blender_found": True,
            "error": f"Eksekusi Blender melewati batas waktu ({bounded_timeout} detik).",
        }

    return {
        "ok": proc.returncode == 0,
        "blender_found": True,
        "blender_executable": blender_bin,
        "exit_code": proc.returncode,
        "stdout": proc.stdout[-4000:],
        "stderr": proc.stderr[-4000:],
        "assets": list_generated_assets(),
    }


def inspect_preview_image(image_path: str) -> dict[str, Any]:
    """Membaca gambar render preview (`.png`/`.jpg`) agar agent bisa memeriksa hasil 3D secara visual.

    Args:
        image_path: Path ke file gambar di dalam folder `roblox_assets/` (misalnya `previews/sword.png`).
    """
    target = _resolve_within_assets(image_path)
    if not target.is_file():
        return {"ok": False, "error": f"File preview tidak ditemukan: {target}"}
    if target.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        return {"ok": False, "error": "Format gambar preview harus .png, .jpg, .jpeg, atau .webp."}

    preview = Image.from_file(str(target), description=f"Render preview aset Blender: {target.name}")
    return {
        "ok": True,
        "path": str(target),
        "preview": preview,
    }


def list_generated_assets() -> dict[str, list[str]]:
    """Melihat daftar semua skrip, file `.blend`, hasil export `.fbx`/`.glb`, dan preview yang sudah dibuat."""
    root = ASSETS_DIR.resolve()
    result: dict[str, list[str]] = {}
    for folder in ("scripts", "blend", "exports", "previews"):
        dir_path = root / folder
        if dir_path.is_dir():
            result[folder] = sorted(
                str(p.relative_to(root)) for p in dir_path.rglob("*") if p.is_file()
            )
        else:
            result[folder] = []
    return result


def build_blender_mcp_server() -> types.McpStdioServer:
    """Bangun konfigurasi MCP server stdio untuk terhubung ke Blender yang sedang terbuka."""
    command = os.environ.get("BLENDER_MCP_CMD", "uvx")
    raw_args = os.environ.get("BLENDER_MCP_ARGS", "mcp-for-blender")
    args = shlex.split(raw_args) if raw_args.strip() else []
    return types.McpStdioServer(
        name="blender",
        command=command,
        args=args,
        timeout_seconds=60,
    )


def build_config(use_mcp: bool, interactive_mode: bool) -> LocalAgentConfig:
    """Susun `LocalAgentConfig` untuk Blender Asset Agent."""
    mcp_servers: list[types.McpServerConfig] = (
        [build_blender_mcp_server()] if use_mcp else []
    )
    if interactive_mode:
        capabilities = CapabilitiesConfig(
            agent_behavior=AgentBehavior.INTERACTIVE,
            enabled_tools=[*BuiltinTools.default(), BuiltinTools.ASK_QUESTION],
        )
    else:
        capabilities = CapabilitiesConfig()

    return LocalAgentConfig(
        system_instructions=BLENDER_SYSTEM_INSTRUCTIONS,
        workspaces=[str(ASSETS_DIR.resolve())],
        capabilities=capabilities,
        tools=[run_blender_script, inspect_preview_image, list_generated_assets],
        mcp_servers=mcp_servers,
    )


async def run_single_prompt(config: LocalAgentConfig, prompt: str) -> None:
    """Kirim satu perintah ke agent dan cetak jawabannya secara streaming."""
    async with Agent(config) as agent:
        response = await agent.chat(prompt)
        async for token in response:
            sys.stdout.write(token)
            sys.stdout.flush()
        print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AI Agent Blender untuk membuat aset 3D game Roblox."
    )
    parser.add_argument(
        "--mcp",
        action="store_true",
        help=(
            "Hubungkan ke Blender yang sedang terbuka lewat MCP server "
            "(default: `uvx mcp-for-blender`, bisa diatur via BLENDER_MCP_CMD / BLENDER_MCP_ARGS)."
        ),
    )
    parser.add_argument(
        "prompt",
        nargs="*",
        help="Opsional: satu perintah langsung tanpa masuk ke mode chat interaktif.",
    )
    return parser.parse_args()


async def main() -> None:
    loaded_env = load_env_file()
    args = parse_args()
    ensure_assets_structure()

    blender_bin = find_blender_executable()
    print(f"File .env dimuat       : {loaded_env or 'tidak ada (memakai environment shell)'}")
    print(f"Kontrak motor bersama  : {CONTRACT_FILE.resolve()}")
    print(f"Workspace aset Blender : {ASSETS_DIR.resolve()}")
    print(f"Blender CLI            : {blender_bin or 'belum terdeteksi (hanya tulis skrip bpy)'}")
    print(f"Mode Live Blender MCP  : {'AKTIF' if args.mcp else 'nonaktif (pakai --mcp untuk mengaktifkan)'}")

    if args.prompt:
        config = build_config(use_mcp=args.mcp, interactive_mode=False)
        await run_single_prompt(config, " ".join(args.prompt))
    else:
        print("\nBlender Drag Bike Agent siap! Contoh: 'Buatkan motor drag bebek modular untuk Roblox, export FBX'.\n")
        config = build_config(use_mcp=args.mcp, interactive_mode=True)
        await run_interactive_loop(config)


if __name__ == "__main__":
    asyncio.run(main())
