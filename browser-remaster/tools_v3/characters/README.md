# Characters from reference sheets

These scripts turned three four-view reference sheets (front, both sides, back) into
`nader.json`, `karim.json` and `boss.json`. The rig, face morphs and UV layout come from
the version 2 models; the head shape, body widths, clothing and textures come from the sheets.

Order: `lm.py`, `headlm.py` (face landmarks), `headfit.py` (head shape), `headtex.py a|b|c`
(head texture), `make.py a|b|c` (body fit, body texture, glasses, export), then
`view/load.cjs` and `loads.py` (loading screens). a = Nader, b = Karim, c = Chad.

They are working scripts: they expect the sheets, 4x enlarged, in `/tmp/ref` and write to
`/tmp/w`. They read the version 2 models, so check those out from commit `ee78c5d`.
They need Python with numpy, scipy, numba, OpenCV, Pillow and mediapipe, and Node with Playwright.
