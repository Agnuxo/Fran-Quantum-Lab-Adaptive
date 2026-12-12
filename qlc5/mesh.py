# Copyright (c) 2026 Francisco Angulo de Lafuente | ORCID 0009-0001-1634-7063
# Fran Quantum Lab | SPDX-License-Identifier: MIT
"""Adaptive Quantum Latent Canvas. All evolution runs on Blender-owned mesh data."""
import bpy
import json
import math
import numpy as np

ARMS = ("static", "magnitude", "phase")
OMEGA = np.repeat([0.75, 1.0, 1.25], 2)
SCHEMA = "QLC/5.0"
DEFAULT = dict(
    dt=0.05, loss=0.18, tau=2.0, gain=0.65, floor=0.02, kerr=0.30, carrier=1.0
)


def wiring(n):
    if not 3 <= n <= 10:
        raise ValueError("Grid side must be 3 to 10.")
    pairs = []
    w = []
    for a in range(n * n):
        for b in range(a + 1, min(n * n, a + n + 2)):
            x, y = b % n - a % n, b // n - a // n
            d = x * x + y * y
            if d > 2:
                continue
            for c in range(6):
                pairs.append((6 * a + c, 6 * b + c))
                w.append(
                    0.35
                    * math.exp(-d / 2)
                    * (0.85, 1.0, 1.15)[c // 2]
                    * (1 + 0.25 * (x * x - y * y) / d * (-1) ** c)
                )
    for j in range(0, n * n * 6, 2):
        pairs.append((j, j + 1))
        w.append(0.04)
    return np.array(pairs, dtype=np.int32), np.array(w)


def getfloat(m, key):
    a = m.attributes[key].data
    v = np.empty(len(a), np.float32)
    a.foreach_get("value", v)
    return v.astype(float)


def read(m, key):
    return getfloat(m, key) + getfloat(m, key + "_lo")


def put(m, key, x):
    x = np.ascontiguousarray(x, dtype=float).reshape(-1)
    if not np.isfinite(x).all() or np.max(np.abs(x)) > 1.0e6:
        raise ValueError("Unsafe mesh value")
    hi = x.astype(np.float32)
    m.attributes[key].data.foreach_set("value", hi)
    m.attributes[key + "_lo"].data.foreach_set("value", (x - hi).astype(np.float32))


def getz(m, k):
    return read(m, k + "_re") + 1j * read(m, k + "_im")


def setz(m, k, x):
    put(m, k + "_re", np.real(x))
    put(m, k + "_im", np.imag(x))


def controls(m):
    return json.loads(m["controls"])


def set_controls(m, c):
    m["controls"] = json.dumps(c, allow_nan=False, separators=(",", ":"))


def endpoints(m):
    e = np.empty(len(m.edges) * 2, np.int32)
    m.edges.foreach_get("vertices", e)
    return np.sort(e.reshape(-1, 2), axis=1)


def new(n=6, batch=1, template=None):
    if not 1 <= batch <= 256:
        raise ValueError("Batch limit is 256")
    e, w = wiring(n)
    v = n * n * 6
    if template is not None:
        if template["side"] != n or template["lanes"] != 1:
            raise ValueError("Invalid template")
        Graph(template)
        e, w = endpoints(template), read(template, "rate")
    m = bpy.data.meshes.new("QLC | State")
    m["format"] = SCHEMA
    m["side"] = n
    m["lanes"] = batch
    points = np.array(
        [(i // 6 % n, i // 6 // n, (i % 6) * 0.16) for i in range(v)], np.float32
    )
    m.vertices.add(v * batch)
    m.vertices.foreach_set("co", np.tile(points.ravel(), batch))
    m.edges.add(len(e) * batch)
    m.edges.foreach_set(
        "vertices",
        (e[None] + np.arange(batch, dtype=np.int32)[:, None, None] * v).ravel(),
    )
    m.update()
    for name in [
        "field_re",
        "field_im",
        "drive_re",
        "drive_im",
        "link_re",
        "link_im",
        "rate",
    ]:
        for ext in ("", "_lo"):
            m.attributes.new(
                name + ext,
                "FLOAT",
                "EDGE" if name.startswith(("link", "rate")) else "POINT",
            )
    put(m, "rate", np.tile(w, batch))
    config = (
        DEFAULT.copy() if template is None else controls(template)["parameters"].copy()
    )
    set_controls(
        m,
        dict(
            parameters=config,
            clock=0,
            tick=0,
            mode=[2] * batch,
            detune=[0.0] * batch,
            scale=[1.0] * batch,
            stage="Ready",
        ),
    )
    return m


def parameters(c, b):
    par = c["parameters"]
    for k, (lo, hi) in dict(
        dt=(0.001, 0.1),
        tau=(0.05, 100),
        floor=(1.0e-5, 1),
        kerr=(0, 5),
        gain=(0, 2),
        carrier=(0, 5),
        loss=(0, 2),
    ).items():
        if not lo <= par[k] <= hi:
            raise ValueError("Unsupported " + k)
    for k in ["mode", "detune", "scale"]:
        a = np.array(c[k])
        if a.shape != (b,) or not np.isfinite(a).all():
            raise ValueError("Bad batch " + k)
    if (
        not set(c["mode"]) <= set(range(3))
        or max(map(abs, c["detune"])) > 1
        or min(c["scale"]) < 0
        or max(c["scale"]) > 3
    ):
        raise ValueError("Invalid context")
    return par


class Graph:
    """Derive disjoint update sets from the actual mesh. No persistent field cache."""

    def __init__(self, m):
        self.m = m
        if m.is_editmode or m.get("format") != SCHEMA:
            raise ValueError("Use an unmodified QLC 5 mesh in Object Mode.")
        b = self.b = m["lanes"]
        n = self.n = m["side"]
        v = self.v = 6 * n * n
        canonical, _ = wiring(n)
        self.e = len(canonical)
        self.s = self.e - v // 2
        e = endpoints(m)
        if len(m.vertices) != v * b or len(e) != self.e * b:
            raise ValueError("Topology size altered")
        actual = e.reshape(b, -1, 2) - np.arange(b)[:, None, None] * v
        # A common index map keeps the same material edge in each lane.
        if not np.all(actual == canonical[None]):
            raise ValueError(
                "Unsupported rewiring. Change edge rates to edit connectivity."
            )
        self.a, self.d = actual[0, : self.s].T
        self.rates = read(m, "rate").reshape(b, -1)
        if not np.isfinite(self.rates).all() or np.max(np.abs(self.rates)) > 3:
            raise ValueError("Invalid edge rate")
        groups = []
        used = []
        for i, (a, d) in enumerate(zip(self.a[::6], self.d[::6])):
            for g, U in enumerate(used):
                if a not in U and d not in U:
                    break
            else:
                g = len(groups)
                used.append(set())
                groups.append([])
            groups[g].extend(range(i * 6, i * 6 + 6))
            used[g].update([a, d])
        self.groups = [(np.array(g), self.a[g], self.d[g]) for g in groups]
        self.cfg = controls(m)
        self.p = parameters(self.cfg, b)
        self.mode = np.asarray(self.cfg["mode"])[:, None]
        self.detune = np.asarray(self.cfg["detune"])[:, None]
        self.scale = np.asarray(self.cfg["scale"])[:, None]
        self.freq = np.tile(OMEGA, n * n)[None, :] + self.detune

    def state(self):
        f = getz(self.m, "field").reshape(self.b, self.v)
        h = getz(self.m, "link").reshape(self.b, self.e)
        if (
            not np.isfinite(f).all()
            or not np.isfinite(h).all()
            or np.max(abs(h)) > 1 + 1e-10
            or h[:, self.s :].any()
        ):
            raise ValueError("Invalid field or memory outside the unit disk.")
        if (
            np.any(h[self.mode[:, 0] == 0])
            or np.any(h[self.mode[:, 0] == 1].imag)
            or np.any(h[self.mode[:, 0] == 1].real < 0)
        ):
            raise ValueError("Invalid memory for selected model")
        return f, h[:, : self.s].copy()

    def commit(self, f, h):
        if f.shape != (self.b, self.v) or h.shape != (self.b, self.s):
            raise ValueError("Invalid state dimensions")
        z = np.zeros((self.b, self.e), complex)
        z[:, : self.s] = h
        setz(self.m, "field", f)
        setz(self.m, "link", z)

    def relax(self, f, h, r):
        x, y = f[:, self.a], f[:, self.d]
        rho = 2 * x * np.conj(y) / (abs(x) ** 2 + abs(y) ** 2 + self.p["floor"])
        h += (
            np.where(self.mode == 2, rho, np.where(self.mode == 1, abs(rho), 0)) - h
        ) * r

    def local(self, f, half, ca, sa):
        J = (abs(f.reshape(self.b, -1, 6)) ** 2).sum(2)
        f *= np.exp(-1j * half * (self.freq + self.p["kerr"] * np.repeat(J, 6, axis=1)))
        a, d = f[:, ::2], f[:, 1::2]
        a[:], d[:] = ca * a + sa * d, sa * a + ca * d

    def evolve(self, steps, observer=None):
        if not 1 <= steps <= 8192:
            raise ValueError("Choose 1 to 8192 steps.")
        p = self.p
        dt = p["dt"]
        half = dt * 0.5
        decay = math.exp(-p["loss"] * half)
        relax = -math.expm1(-half / p["tau"])
        angles = self.rates[:, self.s :] * half
        ca, sa = np.cos(angles), -1j * np.sin(angles)
        drive = getz(self.m, "drive").reshape(self.b, self.v)
        if not np.isfinite(drive).all() or np.max(abs(drive)) > 3:
            raise ValueError("Invalid drive")
        rate = self.rates[:, : self.s] * self.scale
        init, mem = self.state()
        initial = power(init)
        work = np.zeros(self.b)
        loss = work.copy()
        budget = np.zeros(4)
        for k in range(steps):
            f, h = self.state()
            loss += power(f) * (-math.expm1(-p["loss"] * dt))
            f *= decay
            kick = drive * (
                half * np.exp(-1j * p["carrier"] * (self.cfg["clock"] + 0.5) * dt)
            )
            work += power(kick) + 2 * (f.conj() * kick).real.sum(1)
            f += kick
            ref = power(f)
            self.relax(f, h, relax)
            K = rate * (1 + p["gain"] * h)
            theta = abs(K) * half
            co = np.cos(theta)
            si = -1j * half * np.sinc(theta / np.pi) * K
            self.local(f, half, ca, sa)
            for g, a, d in self.groups + self.groups[::-1]:
                x, y = f[:, a], f[:, d]
                c, t = co[:, g], si[:, g]
                f[:, a], f[:, d] = c * x + t * y, c * y - np.conj(t) * x
            self.local(f, half, ca, sa)
            self.relax(f, h, relax)
            drift = power(f) - ref
            work += power(kick) + 2 * (f.conj() * kick).real.sum(1)
            f += kick
            loss += power(f) * (-math.expm1(-p["loss"] * dt))
            f *= decay
            self.commit(f, h)
            self.cfg["clock"] += 1
            self.cfg["tick"] += 1
            set_controls(self.m, self.cfg)
            saved, stored = self.state()
            residual = power(saved) - initial - work + loss
            budget = np.maximum(
                budget,
                [
                    max(abs(residual)),
                    max(abs(drift)),
                    np.max(abs(stored)),
                    np.max(abs(saved - f)),
                ],
            )
            if observer:
                observer(self.m, k + 1)
        return dict(
            zip(("balance", "drift", "memory", "write_error"), map(float, budget))
        ) | dict(work=work.tolist(), loss=loss.tolist(), power=power(saved).tolist())


def power(f):
    return (abs(f) ** 2).sum(axis=1)


def advance(m, steps=1, observer=None):
    return Graph(m).evolve(steps, observer)


def begin(m, mode, drive, detune, scale, stage, erase=True, initial=None):
    g = Graph(m)
    b = g.b
    c = controls(m)
    c.update(
        mode=np.broadcast_to(mode, (b,)).tolist(),
        detune=np.broadcast_to(detune, (b,)).tolist(),
        scale=np.broadcast_to(scale, (b,)).tolist(),
        clock=0,
        stage=stage,
    )
    if erase:
        c["tick"] = 0
        for name in ("delay", "bit", "offset", "inputs", "seed", "intervention"):
            c.pop(name, None)
    parameters(c, b)
    if erase:
        f = np.zeros((b, g.v), complex)
        h = np.zeros((b, g.s), complex)
        if initial is not None:
            h[:] = initial
        g.commit(f, h)
    setz(m, "drive", drive)
    set_controls(m, c)


def reset_field(m, delay=0.0, erase=False):
    if not 0 <= delay <= 100:
        raise ValueError("Invalid delay")
    g = Graph(m)
    f, h = g.state()
    if g.cfg["stage"] == "Dark" and not np.any(f) and not erase:
        raise ValueError(
            "This state has already been delayed. Write again to change the delay."
        )
    f.fill(0)
    h *= 0.0 if erase else math.exp(-delay / g.p["tau"])
    g.commit(f, h)
    setz(m, "drive", f)
    g.cfg.update(stage="Erased" if erase else "Dark", clock=0, delay=delay)
    set_controls(m, g.cfg)
