# Car vs Gang: Port Safir (browser version)

These are the exact files of the version published at the game link on 25 December 2026.

## Run it
    python3 -m http.server 8000
Run that inside this folder, then open http://localhost:8000 in Chrome. There is no build step. Opening `index.html` by double-clicking does not work.
Options: `?q=low|high|ultra`, `?scale=0.75`, `?fps`.

"Play with a friend" uses the live room of the published Claude page, so it does not work from a local copy.

## Code
`index.html` page and menus. `src/main.js` start-up, `src/game.js` missions, AI and cutscenes, `src/physics.js` cars, `src/people.js` characters, `src/net.js` multiplayer, `src/lines.js` dialogue, `src/loadscreen.js` loading screens, `src/render.js` graphics, `src/world.js` and `src/world/` the city, `src/audio.js` and `src/voice.js` sound.
`assets/*.json` hold the 3D models (GLB files in base64) and `assets/voice.json` holds the recorded lines (MP3 in base64).

## Older tools
`tools_v2/` holds the scripts that built the models, textures and voices for the previous version. The newer scripts for this version's city, townspeople, updated heroes and accented voices were not saved. The game does not need any of them to run.

## Licences
See `LICENSES.txt`. The fuel can and four wall and ground textures have no recorded licence: replace or clear them before a public release.
