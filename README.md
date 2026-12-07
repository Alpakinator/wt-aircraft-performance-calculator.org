<div align="center">
<img width="128px" height="128px" src="site/static/images/WTAPC_logo_1280.png">
<h1>War Thunder Aircraft<br>Performance Calculator.org</h1>
</div>

## [**wtapc.org**](https://www.wtapc.org) - Website for generating graphs of engine power and power/weight of all piston aircraft and thrust of all jets in War Thunder, at all altitudes.

<h3>Current features:</h3>
<ol>
<li>Piston and turboprop engine power</li>
<li>Power/Weight</li>
<li>Jet and Rocket engine thrust</li>
<li>Thrust/Weight</li>
<li>Interactive 2D and 3D graphs</li>
<li>Every game version since 1.89, kept up to date with the datamine automatically</li>
</ol>

## How the repository works

```
pipeline/   Python: turns War Thunder datamine builds into flight-model (FM) files
data/       Output of the pipeline, committed: what the website serves
  fm/fm_<version>/<plane>.json   a plane's FM, written only in versions where it changed
  names/                          plane names, version list, which version has which FM
  images/                         plane icons from the datamine
  meta.json                       newest processed game build
site/       SvelteKit website (static, deployed to GitHub Pages)
```

**Automatic updates.** `.github/workflows/update-data.yml` runs every 3 hours. It asks
[the datamine][4] whether a new game build was tagged, and if so downloads just the
parts it needs (sparse git checkout, a few hundred MB), extracts every plane's FM,
compares it with the newest stored FM of that plane, and writes only the changed ones.
Then it commits `data/` and redeploys the site. No manual step is needed.

Version policy: one entry per major update, using its newest build (a newer build of
2.61 replaces the older 2.61 entry). Dev-server updates (even numbers, e.g. 2.62) are
shown until the release that follows them (2.63) appears, then dropped.

**The website** reads everything from `data/` at build time: FM files are minified
and served from the same domain, plane lists are bundled. Visitors download one small
JSON file per plane they select; nothing else depends on how many versions exist.

## Development

Website (Node 22+):

```sh
cd site
npm install
npm run dev       # copies data/ into site/static/data, then starts Vite
npm run build     # static build in site/build
```

Data pipeline (Python 3.12+, standard library only):

```sh
python pipeline/update.py --check   # what would be processed
python pipeline/update.py           # fetch + process new builds into data/
```

Downloaded datamine files go to `pipeline/input_files/` (gitignored, safe to delete).

For a full rebuild of every version (only needed when the extraction logic changes),
put every old datamine in `pipeline/input_files/datamines/aces_<version>/` and run
`python pipeline/batch_runner.py`.

### Comparing calculated with in-game engine power

Uses [uv][11] for the extra dependencies (pandas, plotly):

1. Climb in a plane of your choice in a War Thunder test flight, at a constant IAS or TAS,
   while logging engine power and altitude with [WTRTI][6].
2. Put the log .csv file in `pipeline/ingame_power_log_files/`.
3. Open `pipeline/local_power_graph_script.py` and put the name of the log into `TEST_file_dir`.
   Choose the same plane, speed and speed type.
4. `cd pipeline && uv run local_power_graph_script.py`

<div align="center">
<img width="80%" src="docs/readme_assets/calc_vs_test.png">
</div>

The engine power logic currently used is the TypeScript in
`site/src/routes/calculator/engine_power.ts`. `pipeline/plane_power_calculator.py`
is the original, older Python version.

### Known issues - contribution appreciated:

1. P-63 A-10, A-5 and C5 engine power graphs don't match ingame engine power very well. These 3 are calculated in a unique way; engine power above critical altitude doesn't drop proportionally to air pressure drop (concave), but in a convex way, and that's difficult to model. (look for `ConstRPM_bends_above_crit_alt` function in `engine_power.ts`, it's made to distinguish them).

2. Tu-1 power is almost precise but also not exact.

3. Planes with constant pitch propeller have differnt RPMs at different speeds, and these scripts don't account for that. As a result, at low speeds those planes have more power on the graphs than in game. To resolve that propeller torque needs to be calculated and prop governor simulated.

4. Jet thrust can be incorrect.

For more information visit the [**Discord of WTAPC**][2].

### Thanks:

* [gszabi99][3] and Oshida - Providing a reliable up to date [datamine][4] of WT flight-model files, essential for the project to even exist.

* [\_avb\_][5] - Making [WTRTI][6], a tool necessary to make ingame engine power/altitude graphs. I used them as a comparison to calculated engine power during development. Without WTRTI, the project would take many more years to get to this stage.

* [Xelph][7] - Helping to set up repo and GitHub Pages of wtapc.org. Advice on website-making and propeller efficiency.

* [dogeness][8] Explaining how aero piston engines works IRL and in WT (a good read [here][9]), which helped figure out how to calculate engine power. Advice on graphs layout.

* [AdamTheEnginerd][10] - A very big inspiration to start visualizing aircraft performance.

[2]: https://discord.gg/6F7ZRk3zJG
[3]: https://github.com/gszabi99
[4]: https://github.com/gszabi99/War-Thunder-Datamine
[5]: https://github.com/MeSoftHorny
[6]: https://mesofthorny.github.io/WTRTI/
[7]: https://github.com/LFS6502
[8]: https://www.youtube.com/@dogeness/videos
[9]: https://docs.google.com/document/d/1fp7rpu-Bqh7uFjMg7sCQlMZgf6pIoJ_qfRzihc6iIB4/edit
[10]: https://www.youtube.com/@AdamTheEnginerd
[11]: https://github.com/astral-sh/uv
