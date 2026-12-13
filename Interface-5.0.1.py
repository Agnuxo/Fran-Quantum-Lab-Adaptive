# Copyright (c) 2026 Francisco Angulo de Lafuente | ORCID 0009-0001-1634-7063
# SPDX-License-Identifier: MIT
"""Quantum-Blender-lab. Editable classical wave memory in Blender."""
bl_info = {
    "name": "Quantum-Blender-lab",
    "author": "Francisco Angulo de Lafuente",
    "version": (5, 0, 1),
    "blender": (4, 5, 0),
    "location": "3D Viewport > Sidebar > Quantum Lab",
    "description": "Write, clear and probe a classical wave network on an editable mesh",
    "category": "Physics",
    "doc_url": "https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive",
    "tracker_url": "https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/issues",
}

import hashlib
import json

import bpy
from bpy.props import (
    IntProperty,
    FloatProperty,
    EnumProperty,
    StringProperty,
    BoolProperty,
    PointerProperty,
)
import numpy as np
from . import mesh as M, protocol as P, display as D, learning as L


class QL5_PG_settings(bpy.types.PropertyGroup):
    canvas: PointerProperty(type=bpy.types.Object)
    instrument: PointerProperty(type=bpy.types.Collection)
    mode: EnumProperty(
        items=[(str(i), n.title(), "") for i, n in enumerate(M.ARMS)],
        name="Links",
        default="2",
    )
    channel: IntProperty(name="Channel", default=4, min=0, max=5)
    delay: FloatProperty(name="Dark time", default=4, min=0, max=40)
    offset: FloatProperty(
        name="Phase shift (rad)", default=0, min=-6.29, max=6.29, precision=4
    )
    seed: IntProperty(name="Seed", default=12851, min=0)
    bit: BoolProperty(name="Write bit 1", default=False)
    steps: IntProperty(name="Steps", default=20, min=1, max=640)
    alternate: BoolProperty(name="Alternate palette", default=False)
    index: IntProperty(name="Vertex", min=0, max=215, default=40)
    edge: IntProperty(name="Edge", min=0, max=767, default=4)
    real: FloatProperty(name="Real", min=-2, max=2, precision=6)
    imag: FloatProperty(name="Imaginary", min=-2, max=2, precision=6)
    rate: FloatProperty(name="Coupling", default=0.3, min=-3, max=3, precision=6)
    a: BoolProperty(name="A", default=True)
    b: BoolProperty(name="B", default=True)
    c: BoolProperty(name="Carry in", default=False)
    code: StringProperty(name="Program", default=P.ADDER)
    record: StringProperty(default="{}")
    weights: StringProperty(default="")
    details: BoolProperty(name="Edit mesh values", default=False)
    compute: BoolProperty(name="Logic and learning", default=False)


def create_lab():
    """Preserve existing objects and settings in a populated scene."""
    if any(s.ql5.canvas for s in bpy.data.scenes):
        raise ValueError("This file already has a lab. Select its scene to continue.")
    if bpy.context.mode != "OBJECT":
        raise ValueError("Switch to Object Mode first.")
    if any(o.name.startswith(D.PREFIX) for o in bpy.data.objects):
        raise ValueError("This file contains a previous monitor. Start a new file.")
    if bpy.data.materials.get("QL5 / Display emission"):
        raise ValueError("The monitor material name is in use. Start a new file.")
    if bpy.context.scene.objects:
        win = bpy.context.window
        if not win:
            raise ValueError("Start from an empty scene.")
        win.scene = bpy.data.scenes.new("Quantum Lab")
    return setup()


def setup():
    sc = bpy.context.scene
    c = sc.ql5
    if c.canvas:
        raise ValueError("This scene already has a canvas.")
    obj = bpy.data.objects.new("Quantum Latent Canvas | 216 modes", M.new())
    sc.collection.objects.link(obj)
    c.canvas = obj
    obj.hide_render = True
    obj.hide_select = True
    obj.location = (0, 0, -3)
    D.build()
    execute("START")
    return obj.data


def digest(m):
    return hashlib.sha256(
        M.read(m, "rate").tobytes()
        + json.dumps(M.controls(m)["parameters"], sort_keys=True).encode()
    ).hexdigest()


def execute(action):
    c = bpy.context.scene.ql5
    if action == "BUILD":
        return create_lab()
    if not c.canvas:
        raise ValueError("Build a canvas first.")
    m = c.canvas.data
    g = M.Graph(m)
    if g.cfg["stage"] in ("Dark", "Erased"):
        if action == "STEP":
            raise ValueError("Choose Dark time before a fresh Write and Dark reset.")
        if action in ("PROBE", "SWAP", "SHAM") and g.cfg.get("clock", 0):
            raise ValueError("A previous step changed the delay. Repeat Write and Dark reset.")
    arm = int(c.mode)
    rec = {}
    bits = [c.a, c.b, c.c]
    if action in ("START", "WRITE", "RUN", "LEARNED"):
        if action in ("RUN", "LEARNED") and not arm:
            raise ValueError("Select magnitude or phase for the calibrated detector.")
        if action == "LEARNED":
            if not c.weights:
                raise ValueError("Train the readout first.")
            model = json.loads(c.weights)
            if (
                model["hash"] != digest(m)
                or model["arm"] != arm
                or c.delay != 4
                or c.offset != 0
            ):
                raise ValueError("Use the training mesh, arm, delay 4 and zero offset.")
        P.write(m, arm, c.seed, int(c.bit), c.offset)
        if action != "START":
            M.advance(m, P.times(m, 8))
        if action in ("RUN", "LEARNED"):
            M.reset_field(m, c.delay)
            if action == "RUN":
                rec = P.read_probe(m)
            else:
                ref = m.copy()
                try:
                    M.reset_field(ref, 0, True)
                    for a in (m, ref):
                        cfg = M.controls(a)
                        M.begin(
                            a,
                            arm,
                            P.probe(),
                            cfg["detune"],
                            cfg["scale"],
                            "Probe",
                            False,
                        )
                        M.advance(a, P.times(a, 4))
                    features = L.feature(
                        (abs(M.getz(m, "field")) ** 2 - abs(M.getz(ref, "field")) ** 2)[
                            None
                        ]
                    )[0]
                    score = L.predict(model, features)
                    rec = dict(
                        score=score,
                        prediction=int(score > 0),
                        feature=features.tolist(),
                        model=model,
                    )
                finally:
                    bpy.data.meshes.remove(ref)
    elif action == "TRAIN":
        if not arm:
            raise ValueError("Select an adaptive model.")
        model = L.train(m, list(range(520100, 520116)), [arm])[0][M.ARMS[arm]]
        c.weights = json.dumps(dict(**model, arm=arm, hash=digest(m)))
    elif action == "STEP":
        M.advance(m, c.steps)
    elif action in ("RESET", "ERASE"):
        M.reset_field(m, c.delay, action == "ERASE")
    elif action == "PROBE":
        rec = P.read_probe(m)
    elif action in ("SWAP", "SHAM"):
        P.phase_swap(m, action == "SHAM")
    elif action in ("XOR", "AND", "NAND"):
        rec = P.gate(m, arm, c.seed, action, c.a, c.b)
    elif action == "PROGRAM":
        rec = P.program(m, arm, c.seed, c.code, bits)
    elif action == "RESTORE":
        M.put(m, "rate", M.wiring(6)[1])
    elif action == "RATE":
        rates = g.rates.copy()
        rates[0, c.edge] = c.rate
        M.put(m, "rate", rates)
    elif action in ("FIELD", "LINK"):
        f, h = g.state()
        if action == "FIELD":
            f[0, c.index] = complex(c.real, c.imag)
        else:
            if (
                c.edge >= g.s
                or abs(complex(c.real, c.imag)) > 1
                or g.cfg["mode"] == [0]
                or (g.cfg["mode"] == [1] and (c.imag != 0 or c.real < 0))
            ):
                raise ValueError("Use a valid adaptive spatial link in the unit disk.")
            h[0, c.edge] = complex(c.real, c.imag)
        g.commit(f, h)
    elif action == "REFRESH":
        rec = json.loads(c.record)
    else:
        raise ValueError("Unknown action")
    c.record = json.dumps(rec)
    D.paint(rec)
    return rec


class QL5_OT_act(bpy.types.Operator):
    bl_idname = "ql5.act"
    bl_label = "Update adaptive canvas"
    bl_options = {"REGISTER", "UNDO"}
    action: StringProperty()

    def execute(self, ctx):
        try:
            execute(self.action)
            if self.action == "TRAIN":
                self.report({"INFO"}, "Fitted 24 detector weights on 16 paired seeds")
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}


class QL5_OT_export(bpy.types.Operator):
    bl_idname = "ql5.export"
    bl_label = "Export state as JSON and CSV"
    filepath: StringProperty(subtype="FILE_PATH")

    def execute(self, ctx):
        c = ctx.scene.ql5
        try:
            P.export(
                c.canvas.data, bpy.path.abspath(self.filepath), json.loads(c.record)
            )
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}

    def invoke(self, ctx, event):
        self.filepath = "QLC-state.json"
        ctx.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}


class QL5_PT_lab(bpy.types.Panel):
    bl_label = "Adaptive Canvas"
    bl_idname = "QL5_PT_lab"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Quantum Lab"

    def draw(self, ctx):
        c = ctx.scene.ql5
        layout = self.layout

        def button(row, op, name):
            row.operator("ql5.act", text=name).action = op

        if not c.canvas:
            existing = next((s for s in bpy.data.scenes if s.ql5.canvas), None)
            if existing is not None:
                layout.label(text="Switch to the existing lab scene", icon="INFO")
                layout.label(text=existing.name)
                return
            layout.label(text="Classical wave experiment", icon="MESH_GRID")
            layout.label(text="Creates geometry and sets the camera.")
            layout.label(text="Changes viewport and render settings.")
            if ctx.mode != "OBJECT":
                layout.label(text="Switch to Object Mode first.", icon="INFO")
                return
            button(layout, "BUILD", "Create lab in new scene" if ctx.scene.objects else "Build 6 x 6 canvas")
            return
        box = layout.box()
        box.label(text="01   Write and read")
        if "prediction" in c.record:
            try:
                obs = json.loads(c.record)
                if "prediction" in obs:
                    box.label(text="Last result    Bit " + str(obs["prediction"]), icon="INFO")
            except (ValueError, TypeError):
                pass
        box.prop(c, "mode")
        box.prop(c, "seed")
        box.prop(c, "bit")
        box.prop(c, "offset")
        box.prop(c, "delay")
        button(box, "RUN", "Write > reset > probe")
        r = box.row(align=True)
        button(r, "START", "Initialize")
        button(r, "WRITE", "Write")
        r = box.row(align=True)
        r.prop(c, "steps")
        button(r, "STEP", "Advance")
        try:
            state = M.controls(c.canvas.data)
            if state["stage"] in ("Dark", "Erased"):
                r.enabled = False
                if state.get("clock", 0):
                    box.label(text="Repeat Write and Dark reset.", icon="ERROR")
                else:
                    box.label(text="Set Dark time before a fresh reset.", icon="INFO")
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
        r = box.row(align=True)
        button(r, "RESET", "Dark reset")
        button(r, "ERASE", "Erase all")
        r = box.row(align=True)
        button(r, "SWAP", "Swap phase")
        button(r, "SHAM", "Sham")
        button(box, "PROBE", "Probe current memory")
        box = layout.box()
        r = box.row(align=True)
        r.prop(c, "channel")
        button(r, "REFRESH", "Refresh")
        box.prop(c, "alternate")
        box.prop(c, "details")
        if c.details:
            box.prop(c, "index")
            box.prop(c, "edge")
            try:
                m = c.canvas.data
                a, b = M.endpoints(m)[c.edge]
                box.label(text=f'Link {a} to {b}   {M.read(m,"rate")[c.edge]:.6f}')
                box.label(text=f'Field  {M.getz(m,"field")[c.index]:.5g}')
                box.label(text=f'Stored  {M.getz(m,"link")[c.edge]:.5g}')
            except Exception:
                box.label(text="Check the state mesh")
            box.prop(c, "real")
            box.prop(c, "imag")
            r = box.row(align=True)
            button(r, "FIELD", "Set field")
            button(r, "LINK", "Set link")
            box.prop(c, "rate")
            r = box.row(align=True)
            button(r, "RATE", "Set rate")
            button(r, "RESTORE", "All defaults")
        box = layout.box()
        box.prop(c, "compute")
        if c.compute:
            r = box.row(align=True)
            for x in "abc":
                r.prop(c, x)
            r = box.row(align=True)
            for op in ("AND", "XOR", "NAND"):
                button(r, op, op)
            box.prop(c, "code")
            button(box, "PROGRAM", "Run program")
            r = box.row(align=True)
            button(r, "TRAIN", "Fit readout")
            button(r, "LEARNED", "Classify")
            if c.weights:
                box.label(text="Weights stored in this scene")
        layout.operator("ql5.export", text="Export JSON + CSV", icon="EXPORT")


classes = (QL5_PG_settings, QL5_OT_act, QL5_OT_export, QL5_PT_lab)


def register():
    if hasattr(bpy.types.Scene, "ql5") or hasattr(bpy.types, "QL5_PT_lab"):
        raise RuntimeError("Disable the other Adaptive Canvas or Quantum Lab add-on first.")
    installed = []
    try:
        for cls in classes:
            bpy.utils.register_class(cls)
            installed.append(cls)
        bpy.types.Scene.ql5 = PointerProperty(type=QL5_PG_settings)
    except Exception:
        for cls in reversed(installed):
            bpy.utils.unregister_class(cls)
        raise


def unregister():
    del bpy.types.Scene.ql5
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
