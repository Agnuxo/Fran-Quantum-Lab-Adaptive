# Copyright (c) 2026 Francisco Angulo de Lafuente | ORCID 0009-0001-1634-7063
# Fran Quantum Lab | SPDX-License-Identifier: MIT
"""Flat, calibrated instrument built from geometry. No numerical path reads display objects."""
import bpy
import cmath
import math
from . import mesh as M
import numpy as np
import colorsys

# Values below are sRGB design swatches. Convert only on the rendering side.
BG = "071522"
PANEL = "102839"
LIGHT = "ECF4F7"
SUB = "98B4C4"
GRID = "294154"
DARK = "081623"
SEA = ("4ADCCD", "FFB85D")
IRIS = ("B6A0FA", "91F1AD")
BANDS = ("FE837C", "67E5AD", "68AEFF")
PREFIX = "QL5 / "


def color(code):
    vals = [int(code[a : a + 2], 16) / 255 for a in (0, 2, 4)]
    return tuple(
        (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in vals
    ) + (1.0,)


def board():
    return bpy.context.scene.ql5.instrument


def item(name):
    return board().objects.get(PREFIX + name)


def shape(name, data, x, y, z, tint):
    o = bpy.data.objects.new(PREFIX + name, data)
    board().objects.link(o)
    o.location = x, y, z
    o.hide_select = True
    o.color = color(tint)
    if data and hasattr(data, "materials") and not data.materials:
        data.materials.append(bpy.data.materials["QL5 / Display emission"])
    return o


def polygon(name, verts, x, y, z, tint):
    m = bpy.data.meshes.new(PREFIX + name)
    m.from_pydata([(a, b, 0) for a, b in verts], [], [list(range(len(verts)))])
    m.update()
    return shape(name, m, x, y, z, tint)


def box(name, x, y, width, height, tint, z=0.05, left=False):
    a = 0 if left else -width / 2
    b = a + width
    h = height / 2
    return polygon(name, [(a, -h), (b, -h), (b, h), (a, h)], x, y, z, tint)


def label(name, txt, x, y, size, tint=LIGHT, align="LEFT", z=0.46):
    d = bpy.data.curves.new(PREFIX + name, "FONT")
    d.body = txt
    d.size = size
    d.align_x = align
    d.align_y = "CENTER"
    return shape(name, d, x, y, z, tint)


def segment(name, a, b, width, tint, z=0.1):
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    o = box(name, x, y, math.hypot(dx, dy), width, tint, z, True)
    o.rotation_euler.z = math.atan2(dy, dx)
    return o


def disk(name, x, y, r, tint, z):
    pts = [
        (r * math.cos(j * math.tau / 64), r * math.sin(j * math.tau / 64))
        for j in range(64)
    ]
    return polygon(name, pts, x, y, z, tint)


def build():
    sc = bpy.context.scene
    col = bpy.data.collections.new("QL5 | Monitor")
    sc.collection.children.link(col)
    sc.ql5.instrument = col
    mat = bpy.data.materials.get("QL5 / Display emission")
    if not mat:
        mat = bpy.data.materials.new("QL5 / Display emission")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        info = nt.nodes.new("ShaderNodeObjectInfo")
        shader = nt.nodes.new("ShaderNodeEmission")
        target = nt.nodes.new("ShaderNodeOutputMaterial")
        info.location = (-440, 0)
        shader.location = (-200, 0)
        nt.links.new(info.outputs["Color"], shader.inputs["Color"])
        nt.links.new(shader.outputs[0], target.inputs["Surface"])
    cam = bpy.data.cameras.new("FQL | Orthographic camera")
    cam.type = "ORTHO"
    cam.ortho_scale = 19.2
    sc.camera = shape("Camera", cam, 0, 0, 24, LIGHT)
    sc.render.resolution_x = 1536
    sc.render.resolution_y = 864
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 8
    sc.cycles.use_denoising = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    box("surface", 0, 0, 40, 30, BG, 0)
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type == "VIEW_3D":
            v = area.spaces.active
            v.region_3d.view_perspective = "CAMERA"
            v.region_3d.view_camera_zoom = 7
            v.region_3d.view_camera_offset = (0.078, 0.0)
            v.overlay.show_overlays = False
            v.show_region_toolbar = False
            v.shading.type = "SOLID"
            v.shading.light = "FLAT"
            v.shading.color_type = "OBJECT"
            v.shading.show_specular_highlight = False
            v.shading.show_shadows = False
            v.shading.show_cavity = False

    # Each mark is display geometry only. It never feeds a measurement.
    ice = "62E8CE"
    warm = "FFBE70"
    label(
        "brand",
        "F R A N     /     Q U A N T U M    L A B                                      05",
        -9,
        4.89,
        0.205,
        ice,
    )
    label("title", "Adaptive canvas", -9, 4.27, 0.68)
    label("status", "", 8.95, 4.5, 0.36, ice, "RIGHT")
    label("sub", "", 8.95, 4.02, 0.245, SUB, "RIGHT")
    for j, x in enumerate((-5.80, 0.87)):
        box("plate" + str(j), x, -0.35, 6.45, 7.83, PANEL, 0.025)
        label(
            "section" + str(j),
            ["01    /    Field power", "02    /    Link memory"][j],
            x - 2.89,
            3.04,
            0.36,
        )
        label(
            "head" + str(j),
            ["6 MODES PER SITE", ""][j],
            x + 2.89,
            3.04,
            0.208,
            SUB,
            "RIGHT",
        )
        box("line" + str(j), x, 2.60, 5.84, 0.018, GRID)
        for i in range(36):
            a, b = xy(i, x)
            if j == 0:
                k = str(i)
                disk("bed" + k, a, b, 0.42, DARK, 0.15)
                for c in range(6):
                    angle = math.pi * (0.5 - c / 3)
                    u, v = a + 0.225 * math.cos(angle), b + 0.225 * math.sin(angle)
                    disk("field" + str(i * 6 + c), u, v, 0.113, BANDS[c // 2], 0.22)
                disk("dot" + k, a, b, 0.037, GRID, 0.25)
                box("angle" + k, a, b, 0.372, 0.021, LIGHT, 0.29, True)
            else:
                disk("socket" + str(i), a, b, 0.092, "385A6E", 0.25)
                disk("core" + str(i), a, b, 0.053, BG, 0.26)
        box("footline" + str(j), x, -3.22, 5.84, 0.018, GRID)
    for k, colorcode in enumerate(BANDS):
        disk("band" + str(k), -8.56 + k * 1.12, -3.64, 0.073, colorcode, 0.3)
        label(
            "freq" + str(k), ("0.75", "1.00", "1.25")[k], -8.40 + k * 1.12, -3.64, 0.245
        )
    label("pointer", "Hand = channel phase", -2.91, -3.64, 0.223, SUB, "RIGHT")
    for i in range(40):
        b = box("legend" + str(i), -1.95 + i * 0.049, -3.64, 0.051, 0.097, LIGHT, 0.22)
        b.color = hue(i / 40)
    label(
        "key",
        "Phase   0 to 2pi     /     width ~ sqrt |M|",
        3.80,
        -3.64,
        0.215,
        SUB,
        "RIGHT",
    )
    m = sc.ql5.canvas.data
    for j, (a, b) in enumerate(M.endpoints(m)[:660:6]):
        p, q = xy(a // 6, 0.87), xy(b // 6, 0.87)
        segment(
            "memory" + str(j),
            p,
            q,
            0.12,
            GRID,
            0.14 if abs(int(a) - int(b)) in (6, 36) else 0.11,
        )
    box("output", 6.67, -0.35, 4.67, 7.83, "112F40", 0.025)
    label("right", "03    /    Readout", 4.70, 3.04, 0.36)
    box("rightline", 6.67, 2.60, 3.95, 0.018, "325164")
    label("headline", "", 4.70, 2.12, 0.255, ice)
    label("decision", "", 4.64, 1.30, 0.86)
    label("notice", "", 4.70, 0.57, 0.239, warm)
    for j in range(5):
        y = -0.06 - 0.74 * j
        box("tick" + str(j), 6.67, y + 0.24, 3.95, 0.015, "305162")
        label("key" + str(j), "", 4.7, y - 0.10, 0.245, SUB)
        label("value" + str(j), "", 8.63, y - 0.10, 0.295, LIGHT, "RIGHT")
    label("total", "", 4.70, -3.81, 0.22, ice)
    label(
        "credit",
        "QUANTUM LATENT CANVAS     /     Francisco Angulo de Lafuente",
        -8.99,
        -4.82,
        0.235,
        SUB,
    )
    label(
        "footer",
        "CLASSICAL MODEL     /     DIMENSIONLESS UNITS",
        8.96,
        -4.82,
        0.213,
        SUB,
        "RIGHT",
    )


def xy(i, x):
    return x + (i % 6 - 2.5) * 0.995, -0.30 + (2.5 - i // 6) * 0.948


def hue(x):
    return tuple(c**2.2 for c in colorsys.hsv_to_rgb((x + 0.48) % 1, 0.68, 0.99)) + (
        1.0,
    )


def paint(record=None):
    if not board() or not item("status"):
        return
    c = bpy.context.scene.ql5
    m = c.canvas.data
    g = M.Graph(m)
    f, h = g.state()
    z = f[0]
    mem = h[0]
    ch = c.channel
    cfg = M.controls(m)
    mode = M.ARMS[cfg["mode"][0]]

    def txt(name, value):
        item(name).data.body = str(value)

    txt(
        "status",
        mode.capitalize()
        + "   /   "
        + cfg["stage"]
        + "      "
        + str(cfg["tick"]).zfill(3)
        + " steps",
    )
    txt(
        "sub",
        "216 field amplitudes      /      660 adaptive links      /      108 local pairs",
    )
    txt("head1", "CHANNEL  " + str(ch))
    for j, a in enumerate(z):
        scale = min(1.0, abs(a) / 0.24)
        o = item("field" + str(j))
        o.scale = (scale, scale, 1.0)
        o.color = color(
            (BANDS if not c.alternate else ("FDC062", "B697FC", "76EDDE"))[(j % 6) // 2]
        )
    for i, a in enumerate(z[ch::6]):
        hand = item("angle" + str(i))
        hand.rotation_euler.z = cmath.phase(a)
        hand.scale = (float(abs(a) > 1e-10), 1.0, 1.0)
        item("dot" + str(i)).color = color("EFFFFF" if i in (6, 24) else GRID)
        item("core" + str(i)).color = color("FFBE70" if i in (6, 24) else BG)
    peak = max(abs(mem))
    for i, a in enumerate(mem[ch::6]):
        bar = item("memory" + str(i))
        bar.scale.y = 0.092 + 0.91 * math.sqrt(abs(a))
        bar.color = (
            hue(cmath.phase(a) / math.tau) if abs(a) > 1e-10 else color("263F50")
        )
        if not g.rates[0, 6 * i + ch]:
            bar.scale.y = 0
    record = record or {}
    if "registers" in record:
        regs = record["registers"]
        result = "  ".join(
            k + " " + str(regs[k]) for k in ["S", "K"] if k in regs
        ) or "Bit " + str(record["trace"][-1]["prediction"])
        record = record["trace"][-1]
        tag = "PROGRAM   /   LAST GATE"
    elif "prediction" in record:
        result = "Bit " + str(record["prediction"])
        tag = (
            "LEARNED SCORE"
            if "score" in record
            else ("PAIRED DETECTOR" if "delta" in record else "LOGIC DETECTOR")
        )
    else:
        result = "Ready" if not cfg["tick"] else cfg["stage"]
        tag = "CURRENT STATE"
    txt("headline", tag)
    txt("decision", result)
    txt(
        "notice",
        (
            (
                "Distance clears guard"
                if record["distance"] > record["guard"]
                else "Below guard"
            )
            if "guard" in record
            else (
                "Ridge classifier"
                if "score" in record
                else "Live mesh   /   channel " + str(ch)
            )
        ),
    )
    rows = [
        ("Field power", f"{sum(abs(z)**2):.6f}"),
        ("Max |M|", f"{peak:.6f}"),
        ("Phase offset", f"{cfg.get('offset',0):+.3f} rad"),
        ("Delay", f"{cfg.get('delay',0):.2f}"),
        ("Seed", str(cfg.get("seed", "-"))),
    ]
    if "guard" in record:
        key = "delta" if "delta" in record else "power"
        rows = [
            ("Sensor", str(record["sensor"])),
            (key.capitalize(), f"{record[key]:+.5e}"),
            ("Threshold", f"{record['threshold']:+.5e}"),
            ("Distance", f"{record['distance']:.5e}"),
            ("Guard", f"{record['guard']:.5e}"),
        ]
    if "score" in record:
        rows[2] = ("Score", f"{record['score']:.5f}")
    for i, (name, value) in enumerate(rows):
        txt("key" + str(i), name)
        txt("value" + str(i), value)
    txt("total", "All links    " + format(peak, ".4g") + " max")
    m.update()
