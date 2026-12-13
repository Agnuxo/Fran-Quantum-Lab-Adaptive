[![Quantum-Blender-lab · The field goes dark and link memory survives in the classical simulation.](Quantum-Blender-lab.gif)](Quantum-Blender-lab.jpg)

# Quantum-Blender-lab

**Can an editable mesh remember a wave?** Write a bit, clear all 216 field amplitudes and send a fresh probe. The links keep a trace. Change just their phases and see which bit comes back.

**[Download the Blender add-on](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/raw/refs/heads/main/Quantum-Blender-lab-5.0.1.zip)** · [Illustrated guide, source and tests](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/raw/refs/heads/main/Quantum-Blender-lab-5.0.1-Guide.zip) · [Watch the English film · 3:32](https://youtu.be/NVo4gdWRJKI) · [Study](Report.pdf)

**Francisco Angulo de Lafuente** · [ORCID 0009-0001-1634-7063](https://orcid.org/0009-0001-1634-7063) · [MIT](LICENSE) · 5.0.1 · 13 December 2026

## Your first experiment

1. **Install.** Keep **Quantum-Blender-lab-5.0.1.zip** compressed. Disable earlier editions of Adaptive Canvas. In Blender 4.5 LTS, open **Edit → Preferences → Add-ons**, choose **Install from Disk** from the menu and enable **Quantum-Blender-lab**.
2. **Build.** Open a new General file in Object Mode. In the 3D Viewport press **N** and choose **Quantum Lab → Adaptive Canvas → Create lab in new scene**. An empty scene offers **Build 6 x 6 canvas**. Setup creates geometry and a camera, then changes viewport and lab render settings. Save a working copy first. Use one lab per file.
3. **Test.** Keep Phase links, seed 12851, dark time 4 and phase shift 0. Enable **Write bit 1**. Choose **Write → Dark reset → Probe current memory**. The result should be **Bit 1**.
4. **Change one variable.** Repeat **Write → Dark reset**. Choose **Swap phase** before probing. The detector now reads the donor bit, **0**. Start over with **Sham** instead of **Swap phase** to recover **1**. The single-button sequence starts with a new write, so use the individual controls here.

| Write a bit | Clear the field | Read bit 1 |
|---|---|---|
| [![The six modes at each site and the stored link pattern.](01-Write.jpg)](01-Write.jpg) | [![Zero field amplitudes with nonzero memory.](02-Dark-reset.jpg)](02-Dark-reset.jpg) | [![Probe power compared with a matched erased reference.](03-Probe.jpg)](03-Probe.jpg) |

| Exchange phases and read bit 0 | Run the full adder with all three inputs set to 1 |
|---|---|
| [![Donor bit zero after a phase swap.](04-Phase-swap.jpg)](04-Phase-swap.jpg) | [![The sum and carry are both one.](05-Adder.jpg)](05-Adder.jpg) |

### What changed in 5.0.1

The [updated interface](Interface-5.0.1.py) creates a separate scene when objects are present, guards against duplicate labs and shows the most recent bit in the panel. After a dark reset, Advance is disabled to keep the detector threshold consistent with the chosen delay. Set Dark time before repeating Write and Dark reset. The five [core files](qlc5/) match [5.0.0](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/releases/tag/v5.0.0) byte for byte. The original film uses the earlier research title **Fran Quantum Lab · Adaptive Canvas** and the **QLC 5** tab. In the new add-on the tab is **Quantum Lab**.

**[32 internal checks](Tests-5.0.1.json)** passed in Blender 4.5.14 LTS on Windows. The tests include all 12 gate cases, all eight full-adder inputs, three earlier scenes and all 1,092 exported CSV values against their JSON snapshot. The guide contains the test runner, source code, render gallery and instructions. Unzip the guide and open **Start-Here.html**. The simulation runs locally on CPU. It models classical waves in dimensionless units. Hardware performance and quantum advantage have not been established.

If this work helps your project, please include a visible credit to **Francisco Angulo de Lafuente · Quantum-Blender-lab 5.0.1 (2026) · ORCID 0009-0001-1634-7063**. This request is voluntary. Retain the copyright and permission notice in copies or substantial portions under the MIT license.

---

## Research archive · Version 5.0.0

The following study, installation steps and figures document the [original release](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/releases/tag/v5.0.0). Use the instructions above for 5.0.1.

![Fran Quantum Lab. Adaptive Canvas. A classical wave memory in Blender.](Canvas.gif)

## Fran Quantum Lab · Adaptive Canvas

**Can a network remember a wave after every field amplitude has been set to zero?**

This Blender experiment stores a trace in the connections between sites. Write two signals, clear every field, wait and inject a fresh probe. You can change one link, exchange an entire pattern of angles or erase the memory and compare the results yourself.

**Francisco Angulo de Lafuente** · [ORCID 0009-0001-1634-7063](https://orcid.org/0009-0001-1634-7063) · [MIT](LICENSE) · Version 5.0.0 · 12 December 2026

[Download the complete lab](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/raw/refs/heads/main/Adaptive-Canvas-5.0.0.zip) · [Blender add-on](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/raw/refs/heads/main/QLC5-Add-on.zip) · [Scientific report](Report.pdf) · [Data](detectors.csv) · [Verification](#reproduce-the-measurements)

## Watch the experiment

[Watch on YouTube · English UK](https://youtu.be/NVo4gdWRJKI) · [Browse the Blender source](qlc5/)

[![What the Wave Remembers. Watch the 3 minute 32 second documentary.](Poster.png)](https://youtu.be/NVo4gdWRJKI)

[Download the film · 3 min 32 s](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/raw/refs/heads/main/What-the-Wave-Remembers.mp4) · [English captions](English.srt) · [Transcript](Transcript.txt) · [Animation source](https://github.com/Agnuxo/Fran-Quantum-Lab-Adaptive/raw/refs/heads/main/Film-source.zip)

*What the Wave Remembers* follows the write, reset and read cycle through the measured trials. Diagrams explain the mechanism. The scatter plots use the individual detector readings. The film uses synthetic British English narration from [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), voice George, and an original instrumental score. The Blender renders show a classical simulation. No quantum hardware was involved.

## Try version 5.0.0 in Blender

1. Download and extract **Adaptive-Canvas-5.0.0.zip**. Leave the smaller **QLC5-Add-on.zip** inside it compressed. Start with **START-HERE.html** for the offline guide and interactive results.
2. In Blender 4.5.14 LTS, open **Edit → Preferences → Add-ons → Install from Disk**. Select the add-on ZIP and enable **Fran Quantum Lab | Adaptive Canvas**.
3. Open **scenes/Adaptive.blend** with Load UI enabled. Save a working copy outside the extracted folder to keep the original measurements verifiable. Press **N** in the 3D View and choose **QLC 5**.
4. Keep seed 12851, phase links and delay 4. Press **Write > reset > probe**. You should read bit 0 with a power difference near −9.95322 × 10⁻⁶. Enable **Write bit 1** and repeat. Expect bit 1 near −3.77300 × 10⁻⁵.

[See the actual Blender sidebar](Desktop.png). The package also contains **Dark.blend** for interventions and **Logic.blend** for learning and programs. Blender supplies Python and NumPy. The experiment runs offline on CPU.

## How the canvas works

![A six by six mesh with six complex field channels per site and 660 adaptive link values.](Network.gif)

The Quantum Latent Canvas uses 36 sites. Each has three frequency bands and two classical polarizations per band, giving 216 complex amplitudes. Each of the 110 spatial edges carries six complex memory values. Another 108 local pairs mix polarizations. The add-on reads and writes scene mesh attributes as the equations advance. The displayed colours never enter the calculation.

![Actual Blender stages show the field increasing and link memories changing during writing.](Write.gif)

The two inputs enter sites 6 and 24. A relative phase of zero writes one label and a half-turn writes the other. The field stores instantaneous wave amplitudes. Adaptive edges carry a separate state. The visible discs encode power up to saturation. A white hand shows the selected phase.

![A field is written, cleared and probed again with an identical input.](Reset.gif)

After 160 steps of size 0.05, all fields are set to zero. During a dark interval of length *d*, each memory value decays by exp(−*d*/2). Probe site 6 for another 80 steps. Subtract the erased twin’s power at the same detector to obtain ΔP. Time, power and coupling are dimensionless model quantities.

## The measured result

![Changing the decision threshold on the same 64 paired perturbations separates both labels.](Threshold.gif)

At delay 4, a fixed threshold returned a constant label. Scaling the threshold with the known delay separated the two classes. Each column pairs both histories under one perturbation draw. Use **T(d) = T(2) exp[−(d−2)/2]** and predict 1 when **ΔP ≤ T(d)**. This scaling approximates the nonlinear response and needs a clock.

| Condition | Fixed rule | Delay-aware rule | Minimum signed margin | Required margin |
| --- | ---: | ---: | ---: | ---: |
| Phase, delay 4 | 64/128 | 128/128 | 9.507 × 10⁻⁶ | 2.995 × 10⁻⁶ |
| Magnitude, delay 4 | 64/128 | 128/128 | 5.058 × 10⁻⁶ | 1.848 × 10⁻⁶ |
| Phase, delay 8 | 64/128 | 128/128 | 1.257 × 10⁻⁶ | 2.995 × 10⁻⁶ |
| Magnitude, delay 8 | 64/128 | 128/128 | 6.212 × 10⁻⁷ | 1.848 × 10⁻⁶ |

The [plan](plan.json) fixed the fresh panel after earlier development trials. The 64 shared paired draws are the units of comparison. Under independent draws from this model, 64 successful pairs out of 64 yield a [two-sided 95% exact interval](https://doi.org/10.1093/biomet/26.4.404) of **94.40% to 100%** for a single condition. It excludes uncertainty about model choice, device noise and multiple comparisons.

### Which part of the link carries the decision?

![Angle exchange between two histories keeps each recipient radius unchanged.](Swap.gif)

In **Dark.blend**, use **Write → Dark reset → Swap phase → Probe current memory**. Compare against **Sham**. The exchange retains each magnitude and takes the angle from its opposite history when both magnitudes exceed 10⁻¹⁰. These constructed states can lie outside normal trajectories.

![The phase exchange reverses the classification relative to the original input.](Donor.gif)

All 128 decisions followed the donor. A sham exchange preserved 128 original labels. Randomized phase gave 60/128 original labels and erasure gave 64/128. **Magnitude-only memory also passed the ordinary task.** The exchange shows that phase can steer the selected readout. Its necessity and any general advantage remain open.

### Why accuracy alone can mislead

![Delay eight leaves the predicted labels correct but places observations inside the guard band.](Margin.gif)

At delay 8, both adaptive models failed the prespecified minimum margin despite perfect classification. The guard equals 5% of the historical training gap. It has no experimentally established relationship to hardware noise. A useful next test would hide the delay and compare a self-timed readout against these clocked results on fresh draws.

## Learning, logic and feedback

![Two adaptive models recover all 64 held-out pairs using the learned readout. Static links recover zero complete pairs.](Learning.gif)

A [ridge readout](https://doi.org/10.1080/00401706.1970.10488634) fits 24 downstream power features on 16 training pairs with penalty 0.01. Both adaptive arms recovered 64/64 complete held-out pairs. The static arm recovered 0/64 pairs and 64/128 individual labels. These tests reused the detector panel.

![Measured XOR, AND and NAND outcomes and a five-gate full adder with digital routing.](Logic.gif)

All three arms, including the static control, achieved 128/128 for each gate. The phase-arm full adder passed every input on two draws, 16/16. A digital controller selects encodings, compares powers with thresholds and routes registers. In **Logic.blend**, set A, B and carry-in to 1. The default program gives sum 1 and carry 1.

![An example stream goes from odd parity to odd and then even as inputs arrive.](Parity.gif)

The feedback program reads a stored bit, computes XOR with the incoming bit and writes the result back. It passed **32/32** updates with memory and **16/32** after erasure. Eight three-bit streams on two draws share prefixes. This is a small functional test. A general memory-capacity claim would require a [different design](https://doi.org/10.1038/srep00514).

## Reproduce the measurements

![Numerical comparisons across the historical implementation and two operating systems.](Reproduction.gif)

From a clone of this repository, use Python 3.10 or later. The first command recalculates both detector rules, pair counts, signed margins and the exact lower confidence limit from [the CSV](detectors.csv) and [calibration](calibration.json). The archive contains the complete Python source, three scenes, raw measurements, analysis and test harness.

~~~console
python -B readout.py
python -m zipfile -e Adaptive-Canvas-5.0.0.zip unpacked
cd unpacked/Fran-Quantum-Lab-5
python -B verify.py
python -B audit/seal.py
~~~

To generate a new measurement with Blender on PATH, use a fresh destination.

~~~console
blender -b --factory-startup --offline-mode --disable-autoexec -t 4 scenes/Adaptive.blend --python-exit-code 17 -P examples/run.py -- --task swap --bit 1 --out ../swap.json
~~~

Read **docs/SCIENCE.md** for equations and **docs/REPRODUCE.md** for the full rerun. Check [SHA256SUMS](SHA256SUMS) before extracting. The public package preserves the 13 frozen measurement inputs. It omits the previous linear release and the private historical reference. A historical solver comparison is archived. The included scalar oracle independently checks a mesh step.

Windows x64 and Linux x64 under WSL2 repeated the paired detector tests. Only Windows ran the full adder and interactive desktop checks. Maximum detector-power disagreement was at most 4.78 × 10⁻¹⁷. The tests establish computational reproducibility within the stated scope. Independent laboratory replication, peer review, hardware feasibility and quantum advantage remain unestablished.

## Credit and reuse

Free to use, modify and distribute under the [MIT license](LICENSE). Keep its copyright and permission notice in copies or substantial portions. If you use this work in a product, class, paper or demonstration, please include this voluntary credit.

> Francisco Angulo de Lafuente, Fran Quantum Lab · Adaptive Canvas, version 5.0.0 (2026). ORCID 0009-0001-1634-7063.

[Citation metadata](CITATION.cff) · [Project and media credits](CREDITS.md). OpenAI Codex assisted with development, analysis, writing and media production. The project is independent of the organizations whose tools are used.
