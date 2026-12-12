#!/usr/bin/env python3
"""Grade the paired observations with Python 3.10+ and no external packages.

Copyright (c) 2026 Francisco Angulo de Lafuente | ORCID 0009-0001-1634-7063
SPDX-License-Identifier: MIT
"""
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def evaluate(rows, calibration, arm, condition):
    settings = calibration["detectors"][arm]
    delay = 8 if condition == "d8" else 4
    reference = settings["threshold"]
    adjusted = reference * math.exp(-(delay - 2) / 2)
    guard = settings["guard"]
    cases = {}
    for row in rows:
        if row["arm"] != arm or row["condition"] != condition:
            continue
        key = int(row["seed"]), int(row["bit"])
        if key in cases or int(row["sensor"]) != 6 * settings["site"] + settings["channel"]:
            raise ValueError(f"Duplicate draw or inconsistent sensor for {key}")
        power = float(row["power"]) - float(row["erased"])
        if not math.isfinite(power):
            raise ValueError("Invalid power")
        target = 1 - key[1] if condition == "exchange" else key[1]
        cases[key] = (int(power <= reference) == target,
                      int(power <= adjusted) == target,
                      (2 * target - 1) * (adjusted - power))
    seeds = range(520200, 520264)
    if set(cases) != {(s, bit) for s in seeds for bit in (0, 1)}:
        raise ValueError("Unexpected draw set")
    fixed, scaled, margins = zip(*cases.values())
    pairs = sum(all(cases[s, b][1] for b in (0, 1)) for s in seeds)
    return sum(fixed), sum(scaled), pairs, min(margins), guard


def main():
    parameters = json.loads((HERE / "calibration.json").read_bytes())
    with (HERE / "detectors.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    print("model      condition  fixed/128 scaled/128 pairs/64  min.margin     guard       pass")
    for arm, tests in (("phase", ["d4", "d8", "exchange", "sham", "scramble", "clear"]),
                       ("magnitude", ["d4", "d8", "clear"])):
        for test in tests:
            n, m, pairs, minimum, guard = evaluate(rows, parameters, arm, test)
            print(f"{arm:<11}{test:<12}{n:>5}{m:>11}{pairs:>10}   {minimum: .4e}   {guard:.4e}  {minimum > guard}")
    print("Exchange uses donor labels. All other rows use original labels.")
    print("Single-condition exact two-sided 95% lower limit with 64/64 pairs:", .025 ** (1 / 64))


if __name__ == "__main__":
    main()
