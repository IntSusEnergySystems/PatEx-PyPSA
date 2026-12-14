# TODO

Backlog of the PatEx → PyPSA-Eur soft-link. Open questions (`Qn`) are in
[OPEN_QUESTIONS.md](OPEN_QUESTIONS.md), reasons per sector in the fork's `docs/<sector>.md`,
history in [CHANGELOG.md](CHANGELOG.md). Update this file at the end of every task: tick,
add, or move items to "Done" with the commit.

> Session handover (state, runs, decisions waiting): `../private_notes/NEXT_SESSION.md`
> (outside git). Code audit of 2026-11-12: `../private_notes/AUDIT_2026-11-12.md`.

## Next

- [ ] **T47 Domestic gas netback** (user, 2026-12-14; fork `1a64f059`,
  `import_limits.domestic_gas_netback: 1.0` in `config.patex.yaml`, fork `docs/energy.md`
  "Domestic gas netback"; ACER tariffs in fork `data/gas_import_tariffs/`, untracked, not
  on Lemaitre4 and not needed there). Not yet run. Check at the next run: log line
  `domestic gas netback 1.0 EUR/MWh on ... gas production generators`; EU gas production
  vs caps (2030 -ens-oil: 243 of 360 TWh; RO 57 / 136, DK 30 / 48); RO -> BG and DK -> DE
  flows. With it, the field capacity fit (user 2026-12-14, fork `domestic_gas_capacity_fit`):
  log lines `domestic gas capacity HU: 156 -> 1918 MW`, `HR: new ...`; check HU / HR
  production reaches their caps (2030: 16.8 / 3.5 TWh) unless imports are cheaper there.
- [x] **T46 Country pages of the onshore wind ladder page** (user, 2026-12-14; after
  pypsa-wal's Walloon onshore-wind dashboard): clicking a country of the ladder page
  (artifact https://claude.ai/artifact/3Rh4iaXF67Vu6VHmybbrYf) opens `#<ISO2>`: map of
  the first rule excluding each piece of land, eligible land, placed turbines, land
  funnel, regions with their rules. Fork `497e9223` (`--save-reasons`), `4f5160e8`
  (`country_maps.py`, README "Country pages"). Ladder rerun on Lemaitre4 (jobs
  8281322-324, inputs copied from nic6 `onwind_wt` by job 157070): identical to v13 in all
  283 regions. Results `workflow_onwind_eu/results/ladder_v13r` (local + Lemaitre4).
- [x] **T45 Phase-out chart of imported gas and oil** (user, 2026-12-14; Supply page,
  every report from now on): pypsa2html `230e9d2` (D31 `87ef97b`), this repo's
  `build_statistics_2025.py` (full or `--phaseout-only`), fork `docs/reporting.md`.
  Published 2026-12-14 on -ens-oil, reference-green_import, reference-no_green_imports
  (Lemaitre4 `jobs/report_phaseout.sh`, jobs 8281317-319, 30 s, 6.2 GB; renamed copies =
  `sed` of the run name, as the 12-12 ones). Figures: FINDINGS 2026-12-14.
  Revised and republished the same day (net per group, oil security chart; jobs
  8281615-617). Domestic band = the run's production, not the cap (user; pypsa2html
  `e7b6caf`, jobs 8281662-664, republished). HU / HR capacity gap: T47.
- [ ] **Run `…-pkl1203-hpt-tb-ens-oil` on Lemaitre4** (user, 2026-12-09; fork `57e79c83`,
  overlay `s2-enhanced-downscale-nr-eu28-3h-2040-dc-pkl1203-hpt-tb-ens-oil.yaml` after the
  -hpt-tb stack, before `lm4-eu28-3h-solve-32c.yaml`; local dry run 184 jobs, all under
  the new name): bioenergy = PyPSA-Eur potentials (`patex.bioenergy: pypsa_potentials`),
  phase-out from Eurostat 2023 (`bio_phaseout_base_year`), DEA biogas costs
  (`biogas_costs: dea_v0015`), EU oil depletion (`data/oil_production_projections.csv`).
  Solved 2026-12-09 (prep 8264862, solve 8264863, 6 h 19), optimal, copied back, ledger
  clean, option log lines found (biogas costs checked in `costs_<h>_processed.csv`:
  process_cost_data writes an empty log). Report built (job 8266124, 9 min 42, 9.7 GB;
  273 pages, 0 failed) and published 2026-12-10: https://caneurope.squoilin.eu/pypsa_results/patex-s2enhdsnr-eu28-bz-2040-3h-2023-shift-bio-dc-pkl1203-hpt-tb-ens-oil/index.html.
  Networks corrected for the export share on the production cap
  (`correct_export_share.py`, 2026-12-10, surplus basis and shares by destination;
  Norway's net oil to the EU 239 / 200 / 165 -> 629 / 483 / 365 TWh); the `csvs/` of
  make_summary keep the uncorrected values.
  Rerun with the surplus basis launched 2026-12-10 as `-ens-oil-sur` (fork `86835510`,
  prep 8268261, solve 8268262): validate, copy back, report.
  `-ens-oil-sur-imp` (fork `d8924bda`: import prices per horizon, H2 / NH3 imports
  uncapped, biogas costs in EUR2025; fork `c7d9bfcd`): prep 8268348, solve 8268349;
  validate (import prices in the prepare logs, biogas costs in process_cost_data, H2 / NH3
  import volumes), copy back, report.
  `-ens-oil-sur-imp-al` (import prices aligned) and `-ens-oil-sur-noimp` (no green-molecule
  imports, `sector.imports.enable: false`): solved 2026-12-12, optimal, ledger clean,
  reports published as `reference-green_import/` and `reference-no_green_imports/`.
  `-ens-oil-sur-imp-cc` (import prices with a cost of capital per exporting country,
  replaces -imp-al; user 2026-12-14): launched on Lemaitre4 (fork `07d431a0`,
  `jobs/launch_ens_oil_sur_imp_cc.sh`: prep 8281619, solve 8281620);
  Sensitivity `-imp-cc-{m20,m10,p10,p20}` (H2 and NH3 import prices -20 / -10 / +10 / +20 %,
  user 2026-12-14): launched on Lemaitre4 (job ids in NEXT_SESSION); validate each (prices
  in the prepare log), copy back, table of imports / domestic H2 / NH3 / cost vs price.
  `-imp-cc` at 2h (user 2026-12-14): launched on Lemaitre4 (prep 8281701, solve 8281702).
  1h: not launched, memory per Gurobi thread above Lemaitre4's 6 GB per core (user to decide). validate (prices in the
  prepare log: H2 162.2 / 146.9 / 131.7, NH3 184.4 / 168.9 / 153.3), copy back, compare
  with -imp-al and -noimp, then publish its report as `reference-green_import/`.
  Left: -sur-imp's validation (prices in the logs) was not redone; its online report removed.
  Left: the -hpt-tb report lacks the new electrification chart and the line-style
  change of the self-sufficiency chart, and the `Europe` region of the supply page
  (needs `Europe` in its `supply_regions` and its `statistics_2025.csv` redone with
  `--supply-only`; then rebuild its key_figures + supply pages if wanted).
  Checks: logs `Bioenergy (patex.bioenergy: pypsa_potentials)`, `Bioenergy base year
  2023` (build_biomass_potentials), `Biogas costs (DEA v0015` (process_cost_data),
  `production projections <h>` with DK / NL / IT... oil factors; biogas used before
  2040?; solid biomass use vs the old cap; EU oil domestic vs cap; ledger. Then rebuild
  only the changed report pages (supply, key figures) and compare with -hpt-tb; the
  supply page now has the per-fuel-group self-sufficiency lines (pypsa2html `f7457e8`).

- [ ] **Bound the pool tie-break variables** (fork `solve_network` pool_terms): x, y have
  no upper bound, only the 0.2 EUR/MWh penalty; with crossover off the barrier can stop
  with them large: -ens-oil 2030 objective 534.6 vs dual 501.4 bn (gap 6.6 %), network
  cost 501.5. Fix: upper bound = the pool's yearly supply, or report the network cost.

- [ ] **Check at the next run: oil / coal pool tie-break** (fork `solve_network`, user
  2026-12-07, option a): log line `import_limits: transit tie-break on the oil pool
  flows`; in the imports page CH / GB world-market oil = their own consumption, EU oil
  from modelled regions = NO's (and GB's) production only (the 2035 CH routing gone).
  Run `…-pkl1203-hpt-tb` launched on Lemaitre4 2026-12-07 (prep 8260596, solve 8260597).
  Both solved 2026-12-08 (optimal, 3 horizons; tie-break log line in -hpt-tb only).
  -hpt corrected afterwards (`scripts/correct_pool_origin.py`, 2026-12-08): imports
  table = -hpt-tb's. Left: imports page of -hpt-tb, reports of both runs.


- [ ] **Next session first: retry the EEA downloads** (EEA servers down on 2026-12-02,
  user): (1) IED / E-PRTR / LCP dataset v16 (LCP energy input per plant, check the
  metadata PDF for a per-fuel split first) for T41, into fork `data/ccs_point_sources/
  eea_industrial_reporting/` + README; (2) HNV farmland 2012 raster (100 m, 69.6 MB) for
  the ground-PV per node (fork branch `feature/ground-pv-atlite-2`), into the fork's
  `data/` + README and a copy on Lemaitre4; links that worked before and fallbacks in
  `private_notes/ground_pv_atlite/STATUS.md`. Through a Haiku subagent.
- [ ] **T44 Decentral heat pumps** (user, 2026-12-03, `comments_report` "too many heat
  pumps in 2030"): implemented on fork `develop` `a4eadcf8`, **not yet run** (fork
  `docs/buildings.md`): `patex.heat_pump_cap` (per PatEx country, decentral heat-pump heat
  ≤ bundle `heat pump heat`) and `patex.heat_pump_profile` (output ≤ p_nom × bus heat
  load / peak). **Every bundle needs a re-export** (`prepare_sector_network` stops without
  the column): levers2 done 2026-12-03; S2 / S2-enhanced bundles (downscale branch) must
  carry `heat pump heat` per country and come from the new `patex/S2*.pkl`. At the first
  run check: log lines `patex.heat_pump_cap:`, `patex.heat_pump_profile:`; duals
  `heat pump limit <ct>`; decentral heat-pump heat vs the bundle; boiler use; gas duals.
  Gas caps (option D of the diagnosis): fossil import caps removed (fork `e41915cb`,
  `import_limits.uncapped_imports`, `patex_domestic: eurostat`, user 2026-12-03); at the
  first run check the CO2 dual in 2030, the `domestic limit gas <ct>` duals, EU / GB /
  NO field use (tie-break order), gas use by sector and the heat-pump share. National
  2030 gas forecasts for NL, RO, IT, DK, HU, IE (fork `37ebf571`). Open: (a) DE / PL
  forecasts (BVEG has none; Gaz-System KDPR / KPEiK not downloadable), RO Neptun Deep
  plateau (chart 6.7 vs text 8.16 bcm/a); (b) build-rate limit (EHPA sales) if
  heat-pump capacity stays high.
  First run (2026-12-06, S2 / S2-enh pkl1203, Lemaitre4): cap works (binding in every
  country by 2040) but resistive heaters took the heat PatEx leaves on boilers (private
  FINDINGS). **Option A implemented** (fork, `patex.heat_electricity_cap`, on in
  `config.patex.yaml`): decentral heat-pump + resistive electricity ≤ PatEx's space /
  water heating electricity per country. Run on S2-enh (2026-12-07, `…-pkl1203-hec`):
  validated (ledger, CO2 = cap), cap binding in most countries by 2035; resistive heat
  falls, gas boilers and the CO2 price rise, buildings CO2 moves towards PatEx, part of
  the cut shifts to industry capture (private FINDINGS "Option A run"). Open for Julien:
  keep it (rerun S2 with it) and build the -hec report.
  Method B (user, 2026-12-07): heat-pump cap from the market trend (fork `491d05c4`,
  `patex.heat_pump_cap_source: trend`, rule `build_heat_pump_trend`; EHPA stock +
  Eurostat ambient heat, logistic, one EU rate; floor LV HR LU HU) + resistive heaters
  at today's electricity (`patex.resistive_heat_cap`, fork `2c95c042`). Run `…-pkl1203-hpt`
  (heating electricity cap off) on Lemaitre4, solve 8259340; then validate and compare
  with the no-cap and -hec runs, build the report. Known gaps (fork `docs/buildings.md`):
  existing heat-pump stock from JRC-IDEES 2023, not reconciled with the trend start (PT,
  BG, GR stock above the 2030 cap: minor, user 2026-12-07); DK resistive cap 0.
- [ ] **T43 Fossil supply of GB / NO** (user, 2026-12-03, `comments_report` "molecules
  from non-EU modelled countries"): implemented on fork `develop`, **not yet run** (fork
  `docs/energy.md`, "GB / NO supply"): Norway's fields on an offshore hub feeding its
  export pipelines (`a4bdccd6`; the Gassco entries were free supply from outside); GB /
  NO production caps per horizon from NSTA (Oct 2026) and the Norwegian Offshore
  Directorate (forecast to 2035, Resource report 2026 Base scenario to 2050, `d49de2c0`);
  0.1 EUR/MWh tie-break for GB / NO production; H2, methanol and NH3 traded between the
  EU and GB / NO / CH outside the import caps (`23c3acf7`, user; pypsa2html `e8e118a`:
  cap use follows it, flows still reported). Fossil import caps removed by the T44
  session (`uncapped_imports`). At the first run check: log lines `norway_gas_hub:`,
  `production projections <h>`, `outside production discount`; flows on the `gas
  pipeline NO offshore -> ...` links; `domestic limit gas NO / GB` duals; the imports
  report, incl. the new "of which green" columns (pypsa2html `5768ebf`). GB / NO oil
  flowing into the EU <= 2023-2024 share of their production (NO 0.735, GB 0.771,
  `export_shares`, fork `3e12aeb3`; check `GlobalConstraint-export share oil <ct>` and
  its dual). Open: (a) Norway -> UK crude is inside that share (no UK imports by partner
  after 2020 in Eurostat; SSB 08801 / DUKES 3.8 if it matters); (b) GB coal stays at
  Eurostat 2019.
- [ ] **T41 Size cap on combustion capture** (user, 2026-12-02; fork `docs/energy.md`,
  "Carbon capture options"): cap `urban central solid biomass CHP CC`, `waste CHP CC`,
  `renewable waste CHP CC`, `solid biomass / gas for industry CC` and the non-kiln part of
  `industry waste fuel CC` (bundle `waste fuel emission kilns`) per country at the share
  of the activity in installations above a size threshold. Sourcing 2026-12-02: IEAGHG
  TR 2024-03 ("small scale" = industry sites up to 0.1 Mt CO2/a, power up to 100 MWe; no
  hard cut-off); site data downloaded: Hotmaps industrial sites, JRC-PPDB-OPEN (fork
  `data/ccs_point_sources/`, not unpacked yet); still needed: EU ETS verified emissions per
  installation and fuel: **EEA Large Combustion Plants data (energy input by fuel per plant
  >= 50 MWth)**, not the EU ETS file (ETS verified emissions count biomass CO2 as 0 and have
  no fuel split). **Threshold 0.1 Mt CO2/a per installation (user, 2026-12-02)**, fuel CO2
  incl. biomass; sensitivity run at 0.5 Mt/a (size of the flagship projects). Cap per
  country and fuel = fuel in plants above the threshold / country's use of that fuel.
  Then a run with the new bundle (levers2 re-exported 2026-12-02 with `waste fuel emission`).
  **Blocked 2026-12-02: EEA servers down (503)**; retry the IED / E-PRTR / LCP dataset
  (v16, LCP 2016-2024; check first in its metadata PDF that the LCP energy input is split
  by fuel). Checked meanwhile, not sufficient alone: Hotmaps industrial sites (ETS 2014
  CO2 per site, biomass counted 0, fuel demand without fuel split, energy-intensive
  sectors only) and JRC-PPDB-OPEN (ENTSO-E units, electric capacity only, no CHP heat).
- [ ] **Reports: "2025 statistics" column** (user, 2026-12-02; fork `docs/reporting.md`):
  done for the EU28 S2-enhanced report (key figures, capacities, emissions, final energy).
  Open: (a) where Ember and the base-year fleet differ by more than 5 % (gas −22 %,
  bioenergy −61 %, coal by country, hydro): Julien to decide network vs Ember for those
  groups; (b) batteries: done 2026-12-02 (every country, energy and power, from the fork's
  `existing_batteries` data; −90 % report rebuilt, the −98 % ones by the other session); (c) add the column to the NWE / levers2 report when rebuilt; (d)
  reruns with `existing_lifetime` (gas 37 years) change the 2030 starting fleet: next
  EU28 runs; (e) EU imports page (2026-12-09): code done (`supply.region`, below);
  rebuild the published reports with it.
- [ ] **Report layout of 2026-12-09** (user): no bidding-zone pages (not even built:
  pypsa2html `output.real_node_pages: false`, district-heating price sections off), the
  imports page only for the EU region (`page_nodes`, `features.supply_regions`), domestic
  molecules split per vector, primary-energy block removed, 2025 statistics column
  (Eurostat; fork `docs/reporting.md` "EU imports and self-sufficiency"). Code and
  tests done (pypsa2html `0ff174f`). Published 2026-12-09 for the latest report only
  (`…-pkl1203-hpt-tb`, user: "only build for the latest report"; its 322 bidding-zone
  files and its 29 old country / ALL `supply` pages deleted online). Other runs keep the
  old layout. The server sends no Cache-Control: browsers showed the old pages (user,
  2026-12-09); hard reload needed after a republish.
- [ ] **Rerun after audit #8 + nuclear placement fix**: EU28 3h −80 % 2040-only with audits
  #11–#21 validated 2026-11-23 (jobs 106466 / 106467; ground-PV caps bind in every
  country: to review with Julien). Still to run: EU28 −80 % 2030 → 2040 (24h, 3h), now
  also with the nuclear fleet without the 4-year rule (fork, 2026-11-23: 2040 +24.7 GW)
  and the IEA NZE shipping mix (`patex.shipping_override`, 2026-11-23; check the log line
  `patex.shipping_override`, the ledger's shipping rows and shares, NH3 / gas balances).
- [ ] **Base-year run 2025** (`config/config.existing2025.yaml`): solved twice
  (2026-11-24, figures in private FINDINGS). Open: (a) Germany still runs more hard coal
  than lignite (uniform LP, no must-run / start-up costs; ERAA lignite price is a full
  cost); (b) generation by fuel vs 2025 statistics (Eurostat / ENTSO-E) not yet compared;
  (c) road CO2 −10 % and buildings +8 % vs inventory 2024: check energy totals 2023 vs
  2024/2025; (d) heat shedding 2.8 TWh (PL, CZ, IT: 2012 stock).
- [ ] **S2 / S2-enhanced per country: three methods compared in parallel** (user,
  2026-11-30), one branch, worktree and session each; the chosen one merges into
  `develop`, the others stay as archived branches:
  - T38 driver-based split: `feature/eu-downscale`, worktree `../PATEX_PyPSA-downscale`;
  - T38b shares of the PAC country runs: `feature/eu-downscale-pac` (on top of T38),
    worktree `../PATEX_PyPSA-pac`;
  - T39 fitted country levers: `feature/lever-fit`, worktree `../PATEX_PyPSA-levers`.
  Rules: shared fixes on `develop` first, then `git merge develop` in each branch; a
  method branch adds only its own files; TODO/CHANGELOG entries of a method written when
  it merges; handovers `../private_notes/NEXT_SESSION_{downscale,pac,levers}.md`; runs
  `runs/<S>-{downscale,pac,levers}`; fork overlays `config/patex/<s>-<method>-eu28-3h-co2-90.yaml`
  (fork `f9f98b72`). Backup of `develop` before the split: `backup/develop-2026-11-30`.

- [ ] **Temperature shift** (`patex.temperature_shift`, +0.3 / +0.7 °C on the 2023 weather
  year): check against the IPCC AR6 Atlas (Western & Central Europe, SSP2-4.5,
  2021–2040 / 2041–2060 vs 1995–2014), possibly seasonal shifts.
- [ ] **T5 Push**: only with the user's written consent in the chat (last pushed
  2026-11-23, user's go; fork `develop` merged into `master` locally 2026-11-27,
  `06d009cb`, not pushed).
- [ ] **Audit #6 proxies** (borrowing accepted, user 2026-11-18): BE (NL), LU (DE), NO
  (FI), HR (AT, HU), BG (GR, HU), LV (LT, EE) still borrow a similar country's share.
  Replace with national data if found; BE first (ground cap binds): IEA PVPS NSR
  Belgium 2024 PDF, Flanders VEKA/VREG and Brussels; NO: NVE solar statistics by type.
- [ ] **Audit #7, pending** (Julien, 2026-11-18): bio self-sufficiency (no bio imports,
  no DAC) infeasible at −90 % in 2040: EU28 3h shed run 104850 lacks about 337 Mt CO2 of
  carbon-neutral carbon (FINDINGS); −80 % feasible. Expected to be solved by Climact's
  new PAC 2.0 scenario (T6): rerun with it before deciding on e-fuel or bio imports.
- [ ] **EU28 reports**: 24h −80 % published (pypsa2html `d07a772`); 3h −80 % (job 104849,
  validated: 2920 snapshots, ledger = 24h run, CO2 = cap; FINDINGS) report to build and
  publish next to it. −90 % shed run (104850): diagnostic only, no report.
- [ ] **Re-solve with carbon coherence** (fork `2661e840`, 2026-12-01): one CO2 intensity per
  fuel on every link (electrobiofuels / BtL uptake, brownfield vintages). Published
  S2 / S2-enhanced runs and the 2050 slack runs predate it; rerun when Julien says (with
  his planned data changes or before).
- [ ] **Sankeys from the model only** (Julien, 2026-11-18): done for CO2, EU pools,
  biomass, gas, hydrogen, ammonia, crude oil, nuclear, decentral heat by sector
  (pypsa2html D26). Deliveries to final use are the sum of the final uses (pass-through). Julien sends
  further report remarks piece by piece.
- [ ] **Rerun after the nuclear placement fix** (fork `c1adfc33`): reference NWE run
  (Torness), EU28 runs (Asco, Vandellos on Mallorca); bundle to nic6 first.
- [ ] **CH waste-to-energy**: 0 in the model (Eurostat has no Swiss input of waste to
  power and heat); use BFE statistics if CH matters (EU28 runs).
- [ ] **NO onshore potential** (audit #15): proxy Sweden (115.5 GW); replace if NVE
  publishes a national technical potential.
- [ ] **Rerun after audits #11–#21**: bundle (new `patex_co2_weights_{h}.csv`) and both
  repos to nic6; ledger (per-country rows now, refinery per output), log lines `CO2
  intensity over`, `extension investment`.
- [ ] Sensitivity (audit #9, optional): electricity distribution efficiency calibrated to
  PatEx's grid-loss rate minus the modelled transmission losses (upstream: 0.97;
  modelled losses well below PatEx's, `FINDINGS.md`).
- [ ] **Report of the reference run** (pypsa2html, 3h for published results: the 24h
  resolution removes batteries and distorts solar, `REPORT_REVIEW.md`), then publish.
- [ ] **Data centres run** (`patex.data_centers`, fork 2026-12-01, off by default): enable
  in the next EU28 run and compare with the same run without (capacities, CO2 price, gas,
  system cost, DK / NL / PT); check the log lines `patex.data_centers` and `PatEx data
  centres <ct>` and the ledger rows `data centres` / `base load`. Open points Q26; final
  TYNDP 2026 edition to swap in when published (`scripts/data_centres_tables.py`).
- [ ] Options for later runs: cold-year sensitivity (2010) for heating peaks; NESO embedded
  wind and solar to correct GB's hourly shape (NESO National Demand excludes them);
  national production data for fallback countries' industry (NO aluminium, alumina).

## Open choices for Julien



- **Report data structure, follow-ups** (user's `comments_report`, 2026-12-03; done:
  net CO2 view, electricity uses, Sankey heat node, see CHANGELOG):
  (1) **When the EEA / UNFCCC sites are back** (user, 2026-12-03: official tables, no
  estimate): 2025 biogenic CO2 per sector for the gross CO2 chart, from the official
  inventory tables (CRT Table 1.A(a), biomass CO2 per sub-category, 2024; EEA "National
  emissions reported to the UNFCCC and to the EU GHG Monitoring Mechanism" or the UNFCCC
  2026 CRT submissions / GHG Locator; first check the variable list for a per-sector
  biomass memo item). Eurostat `env_air_gge` has only the total (CRF1D3, fork
  `data/statistics_2025/inventory/`). Then: biogenic CO2 per sector + credit row in
  `scripts/build_statistics_2025.py` (`indicator.ghg_sector`, model sector mapping),
  totals checked against CRF1D3; the net chart keeps the inventory rows. Download through
  a Haiku subagent into fork `data/statistics_2025/inventory/` + README;
  (2) transmission costs, existing grid at its tariff cost (done 2026-12-03, see
  CHANGELOG): Sweden's near-zero 2025 tariff (congestion income?) and the base-case
  lower bound (Belgium 0.84 bn€ against Elia's 1.55 bn€): check against TSO allowed
  revenues where regulators publish them (fork `docs/reporting.md`, "Open"); system
  services stay in the counted line (Julien, 2026-12-03); (3) rebuild and republish the
  reports, running `scripts/build_network_costs.py` after the statistics (coordinate with
  the other report sessions).

- **Onshore wind cap** (fork `975bab3a`): national-law variant v13 used as the cap after
  2030 (Julien, 2026-11-27; `data/onshore_wind_potential_national_v13.csv`, = ladder step
  D). Open: rerun the model with it; restriction ladder A-F published (page
  `workflow_onwind_eu/ladder_page/`); secondary-source distances to confirm (IT, RO, LT
  height definition, HE repeal, SH metres, Spanish regions); slope vs southern ridge
  turbines; unmapped FI / EE / DE defence zones, reindeer areas, aree idonee, CLC 2018.
- **Ground PV potential** (fork `850f028c`): landscape designations (IUCN V: DE
  Landschaftsschutzgebiete, FR PNR, UK national parks) out (now) or eligible
  (`--keep-landscape`); Flanders' note and IE's CAP25 split in official texts; KBA (data
  on request). Per-node split in atlite: fork branch `feature/ground-pv-atlite-2`
  (`92863f08`, on develop `8e7026fe`, worktree `../../gpv_wt`), with a TEMPORARY farmland
  scaling to the national CSV while the EEA HNV raster is unavailable (EEA outage, user
  2026-12-02). Next: WDPA gpkg + prep job on Lemaitre4, compare the log line with the
  CSV, merge; raster back when EEA is. State: `private_notes/ground_pv_atlite/STATUS.md`.
  Open (Julien, 2026-12-02): anchor the farmland shares (national PV targets, existing
  ground PV per km² of farmland in leading regions; map the soil-class bans of CZ, SK,
  PL, HU); brownfield and corridor share per CORINE class (mines and dumps up, industrial
  units overlap roofs); density sensitivity 1.0 vs 1.4 ha/MW; GB share (cap ~3× the
  Solar Roadmap 2030 target); FI / SE former peat-extraction land as eligible.
- **Rooftop PV**: policy floor (option A); later per-building JRC GeoPackages instead of the
  population split; deployable share as a sensitivity; GB national data.
- **Grid costs**: reporting layers (existing grid, intra-country transmission) per country;
  WACC of DE, FR, NL, DK, NO, LU from the primary decisions.
- **Supply limits**: T29 stricter use of PatEx's domestic "production" once PAC 2.0 is
  checked (now: the part above today's Eurostat production is added to the import cap);
  electricity imports into the EU uncapped; electricity self-sufficiency per country if
  CAN wants it (Q16).
- **CO2 storage (T32)**: refresh `data/co2_storage_projects.csv` from the IEA 2026 file
  (IEA account, `--xlsx`); CO2 network to the coast inside a country not costed.
- **Nuclear (T34)**: new build (CAN, Q16); Belgium's legal end date after the 2025 repeal
  (2035 kept); Sizewell C once under construction in PRIS; long-term-operation cost.

### System constraints from PyPSA-Wal (decided 2026-11-05; general, every country)

Each as an option with its data retrieved online (rule + source + date in the fork's
`docs/`), never hand-written per country. Reference code: `../../TIMES2PYPSA/pypsa-wal`.

- [ ] **T28 National CO2 caps** (with T11), EU cap kept as an option (PyPSA-Wal
  `add_co2limit_country`). Trap: carriers on EU-level buses (oil, methanol, kerosene,
  shipping, naphtha) carry their bio / synthetic credit at EU level; decide where the bio
  credit is booked (T35 does it in reporting only). Data: national targets (CAN) or PatEx.
- [x] ~~T33 Build-rate limits~~: not wanted (user, 2026-11-18): the build-up after 2030 is
  a result meant to inform the political level about the rates needed.
- [ ] **Report: implied build rates**: yearly additions per country and technology
  2030→2040 (and →2050) against each country's historical record (IRENA), in the report.

## Waiting for Climact / CAN

- [ ] **T6 PAC 2.0 lever file** → `runs/pac2/patex/levers.json` (runs use levers = 2 so far).
- [ ] **T7 Farm bioenergy (Q9)**, **T8 naphtha (Q3)**, **T9 aviation / navigation
  boundaries (Q5)**, **T17 district heating trends (Q11)**, **T22 chlor-alkali H2 (Q12)**,
  **T23 plastics end of life (Q13)**, **Q14 / Q20** methanol and ammonia, **Q22** heat-pump
  COP and ambient heat.
- [ ] **T11 Scenario settings (Q16)**: CO₂ target (EU or national), nuclear, CCS, import
  limits. The relative cap's 1990 baseline is the inventory (CO2 only): make the model's
  total comparable (fork `docs/energy.md`): carbon missing from the physical count
  (blast-furnace gases, refining of exported products), PatEx's CO2e (process emissions)
  vs CO2-only baseline. Done (audit #10): CRF 1.A.1.c, 1.B, 3.G/H as fixed emissions.

## Later

- [ ] **T40 EV flexibility per country**: the default (Elia High Flex extrapolated,
  2026-12-01) is Belgian for every country. Candidates, sources in
  `private_notes/ev_research/EV_SOURCES_2026-12-01.md`: (a) scale the 2030-2035 market
  share per country with ACER-CEER 2026 smart-meter and dynamic-contract shares
  (convergence by 2040, EU smart-meter minimums); (b) per-country plugged-in shape from
  RAMP-mobility / Euro-Calliope (Zenodo 6579421, CC BY 4.0) rescaled to Elia's levels, or
  Elia's hourly availability table (PyPSA-Wal E10); (c) V2G share as a sensitivity (RTE 3 %
  2035, FES 5-45 % 2050, TYNDP 15-50 %). Julien to choose after the first evflex run.

- [ ] **T12 Fallback countries' heat (Q8)**: with `reduce_space_heat_exogenously: false`
  they stay at 2023 demand until 2050. Keep, or apply the reduction to them only.
- [ ] **T13 Compare back** PyPSA supply results with PatEx `elc_*` outputs (plan step 8).

## Done

One line per item; details in [CHANGELOG.md](CHANGELOG.md) and the commits.

- 2026-12-03 Workspace clean-up (user): superseded runs, resources and logs deleted (~24 GB);
  onshore wind workflow documented up to v13 (README "Reproduce v13", data READMEs).
- 2026-12-02 Existing batteries (`existing_batteries`): 2025 fleet (95.9 GWh / 49.7 GW,
  utility + home) as a fixed 2030 vintage, 15 years; not yet run (fork `7f144ea1`).

- 2026-12-02 T42 Interconnection needs rule after 2030 (ENTSO-E TYNDP 2024 system needs,
  per border 2.5 x need, budget 1.5 x need over all borders; replaces the factor 1.5);
  to run with the next EU28 runs (fork `1df18956`).
- 2026-12-02 Interconnection caps corrected: internal TYNDP projects not counted (19 GW
  before the factor, DE-NL 2040 cap 26.9 → 14.3 GW), Northern Ireland on the Irish side
  of GB-IE, Greenlink restored, offshore-hub projects merged (fork `55be1556`).
- 2026-12-01 Data centres as a flat load of their own (`patex.data_centers`, default off):
  Commission / IEA EU27 total, TYNDP 2026 growth and shares, on top of PatEx's base load
  (today's, JRC 2022 / IE CSO, out of the measured load's shape only); ledger and pypsa2html updated (fork, next commit).

- 2026-12-01 EV flexibility default = Elia High Flex extrapolated (PyPSA-Wal `scen_evflex`:
  market share 0.355 in 2040, 0.493 in 2050), generator `scripts/build_ev_charging_weights.py`
  ported (fork `7ab2a917`, `ff69fcef`).
- 2026-11-24 Onshore wind potential with the pypsa-wal method on European data, NWE9,
  compared with ENSPRESO (fork `cbe72799`, `workflow_onwind_eu/`; not in the model);
  national-law variant added the same day (fork, next commit).
- 2026-11-16 `develop` merged into `master` and pushed (both repos, user's go) after run
  `...-24h-2023-shift` with the GB fix validated (ledger 1, GB residual = DUKES level).
- 2026-11-16 GB load scaled to DUKES "electricity available" (`patex.gb_load_dukes`, fork
  `149a9595`).
- 2026-11-16 Climate of the horizon (`patex.temperature_shift`, fork `d42b3a40`); run
  `...-24h-2023-shift` (2023 weather, +0.3 / +0.7 °C): cooling peaks about halved vs 2013.
- 2026-11-16 Audit #5b: electric cooling as its own load, Hotmaps residential / tertiary
  profiles, JRC-IDEES today's cooling (fork `ebd5b248`); negative base-load hours set to 0.
- 2026-11-16 Audit #5: base load = measured load − PyPSA-Eur's own electric heating
  (fork `367127cd`).
- 2026-11-16 Audit #4: building heat = PatEx useful heat, DH share on useful heat (fork
  `4ca89cac`). Audit #3: offshore class potentials scaled to the cap (fork `570f70c5`).
  Runs `...-24h-audit` validated #3–#5b; DAC off (`sector.dac: false`) stays feasible.
- 2026-11-16 Audit #2: PatEx waste-to-energy as a must-burn in waste CHPs, naphtha carbon
  kept in products (fork `af990b94`).
- 2026-11-12 Audit #1 / #1b / #1c: GB industry year, fallback countries on PatEx's EU
  trend, ammonia route optimised by PyPSA-Eur (forks `d8b6c1b9`, `4226f072`, `1ffbdab0`).
- 2026-11-12 Rooftop PV potential = JRC 2026 technical potential, cap 50 % (fork
  `850885ed`); ground PV potential, user's rules, stricter (forks `fa2d2e5f`, `850f028c`).
- 2026-11-10 Network costs: one regulated discount rate (4 % real), distribution and
  rooftop hosting costs, industry at transmission level (forks `6c4e26a1`, `7ed4fe29`).
- 2026-11-10 GB / NO / CH import caps = EU import cap per person × population
  (`patex.fallback_import_caps`); self-sufficiency page in the report (pypsa2html `ab2ed81`).
- 2026-11-09 T30 cross-border capacity limits, T31 wind and solar limits, T32 CO2 storage,
  T16 EV flexibility (Elia AdeqFlex).
- 2026-11-07 T29 import limits, T34 nuclear fleet (IAEA PRIS), T36–T37 first BE-LU-NL runs
  with a CO2 cap on nic6.
- 2026-11-06 T18 non-electric cooking per fuel; T19 PatEx district heating loss rate.
- 2026-11-05 T15 transport fuels, T24 burnt industry oil, T26 refinery CO2, T27 CRF
  calibration not transferred, T35 CO2 per sector, gas storage fix (working gas).
- 2026-11-04/05 T20 first runs on nic6; T21 pypsa2html on the current PyPSA-Eur layout
  (local branch `can-climact`); T22 industry hydrogen by gross uses; nic6 set up.
- 2026-11-02/03 Package, export, report, hooks (T1–T4), move to the fork, agriculture split.
