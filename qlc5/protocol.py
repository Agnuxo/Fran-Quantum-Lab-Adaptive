# Copyright (c) 2026 Francisco Angulo de Lafuente | ORCID 0009-0001-1634-7063
# Fran Quantum Lab | SPDX-License-Identifier: MIT
"""Stimulus, matched controls and a small digital controller for the live mesh."""
import bpy
import numpy as np
from pathlib import Path
import math, json, hashlib
from . import mesh as M

DATA = json.loads(
    Path(__file__).with_name("calibration.json").read_text(encoding="utf-8-sig")
)
GATES = DATA["gates"]
DETECTORS = DATA["detectors"]
PHASE_FLOOR = 1e-10


def profile():
    return np.exp(
        1j * np.random.default_rng(24186).uniform(-np.pi, np.pi, 6)
    ) / np.sqrt(6)


def context(seed):
    rng = np.random.default_rng(int(seed))
    channels = (
        0.34
        * profile()
        * (1 + rng.uniform(-0.06, 0.06, (2, 6)))
        * np.exp(1j * rng.uniform(-0.1, 0.1, (2, 6)))
    )
    return channels, rng.uniform(-0.025, 0.025), 1 + rng.uniform(-0.04, 0.04)


def input_row(seed, word, encoding="phase", n=6, offset=0):
    channels, d, s = context(seed)
    ports = [n, n * (n - 2)]
    if n == 3:
        ports[1] = 2 * n
    z = np.zeros((n * n, 6), complex)
    bits = np.array([word % 2, word // 2])
    z[ports] = (
        1 - 2 * bits[:, None] if encoding == "phase" else bits[:, None]
    ) * channels
    z[ports[1]] *= np.exp(1j * offset)
    return z.ravel(), d, s


def probe(n=6):
    z = np.zeros((n * n, 6), complex)
    z[n] = 0.34 * profile()
    return z.ravel()


def times(m, t):
    dt = M.controls(m)["parameters"]["dt"]
    if abs(round(t / dt) * dt - t) > 1e-10:
        raise ValueError("dt must exactly divide the stage time.")
    return int(round(t / dt))


def write(m, arm, seed, bit, offset=0):
    x, d, s = input_row(seed, bit * 2, n=m["side"], offset=offset)
    M.begin(m, arm, x, d, s, "Write")
    c = M.controls(m)
    c.update(seed=int(seed), bit=int(bit), offset=offset)
    c.pop("delay", None)
    M.set_controls(m, c)


def sense(m, arm):
    if m["side"] != 6 or arm == 0:
        raise ValueError("Calibrated memory readout requires a 6 x 6 adaptive mesh")
    row = DETECTORS[M.ARMS[arm]]
    return 6 * row["site"] + row["channel"]


def decide(arm, d, delta):
    item = DETECTORS[M.ARMS[arm]]
    threshold = item["threshold"] * math.exp(-(d - 2) / 2)
    return dict(
        delta=float(delta),
        threshold=threshold,
        prediction=int(delta <= threshold),
        distance=abs(float(delta) - threshold),
        guard=item["guard"],
    )


def read_probe(m):
    if m["lanes"] != 1:
        raise ValueError("Expected one interactive lane.")
    cfg = M.controls(m)
    arm = cfg["mode"][0]
    if cfg["stage"] not in ["Dark", "Erased"] or np.any(M.getz(m, "field")):
        raise ValueError("Reset the field before probing.")
    idx = sense(m, arm)
    ref = m.copy()
    try:
        M.reset_field(ref, 0, True)
        rows = []
        for a in [ref, m]:
            M.begin(a, arm, probe(), cfg["detune"], cfg["scale"], "Probe", False)
            M.advance(a, times(a, 4))
            rows.append(float(abs(M.getz(a, "field")[idx]) ** 2))
        return decide(arm, cfg["delay"], rows[1] - rows[0]) | dict(
            power=rows[1], reference=rows[0], sensor=idx, delay=cfg["delay"]
        )
    finally:
        bpy.data.meshes.remove(ref)


def exchange(h, sham=False):
    """Pairs are adjacent rows in recipient order. Only phase is exchanged."""
    own = abs(h)
    other = h if sham else h[np.arange(len(h)) ^ 1]
    ok = (own > PHASE_FLOOR) & (abs(other) > PHASE_FLOOR)
    x = h.copy()
    x[ok] = own[ok] * other[ok] / abs(other[ok])
    return x


def phase_swap(m, sham=False):
    c = M.controls(m)
    if c["mode"] != [2] or c["stage"] != "Dark" or np.any(M.getz(m, "field")):
        raise ValueError("Prepare a dark phase-memory state first.")
    if "bit" not in c or c.get("tick") != times(m, 8):
        raise ValueError("Complete a standard write and dark reset first.")
    donor = m.copy()
    try:
        write(donor, 2, c["seed"], 1 - c["bit"], c["offset"])
        M.advance(donor, times(donor, 8))
        M.reset_field(donor, c["delay"])
        f, h = M.Graph(m).state()
        both = np.vstack((h, M.Graph(donor).state()[1]))
        M.Graph(m).commit(f, exchange(both, sham)[:1])

        c["intervention"] = "sham" if sham else "phase exchange"
        M.set_controls(m, c)
    finally:
        bpy.data.meshes.remove(donor)


def gate(m, arm, seed, name, x, y):
    if m["side"] != 6 or m["lanes"] != 1:
        raise ValueError("Logic programs require a 6 x 6 single lane.")
    entry = GATES[M.ARMS[arm]][name]
    drive, d, s = input_row(seed, int(x) + 2 * int(y), entry["encoding"])
    M.begin(m, arm, drive, d, s, name)
    cfg = M.controls(m)
    cfg.update(seed=int(seed), inputs=[int(x), int(y)])
    M.set_controls(m, cfg)
    M.advance(m, times(m, entry["time"]))
    index = entry["node"] * 6 + entry["channel"]
    observed = float(abs(M.getz(m, "field")[index]) ** 2)
    score = (observed - entry["threshold"]) * entry["polarity"]
    return dict(
        gate=name,
        inputs=[int(x), int(y)],
        prediction=int(score >= 0),
        power=observed,
        threshold=entry["threshold"],
        sensor=index,
        distance=abs(score),
        guard=0.05 * entry["training_gap"],
    )


ADDER = "XOR X A B; XOR S X C; NAND U A B; NAND V X C; NAND K U V"


def parse(code):
    rows = []
    names = set("ABC")
    for raw in code.replace("\n", ";").upper().split(";"):
        if not raw.strip():
            continue
        w = raw.split()
        if (
            len(w) != 4
            or w[0] not in ("AND", "XOR", "NAND")
            or not (w[1].isascii() and w[1].isalpha() and len(w[1]) <= 8)
            or w[2] not in names
            or w[3] not in names
        ):
            raise ValueError(
                "Use GATE destination left right with previously defined registers."
            )
        rows.append(w)
        names.add(w[1])
    if not 1 <= len(rows) <= 32:
        raise ValueError("Choose 1 to 32 instructions.")
    return rows


def program(m, arm, seed, code, bits):
    rows = parse(code)
    regs = dict(zip("ABC", map(int, bits)))
    trace = []
    for op, out, a, b in rows:
        rec = gate(m, arm, seed, op, regs[a], regs[b])
        regs[out] = rec["prediction"]
        trace.append(dict(dest=out, **rec))
    return dict(registers=regs, trace=trace, program=code)


def snapshot(m):
    g = M.Graph(m)
    f, h = g.state()

    def pair(z):
        return np.stack((z.real, z.imag), axis=-1).tolist()

    return dict(
        schema=M.SCHEMA,
        author="Francisco Angulo de Lafuente",
        orcid="0009-0001-1634-7063",
        version=bpy.app.version_string,
        numpy=np.__version__,
        units="dimensionless",
        convention="site-major, band-major, polarization-minor. [real, imaginary]",
        side=g.n,
        controls=M.controls(m),
        edges=M.endpoints(m).tolist(),
        rate=g.rates.tolist(),
        field=pair(f),
        link=pair(h),
        drive=pair(M.getz(m, "drive").reshape(f.shape)),
    )


def export(m, name, record):
    import csv

    path = Path(name).with_suffix(".json")
    tab = path.with_suffix(".csv")
    if path.exists() or tab.exists():
        raise FileExistsError("Choose a new file name.")
    path.parent.mkdir(parents=True, exist_ok=True)
    data = snapshot(m)
    data["result"] = record
    raw = json.dumps(data, sort_keys=True, allow_nan=False).encode()
    with path.open("xb") as f:
        f.write(raw)
    with tab.open("x", encoding="utf8", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(
            ["json_sha256", "kind", "index", "real", "imag", "squared_magnitude"]
        )
        sha = hashlib.sha256(raw).hexdigest()
        for key in ["field", "drive", "link"]:
            for j, (a, b) in enumerate(data[key][0]):
                w.writerow([sha, key, j, a, b, a * a + b * b])
    return path
