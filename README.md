# Patex-Pypsa

The umbrella for the whole PatEx → PyPSA pipeline, built for CAN Europe's PAC 2.0
scenario (ULiège, Integrated and Sustainable Energy Systems). It holds no code of its own:
each part is a git submodule pinned at a version that works with the others.

PatEx (Climact's Pathways Explorer) sets **what has to be served**: annual demand per
country, sector, carrier and year. PyPSA-Eur decides **how**: capacities, dispatch,
imports, grids, storage and costs. The results are turned into HTML reports.

```
PatEx run ──► patex2pypsa ──► PyPSA-Eur-CANEU ──► pypsa2html
(Climact)     export the       PyPSA-Eur fork      HTML reports of
              demand bundle    run with PatEx      the solved networks
```

| Submodule | What | Branch | Upstream |
|---|---|---|---|
| [`patex2pypsa`](https://github.com/IntSusEnergySystems/patex2pypsa) | Python package `patex_pypsa`: reads a PatEx run, writes the CSV bundle PyPSA-Eur reads; checks and reports | `master` | — |
| [`PyPSA-Eur-CANEU`](https://github.com/IntSusEnergySystems/PyPSA-Eur-CANEU) | fork of PyPSA-Eur that always runs with a PatEx bundle (hooks, fork features, scenario overlays in `config/patex/`) | `master` | [PyPSA/pypsa-eur](https://github.com/PyPSA/pypsa-eur) |
| [`pypsa2html`](https://github.com/Julien2000info/pypsa2html) | HTML reports of PyPSA results, with the CAN-CLIMACT additions (branch `can-climact`) | `can-climact` | [IntSusEnergySystems/pypsa2html](https://github.com/IntSusEnergySystems/pypsa2html) |

PatEx itself is not included yet: it is Climact's model (AGPL-3.0,
[bitbucket.org/climact/patex](https://bitbucket.org/climact/patex)) and will be added as a
submodule once a fork is agreed with Climact. The PatEx dataset and PatEx run outputs are
Climact's and are never stored in these repositories.

## Get it

```bash
git clone --recursive git@github.com:IntSusEnergySystems/Patex-Pypsa.git
# or, in an existing clone
git submodule update --init
```

Each submodule is a normal repository: work, commit and push inside it as usual.

## Environments

- PatEx: Python 3.11 with `uv` (see Climact's README); needs access to the Climact dataset.
- `patex2pypsa`: depends only on pandas; install it into both environments
  (`uv pip install -e patex2pypsa`, and into the PyPSA-Eur pixi environment with
  `uv pip install --python PyPSA-Eur-CANEU/.pixi/envs/default/bin/python --no-deps -e patex2pypsa`).
- `PyPSA-Eur-CANEU`: `cd PyPSA-Eur-CANEU && pixi install` (see its `docs/README.md` for
  the configuration and the scenario overlays). Full runs need a cluster and a solver.
- `pypsa2html`: see its README.

Note: the scripts still assume the working layout of the project (`PATEX2PYPSA/PATEX_PyPSA`,
`PyPSA-Eur-CANEU`, PatEx bundles in `PATEX2PYPSA/runs/`, all side by side); the paths are
set in each repository (e.g. `patex.coupling_dir` in the PyPSA-Eur-CANEU config).

## Versions

The umbrella pins one commit per submodule. A pin moves only when the combination has been
validated (tests of each repository, a checked run):

```bash
git submodule update --remote <submodule>   # latest commit of its branch
git add <submodule> && git commit -m "<submodule>: <what changed>" && git push
```

| Umbrella commit | patex2pypsa | PyPSA-Eur-CANEU | pypsa2html | Notes |
|---|---|---|---|---|
| first pins (2026-12-29) | `8c26d8b` | `88321257` | `6ef6ff6` | model of the reference runs of 2026-12-21 (`...-imp-cc-upd`) |

## Licences

Each submodule keeps its own licence: PyPSA-Eur-CANEU as PyPSA-Eur (MIT, data under their
own licences, see its `LICENSES/`), pypsa2html MIT, PatEx AGPL-3.0. Computations ran on
the CÉCI clusters (Consortium des Équipements de Calcul Intensif, funded by the F.R.S.-FNRS
under Grant No. 2.5020.11 and by the Walloon Region).
