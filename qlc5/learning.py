# Copyright (c) 2026 Francisco Angulo de Lafuente | ORCID 0009-0001-1634-7063
# Fran Quantum Lab | SPDX-License-Identifier: MIT
"""Paired experiments. A ridge readout on 24 downstream power differences."""
import bpy
import numpy as np
from . import mesh as M, protocol as P


def trial(
    template,
    items,
    stage,
    drive,
    detuning,
    scales,
    duration,
    initial=None,
    inspect=None,
):
    """Temporary Blender mesh with one disconnected copy per matched condition."""
    m = M.new(template["side"], len(items), template)
    try:
        M.begin(
            m, [x[1] for x in items], drive, detuning, scales, stage, initial=initial
        )
        g = M.Graph(m)
        if stage == "Probe" and np.any(g.state()[0]):
            raise ValueError("Field reset failed")
        budget = M.advance(m, P.times(m, duration))
        f, h = g.state()
        if inspect:
            inspect(m, budget)
        return f, h, budget
    finally:
        bpy.data.meshes.remove(m)


def feature(power):
    return power.reshape(-1, 36, 6).sum(2)[:, np.arange(36) % 6 >= 2] / 1e-4


def panel(template, seeds, arms=(0, 1, 2), full=True, inspect=None):
    if template["side"] != 6 or len(seeds) > 4:
        raise ValueError("Use at most four seeds on a 6 x 6 mesh.")
    entries = [(seed, arm, bit) for seed in seeds for arm in arms for bit in (0, 1)]
    signal, d, s = zip(*(P.input_row(seed, 2 * bit) for seed, arm, bit in entries))
    f, h, b1 = trial(template, entries, "Write", signal, d, s, 8, inspect=inspect)
    tau = M.controls(template)["parameters"]["tau"]
    hold = h * np.exp(-4 / tau)
    cases = {"erased": np.zeros_like(h), "d4": hold}
    if full:
        cases.update(
            d2=h * np.exp(-2 / tau), d8=h * np.exp(-8 / tau), clear=np.zeros_like(h)
        )
        for key in ["exchange", "sham", "scramble"]:
            y = P.exchange(hold, key == "sham") if key != "scramble" else hold.copy()
            for j, (seed, arm, bit) in enumerate(entries):
                if arm != 2:
                    y[j] = hold[j]
                elif key == "scramble":
                    y[j] *= np.exp(
                        1j
                        * np.random.default_rng(seed + 30000).uniform(
                            -np.pi, np.pi, len(y[j])
                        )
                    )
            cases[key] = y
    names = list(cases)
    all_rows = entries * len(names)
    probe = np.broadcast_to(P.probe(), (len(all_rows), 216))
    result, _, b2 = trial(
        template,
        all_rows,
        "Probe",
        probe,
        d * len(names),
        s * len(names),
        4,
        np.vstack(list(cases.values())),
        inspect,
    )
    power = abs(result.reshape(len(names), len(entries), 216)) ** 2
    table = {k: power[i] for i, k in enumerate(names)}
    X = feature(table["d4"] - table["erased"])
    diff = 0 if not full else np.max(abs(abs(cases["exchange"]) - abs(hold)))
    return entries, table, X, [b1, b2], float(diff)


def fit(x, y):
    # Fixed scaling and penalty. The intercept is unpenalized.
    x = np.array(x)
    y = np.array(y) * 2.0 - 1
    mu = x.mean(0)
    Z = x - mu
    weights = np.linalg.solve(Z.T @ Z + 0.01 * np.eye(x.shape[1]), Z.T @ (y - y.mean()))
    return dict(weights=weights.tolist(), bias=float(y.mean() - mu @ weights))


def train(template, seeds, arms=(0, 1, 2)):
    data = {a: ([], []) for a in arms}
    for lo in range(0, len(seeds), 4):
        items, _, X, _, _ = panel(template, seeds[lo : lo + 4], arms, False)
        for (seed, a, bit), row in zip(items, X):
            data[a][0].append(row)
            data[a][1].append(bit)
    return {M.ARMS[a]: fit(*vals) for a, vals in data.items()}, data


def predict(model, x):
    return float(np.array(model["weights"]) @ x + model["bias"])


def recall(template, arm, seed, bit, model):
    entries, t, X, _, _ = panel(template, [seed], [arm], False)
    score = predict(model, X[bit])
    return dict(prediction=int(score > 0), score=score, feature=X[bit].tolist())
