"""Generate the offline synthetic CSV pack; run explicitly from any directory."""
import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from adapters.sample_pack import PACK_SUBDIR, generate_sample_pack


def main():
    parser = argparse.ArgumentParser(description="Buat paket DEMO DATA — NOT MEASURED untuk dashboard BLDC.")
    parser.add_argument("--seed", type=int, default=42, help="Seed deterministik (default: 42).")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / PACK_SUBDIR,
                        help="Direktori paket tujuan (default: sample_data/paket_simulasi di proyek).")
    arguments = parser.parse_args()
    manifest = generate_sample_pack(arguments.output_dir, seed=arguments.seed)
    print(f"DEMO DATA — NOT MEASURED | seed {manifest['seed']}")
    print(f"Paket: {arguments.output_dir.resolve()}")
    for entry in manifest["files"]:
        print(f"{entry['filename']}: {entry['row_count']} baris; sesi {', '.join(entry['sessions'])}; motor {', '.join(entry['motors'])}")


if __name__ == "__main__":
    main()
