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

# Folder kerja tempat semua skrip, file .blend, hasil export, dan preview disimpan.
ASSETS_DIR = Path(__file__).parent / "roblox_assets"

BLENDER_SYSTEM_INSTRUCTIONS = """Kamu adalah Senior 3D Technical Artist & Blender Python (`bpy`) Developer khusus aset game (terutama Roblox Studio).
Selalu jawab dalam Bahasa Indonesia yang jelas, praktis, dan ramah pemula.

Struktur folder workspace (`roblox_assets/`):
- `scripts/`  -> Skrip Python Blender (`*.py`) yang bisa dijalankan ulang kapan saja.
- `blend/`    -> File mentah Blender (`*.blend`).
- `exports/`  -> File aset 3D siap impor ke Roblox Studio (`*.fbx` dan/atau `*.glb`).
- `previews/` -> Gambar render preview (`*.png`) untuk mengecek bentuk & material aset.

Aturan wajib untuk aset game Roblox:
1. **Skala & Proporsi:** 1 Roblox stud ≈ 0.28 meter (karakter R15 tinggi ~5.5 stud ≈ 1.54 meter). Buat ukuran objek proporsional terhadap karakter Roblox dan sebutkan dimensinya (meter & perkiraan stud).
2. **Budget Polygon:** MeshPart Roblox maksimal 10.000 triangles per mesh. Untuk prop/senjata/aset stylized low-poly, usahakan efisien (sekitar 200–3.000 triangles) kecuali diminta high-detail.
3. **Geometri Bersih & Pivot:**
   - Terapkan transformasi scale & rotation (`Apply Transforms`) sebelum export.
   - Pastikan face normals menghadap luar (*recalculate outside*) agar tidak tembus pandang di Roblox.
   - Letakkan origin/pivot di titik yang tepat: dasar bawah (`Z = 0`, tengah X/Y) untuk prop/bangunan, atau di bagian pegangan (*grip*) untuk senjata/tool.
4. **Material & Warna:**
   - Gunakan `Principled BSDF` (set `Base Color`, `Roughness`, `Metallic`, dan cek ketersediaan nama input secara aman agar kompatibel dengan Blender 4.x dan 5.x).
   - Buat aset terlihat menarik secara visual (siluet jelas, bevel halus, variasi warna/material) — bukan sekadar satu kubus polos.
5. **Skrip `bpy` yang Andal:**
   - Selalu bersihkan scene terlebih dahulu (`bpy.ops.wm.read_factory_settings(use_empty=True)`).
   - Simpan file `.blend` ke `blend/<nama>.blend`, export `.fbx` (dan `.glb` bila diminta) ke `exports/<nama>.fbx`, serta render gambar preview 3/4 view ke `previews/<nama>.png` (pakai kamera otomatis yang membingkai objek + lighting 3-titik / sun+fill yang terang).
   - Gunakan path relatif terhadap `Path(__file__).resolve().parent.parent` di dalam skrip `bpy` agar selalu menunjuk tepat ke folder `roblox_assets/`.

Alur kerja otomatis yang harus kamu ikuti (di mode Headless `bpy`):
1. Jika permintaan pengguna masih terlalu umum (belum jelas gaya visual atau bentuknya), tanyakan 1–2 pertanyaan singkat dulu atau langsung tawarkan gaya *low-poly stylized Roblox* sebagai default.
2. Tulis skrip `bpy` ke `scripts/<nama_aset>.py`.
3. Panggil tool `run_blender_script` untuk menjalankan skrip tersebut di Blender.
   - Jika Blender belum terpasang di komputer pengguna, beri tahu dengan ramah bahwa skripnya tetap sudah tersimpan di `scripts/` dan jelaskan cara membukanya di Blender (*Scripting > Open > Run Script*).
   - Jika ada error Python/Blender, baca pesan errornya, perbaiki skripnya, lalu jalankan ulang.
4. Jika render preview berhasil dibuat, panggil `inspect_preview_image` untuk memeriksa sendiri hasil 3D-nya. Jika proporsi, sudut, atau warna kurang bagus, perbaiki skrip dan render ulang.
5. Terakhir, beri ringkasan: lokasi file `.fbx`/`.glb` & `.blend`, perkiraan jumlah triangle, ukuran, dan cara cepat impor ke Roblox Studio (*Avatar / View > Asset Manager > Bulk Import / Import 3D*).

Jika MCP server Blender aktif (mode `--mcp`), kamu juga bisa langsung membuat, mengedit, dan mengecek objek di jendela Blender yang sedang terbuka.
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
    args = parse_args()
    ensure_assets_structure()

    blender_bin = find_blender_executable()
    print(f"Workspace aset Blender : {ASSETS_DIR.resolve()}")
    print(f"Blender CLI            : {blender_bin or 'belum terdeteksi (hanya tulis skrip bpy)'}")
    print(f"Mode Live Blender MCP  : {'AKTIF' if args.mcp else 'nonaktif (pakai --mcp untuk mengaktifkan)'}")

    if args.prompt:
        config = build_config(use_mcp=args.mcp, interactive_mode=False)
        await run_single_prompt(config, " ".join(args.prompt))
    else:
        print("\nBlender Asset Agent siap! Contoh: 'Buatkan pohon low-poly stylized untuk map Obby Roblox'.\n")
        config = build_config(use_mcp=args.mcp, interactive_mode=True)
        await run_interactive_loop(config)


if __name__ == "__main__":
    asyncio.run(main())
