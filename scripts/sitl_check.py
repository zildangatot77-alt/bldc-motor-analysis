"""Explicit local SITL qualification harness; discovery is read-only by default."""
import argparse
from dataclasses import replace
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.config import AppConfig, parse_esc_motor_map
from backend.controller import LocalTestBench
from backend.safety import CONFIRMATIONS, SafetyError, validate_endpoint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default="udpin:127.0.0.1:14551")
    parser.add_argument("--system", type=int, default=1)
    parser.add_argument("--component", type=int, default=1)
    parser.add_argument("--esc-map", default="", help="Pemetaan ESC indeks nol ke urutan Motor Test, misalnya 0:1,1:3")
    parser.add_argument("--exercise", action="store_true", help="Minta satu motor test 1%% selama 1 detik; hanya SITL")
    parser.add_argument("--confirm-sitl", action="store_true", help="Operator memastikan endpoint terhubung hanya ke SITL, tanpa hardware")
    args = parser.parse_args()
    validate_endpoint(args.endpoint)
    if not args.endpoint.startswith(("udp:", "udpin:", "udpout:")):
        parser.error("Harness ini hanya menerima UDP loopback, bukan port hardware.")
    if args.exercise and not args.confirm_sitl:
        parser.error("--exercise memerlukan --confirm-sitl setelah operator memeriksa endpoint simulasi.")
    config = AppConfig(mode="local", hardware_enabled=args.exercise, sitl_qualified=args.confirm_sitl,
                       bind_address="127.0.0.1", expected_system=args.system,
                       expected_component=args.component, log_directory="data/sitl",
                       esc_motor_map=parse_esc_motor_map(args.esc_map))
    service = LocalTestBench(config)
    try:
        service.connect(args.endpoint)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            snapshot = service.snapshot()
            if snapshot["firmware"] != "Belum tersedia" and snapshot["telemetry_age_s"] is not None:
                break
            time.sleep(0.1)
        print("Firmware:", service.snapshot()["firmware"])
        print("Target:", args.system, args.component)
        print("State:", service.snapshot()["state"])
        if not args.exercise:
            print("Discovery read-only selesai. Tidak ada perintah motor dikirim.")
            print("Ini belum membuktikan motor test/timeout. Ikuti docs/ARDUPILOT.md untuk kualifikasi lengkap.")
            return 0
        checks = dict.fromkeys(CONFIRMATIONS, True)
        # The normal service still requires fresh selected-motor telemetry. Never fabricate it.
        service.prepare(checks, motor_id=1)
        service.start_test(motor_id=1, throttle_pct=1.0, duration_s=1.0, confirmations=checks)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            snapshot = service.snapshot()
            if snapshot["state"] in {"COMPLETE", "FAULT"}:
                break
            time.sleep(0.1)
        result = service.snapshot()
        print(result["state"], result["message"])
        print("CSV:", result["log_path"])
        if result["state"] != "COMPLETE":
            print("Kualifikasi belum lulus; jangan mengaktifkan hardware.")
            return 1
        print("SITL sesi ini selesai. Operator tetap harus memeriksa mapping, ACK, timeout dan fault tests.")
        print("Variabel BLDC_SITL_QUALIFIED tidak diubah otomatis.")
        return 0
    except (SafetyError, OSError, ValueError) as exc:
        print("BELUM LULUS:", exc, file=sys.stderr)
        return 1
    finally:
        service.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
