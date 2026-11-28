"""Explicit source-unit conversion before canonical CSV normalization."""
import math
import pandas as pd


def convert_units(frame,mapping,voltage_unit="V",current_unit="A",rpm_unit="RPM mekanik",pole_pairs=None):
    if voltage_unit not in {"V","mV"} or current_unit not in {"A","mA"}:
        raise ValueError("Satuan listrik tidak didukung.")
    if rpm_unit not in {"RPM mekanik","rad/s mekanik","eRPM listrik"}:
        raise ValueError("Satuan putaran tidak didukung.")
    if rpm_unit=="eRPM listrik" and (type(pole_pairs) is not int or pole_pairs<1):
        raise ValueError("Konversi eRPM memerlukan jumlah pasangan kutub positif.")
    scales={"voltage_v":.001 if voltage_unit=="mV" else 1.,"current_a":.001 if current_unit=="mA" else 1.,"rpm":60/(2*math.pi) if rpm_unit=="rad/s mekanik" else 1/pole_pairs if rpm_unit=="eRPM listrik" else 1.}
    result=frame.copy()
    for field,scale in scales.items():
        if field in mapping:
            result[mapping[field]]=pd.to_numeric(frame[mapping[field]],errors="coerce")*scale
    metadata={"voltage_input_unit":voltage_unit,"current_input_unit":current_unit,"rpm_input_unit":rpm_unit}
    if rpm_unit=="eRPM listrik": metadata["rpm_pole_pairs"]=pole_pairs
    return result,metadata
