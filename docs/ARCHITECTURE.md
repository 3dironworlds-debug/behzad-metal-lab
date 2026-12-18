# Architecture / معماری

The original Python source and numerical equations are retained. The application has three layers:

| Layer | Modules | Responsibility |
|---|---|---|
| Local server | `launcher.py` | Loopback HTTP, static assets, JSON API, bounded scientific solver concurrency |
| Browser UI | `app/index.html`, `main.js`, `renderer.js`, `teacher.js`, `time_lab.js`, `advanced.js`, `next_lab.js`, `*_ui.js` | Schematic, Canvas/SVG scenes, labs, forms and exports |
| Numerical engines | `engine.py`, `dc_solver.py`, `transient.py`, `detector_modes.py`, `coil_physics.py` | AC/DC, nonlinear operating point, transient and coil models |
| Scientific models | `soil_lab.py`, `scientific_lab.py`, `field_fem.py`, `em_volume.py`, `advanced_discrimination.py` | Layered medium, magnetostatic FEM, discrete MQS, equivalent-loop discrimination |
| Engineering handoff | `pcb_design.py`, `pcb_engineering.py`, `kicad_export.py`, `cad_handoff.py`, `cad_step.py`, `mechanical_lab.py`, `spice_runner.py` | Preliminary layout, analysis, CAD and external-tool integration |

`app/locale-en.json` is the editable translation dictionary. `app/locale-en.js` is its generated browser equivalent, and `app/language.js` translates visible text/attributes in English mode. The translation layer does not rewrite backend JSON, physical properties, project file names, circuit IDs, option values or solver equations. English component labels/pins are selected before schematic wrapping. The language link opens a separate session.

The classification path `/api/discrimination` computes complex VLF and transient PI signatures for a modeled target. Candidate matching and sensitivity maps are model-dependent. It is not an inverse solution or a calibrated instrument. The separate circuit solver controls circuit outputs; classification does not drive physical hardware.

For the detailed original scientific assumptions, use `GUIDE_DISCRIMINATION_V19_FA.md`, `GUIDE_EM_VOLUME_FA.md`, `GUIDE_SCIENTIFIC_EM_FA.md`, `GUIDE_PCB_ENGINEERING_FA.md`, and the other Persian guides at the repository root.
