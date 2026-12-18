# Validation / اعتبارسنجی

## Executed checks

- Original source suite: 200 tests passed in 62.625 seconds.
- Final source suite: **204 tests passed in 54.904 seconds**, including 4 new translation preview tests. `python -m unittest discover -s tests -p 'test_*.py'`.
- JavaScript syntax checked using Node.js (`node --check` on all app scripts).
- Real Chromium rendering with a test bridge to the actual loopback Python API: main schematic and simulated LC signal, English component search, language layout, discrimination dialog, volume scanning, slice selection, PI selection and sensitivity CSV download verified in both languages. Six real UI screenshots captured. See `tools/browser_preview.py` (developer tool; requires Playwright and Chromium; `CHROMIUM_PATH` can override executable).
- Original file comparison: no original files removed; numerical solver source unchanged. Changes to existing code are limited to `app/index.html`, `app/main.js`, `app/style.css`, `app/teacher.js` and `launcher.py` (language entry point only). New localization, docs and release files added.

## Boundaries

The original numerical tests are software tests, not physical calibration or evidence of detection depth. No actual device, hardware receiver, physical soil, native Windows runtime, native KiCad DRC or actual ngspice run has been verified for this publication. The English UI is a partial localization; some live reports, tutorials, labels and exports remain Persian. The publishing PowerShell script is based on the previously corrected publisher; it has not been executed on Windows or against the user's repository from this environment. Asset redistribution rights have not been independently verified. The original build manifest and checksum list are preserved as historical input records in `docs/original-release/`.
