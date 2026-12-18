# Behzad Metal Lab

![Behzad Metal Lab — Iron Crow](assets/social-preview.png)

**Electronics, coil physics and metal-detection simulation workbench** · v1.9.0 · Persian + English interface preview

[فارسی](README.fa.md) · [Original Persian manual](README_FA.md) · [Architecture and validation](docs/ARCHITECTURE.md) · [Screenshots](docs/SCREENSHOTS.md)

Behzad Metal Lab is a local browser-based engineering and educational laboratory, with a Python numerical backend. It supports circuit editing, simulation, virtual instrumentation, coil experiments, and preliminary electronic/mechanical design. The v1.9 lab explores VLF/PI discrimination and three-dimensional sensitivity maps from an equivalent conductive target loop model. It is **not a physical detector, underground imaging system, or fabrication-certified CAD/EDA tool**.

## What is implemented

- Editable schematic, 60 logical component types, standard reference designators, pin mapping, a component library and circuit topology review.
- Linear AC/DC modified nodal analysis, nonlinear DC operating-point analysis and transient circuit simulation; virtual oscilloscope and waveform CSV export.
- A 3D workbench and conceptual breadboard placement with wiring linked to the schematic.
- PI and VLF numerical experiments, multi-frequency comparison, coil estimates and an advanced coupled-loop PI model.
- Independent layered-soil experiments, magnetostatic tetrahedral FEM and optional NumPy volumetric magnetoquasistatic (MQS) modeling.
- v1.9 independent VLF/PI discrimination, a movable virtual coil, point responses, hypothetical-depth slice maps, candidate ranking, blind-target exercises and JSON/CSV export.
- Preliminary PCB layout, routing and DRC precheck, current/thermal estimates, Gerber/Drill and KiCad draft export, optional native KiCad CLI DRC.
- Mechanical assembly review, parametric enclosure OBJ and optional STEP import using CadQuery. Optional ngspice execution and SPICE netlist export.

## Run locally

Windows: extract the package and double-click `start.bat`. It starts a loopback-only Python server and opens your browser. The core uses Python 3.9+ and its standard library. On Linux/macOS or from a terminal:

```sh
python launcher.py
# English interface preview
python launcher.py --en
```

Use the language link in the header to open the other language in a separate browser tab/session. **Save your project before switching**; unsaved in-memory edits are not transferred. The Persian interface is preserved. The English preview translates the main static workspace, five scientific/assembly dialogs, component names, many common messages and the initial LC tutorial; some dynamically generated reports, tutorial messages, canvas annotations, project titles and export content remain Persian. The translation is display-only; numerical fields, electrical IDs and API values retain their original meaning. English search also matches translated component names.

For optional volumetric MQS and CAD features, use the existing `install_em.bat` and `install_cad.bat` on Windows, respectively. Their instructions are in the original guides. They require Internet access for dependency installation. Manufacturer datasheet links also require Internet. Optional KiCad and ngspice are not bundled. Keep the local server bound to loopback; it is not designed for deployment on the public Internet.

## Screenshots (actual UI)

These screenshots show the real HTML/JavaScript interface running in Chromium with the actual local Python solver via a test bridge. All numerical outputs are simulated, not physical measurements.

![English discrimination experiment](assets/screenshots/discrimination-en.png)

![Persian schematic workspace](assets/screenshots/schematic-fa.png)

[Full gallery in both languages](docs/SCREENSHOTS.md)

## Scientific and engineering limitations

- The v1.9 classification uses a single-loop RL forward model with known current excitation and ideal soil balancing. Numerical matching is **not a statistical probability**; overlapping signatures are intentionally ambiguous. Maps vary hypothetical target positions/depths, not measured depths or tomography.
- Soil properties are illustrative and need measurement. Real receiver electronics, full broadband soil response, irregular targets, nonlinear magnetization and measured noise are not solved by the v1.9 classifier. Circuit LED/buzzer states are separate from its classification output.
- Magnetostatic FEM and circuit simulation are separate. The optional volumetric MQS solver is a discrete model, not full edge-element FEM. PCB routing, footprint estimates, thermal checks, mechanical views and exports are preliminary, not production approval. Verify manufacturer datasheets, native DRC, electrical ratings and physical tests before building hardware.
- This edition is a development preview, not a validated instrument. No physical calibration, real audio, Windows execution or real native KiCad/ngspice workflow is certified here.

## Tests

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
```

The original suite completed 200 tests successfully in the packaging environment. See [validation notes](docs/VALIDATION.md) for the final checks and boundaries. Browser checks use a Python HTTP bridge because direct Chromium navigation is restricted in the packaging environment.

## About the Creator & AI-Assisted Development

**Iron Crow — Unity Game Developer & AI-Assisted Project Engineer**

My primary specialization is game development in Unity. I engineered this project: its concept, requirements, workflows, feature roadmap and overall direction. Coding and implementation were carried out with the assistance of OpenAI's GPT models (ChatGPT), under my direction. All the software projects in my GitHub portfolio are AI-assisted creations. The aim is to demonstrate the collaboration between human project engineering and AI-assisted implementation.

**Project engineering & direction:** Iron Crow · **Coding & implementation assistance:** OpenAI GPT / ChatGPT

This is an independent project, not an OpenAI product or endorsement.

## License and asset rights

See [LICENSE-NOTICE.md](LICENSE-NOTICE.md). Public release requires confirmation of the code license and rights to redistribute the bundled assets. MIT, if selected, applies to owner-licensed code and documentation only, not third-party material.
