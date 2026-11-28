"""Adapter eksplisit ekspor log, bukan parser file DataFlash biner."""
from adapters.csv_importer import normalize_csv, infer_mapping
from core.preprocessing import align_sources


def import_ardupilot_csv(frame, message_type=None, **kwargs):
    if message_type is not None:
        kind = message_type.upper()
        if kind not in ("ESC", "RCOU", "BAT"):
            raise ValueError("Adapter mendukung ekspor ESC, RCOU, dan BAT.")
        frame = frame.copy()
        frame["Type"] = kind
    return normalize_csv(frame, source="ArduPilot CSV", **kwargs)


__all__ = ["import_ardupilot_csv", "infer_mapping", "align_sources"]
