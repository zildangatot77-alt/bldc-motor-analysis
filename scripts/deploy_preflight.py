"""Read-only deployment checks and an explicit publication file list."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tomllib

ROOT_FILES = {
    "app.py", "requirements.txt", "requirements-local.txt", "pytest.ini",
    ".gitignore", ".env.example", "README.md", "DEPLOYMENT.md",
    "PANDUAN_DEMO.md", "PANDUAN_PENGGUNAAN_DAN_DEPLOY.md",
    "MASTER_PROMPT_PENYEMPURNAAN.txt", "JALANKAN_DASHBOARD.bat",
    "BUKA_PANDUAN.bat", "dashboardmetnum.code-workspace",
}
SOURCE_DIRS = {
    "adapters", "assets", "backend", "components", "core", "docs", "reports",
    "sample_data", "scripts", "storage", "tests", "views", ".github",
}
PUBLIC_SUFFIXES = {
    ".py", ".md", ".txt", ".toml", ".json", ".csv", ".zip", ".ps1",
    ".css", ".js", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".ico",
    ".yml", ".yaml", ".bat",
}
PRIVATE_PARTS = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".pytest-tmp",
    ".backups", ".agents", ".codex", ".aws", "node_modules", "data", "exports",
}
PRIVATE_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".log", ".pdf", ".pem", ".key", ".pfx", ".p12"}
PACK_FILES = [
    "01_simulasi_lengkap.csv", "02_perbandingan_dua_motor.csv", "03_uji_kualitas_data.csv",
    "04_daya_saja.csv", "05_sumber_throttle_rpm.csv", "06_sumber_tegangan_arus.csv",
    "07_kalibrasi_SIM-01.csv", "08_validasi_SIM-02.csv", "manifest.json",
    "README.md", "PETUNJUK_MENCOBA.md",
]


def approved_path(relative: str) -> bool:
    """Only current source/demo files are approved; personal runtime files aren't."""
    path = Path(relative.replace("\\", "/"))
    parts = path.parts
    if not parts or path.is_absolute() or ".." in parts or ":" in relative:
        return False
    lower = [part.lower() for part in parts]
    if any(part in PRIVATE_PARTS or part.startswith(".pytest-tmp") for part in lower):
        return False
    if any(part.startswith(".env") and part != ".env.example" for part in lower):
        return False
    if path.name.lower() in {"secrets.toml", "id_rsa", "id_ed25519", ".gitmodules"}:
        return False
    if path.suffix.lower() in PRIVATE_SUFFIXES:
        return False
    if len(parts) == 1:
        return relative in ROOT_FILES
    if relative == ".streamlit/config.toml":
        return True
    return parts[0] in SOURCE_DIRS and path.suffix.lower() in PUBLIC_SUFFIXES


def publication_files(root: Path) -> list[str]:
    files = []
    candidates = []
    for directory, folders, names in os.walk(root, followlinks=False):
        base = Path(directory)
        folders[:] = [name for name in folders
                      if name.lower() not in PRIVATE_PARTS
                      and not name.lower().startswith(".pytest-tmp")
                      and (base != root or name in SOURCE_DIRS or name == ".streamlit")]
        candidates.extend(base / name for name in names)
    for path in candidates:
        relative = path.relative_to(root).as_posix()
        if not path.is_file() or not approved_path(relative):
            continue
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Publication file points outside the project: {relative}")
        # Avoid publishing obvious private keys/tokens accidentally added to source.
        if path.suffix.lower() not in {".zip", ".png", ".jpg", ".jpeg", ".webp", ".ico"}:
            content = path.read_text(encoding="utf-8-sig", errors="replace")
            if re.search(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", content):
                raise ValueError(f"Private key found; remove it before publication: {relative}")
            if re.search(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b", content):
                raise ValueError(f"Possible GitHub credential found: {relative}")
        files.append(relative)
    return sorted(files)


def check_project(root: Path) -> None:
    required = ["app.py", "requirements.txt", ".gitignore", ".streamlit/config.toml",
                "assets/theme-switch.js", "adapters/sample_pack.py"]
    required += ["sample_data/paket_simulasi/" + name for name in PACK_FILES]
    missing = [name for name in required if not (root / name).is_file()]
    if missing:
        raise ValueError("Missing deployment files: " + ", ".join(missing))
    with (root / ".streamlit/config.toml").open("rb") as handle:
        config = tomllib.load(handle)
    if not {"light", "dark"}.issubset(config.get("theme", {})):
        raise ValueError("Both light and dark theme configurations are required.")
    if config.get("server", {}).get("address") not in (None, "", "0.0.0.0"):
        raise ValueError("Remove local-only server.address from the tracked cloud config.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--files-json", action="store_true")
    parser.add_argument("--validate-paths-json", help="Validate Git tracked paths from a UTF-8 JSON array.")
    args = parser.parse_args()
    root = args.root.resolve()
    check_project(root)
    if args.validate_paths_json:
        paths = json.loads(Path(args.validate_paths_json).read_text(encoding="utf-8-sig"))
        rejected = [name for name in paths if not isinstance(name, str) or not approved_path(name)]
        if rejected:
            raise ValueError("Git contains files outside the publication list: " + ", ".join(map(str, rejected)))
    files = publication_files(root)
    if args.files_json:
        print(json.dumps(files, ensure_ascii=True))
    else:
        print(f"Deployment preflight OK: {len(files)} selected source/demo files.")
        print("Cloud uses the default cloud mode; no motor activation is required.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"Deployment check failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
