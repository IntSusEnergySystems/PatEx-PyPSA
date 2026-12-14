# Changelog

What changed and why, in this repository **and in the linked models** (pypsa-eur fork,
PatEx). One entry per merge into `master`. Details: `git log`.

## pypsa-eur fork (branch `develop`)

Fork: `IntSusEnergySystems/PyPSA-Eur-CANEU`, cloned to `../../PyPSA-Eur-CANEU`.

- 2026-12-14 **Domestic gas field capacity** (user; `import_limits.domestic_gas_capacity_fit`):
  each PatEx country's gas field capacity >= its domestic cap / 8760 h. GEM lists only the
  large fields (HU 156 MW for a 16.8 TWh cap in 2030; HR, CZ, SK, BE, BG, ES, FR, GR, SI
  none). Tested on the 2030 network of -ens-oil (HU 156 -> 1918 MW, HR 395 MW new). Not
  yet run.

- 2026-12-14 **Domestic gas netback** (user; fork `1a64f059`): EU gas fields at the hub
  price minus the import costs they avoid, 1 EUR/MWh (ACER: LNG bundled regas
  0.50-2.90 + entry 0-0.6 EUR/MWh, 2023; cross-border entry + exit about 0.25-1.75,
  2024/25), on top of the 0.2 tie-break; the gas price (World Bank / TYNDP 2024) is a
  delivered hub price, so the tariffs are not added to the imports (double count). Why:
  EU fields produced only their own country's use. Not yet run (T47).
- 2026-12-14 **Country pages of the onshore wind ladder page** (user, T46;
  `workflow_onwind_eu`): `region_potential.py --save-reasons` writes the first rule
  excluding each 100 m cell per ladder variant (checked against `ladder_km2`);
  `country_maps.py` builds one map per country and step (reason, eligible share, placed
  turbines per display pixel) and the country data (land funnel, regions, rules, existing
  OSM turbines). Rerun of the ladder on Lemaitre4 reproduces v13 exactly. Page: the EU map
  links to `#<ISO2>` country views (artifact, not published on caneurope).
- 2026-12-14 **Import prices with a cost of capital per exporting country** (user;
  `scripts/build_import_prices_aligned.py`, fork `docs/energy.md` "World-market import
  prices"): exporter-side assets at 7 % plus the country premium over Germany (Hatton et
  al. 2025, Scientific Data, 2030 projection; Argentina 19.3 %, Egypt 15.1 %, Morocco
  9.1 %, Saudi Arabia 8.3 %, Australia 7.0 %); ships 7 %, pipelines 4 %; Egypt's pipeline
  cut at the EU border too (entry via Greece, 2,253 km); cheapest non-EU exporter per
  carrier. `data/import_prices_country_coc.csv`: H2 (Morocco) 162.2 / 131.7 / 110.4, NH3
  (Australia, was Argentina) 184.4 / 153.3 / 129.7, methanol (Australia) 239.1 / 199.9 /
  171.6 EUR2025/MWh. Overlay `-ens-oil-sur-imp-cc` replaces `-imp-al` as the
  green-imports run; launched on Lemaitre4.
- 2026-12-14 **Sensitivity of the H2 / NH3 import prices** (user): overlays
  `-imp-cc-{m20,m10,p10,p20}`, both prices x 0.8 / 0.9 / 1.1 / 1.2, methanol unchanged
  (`build_import_prices_aligned.py --scale`); launched on Lemaitre4.
- 2026-12-14 **Supply page: phase-out of imported gas and oil** (user; pypsa2html
  `charts/phaseout.py`, `build_statistics_2025.phaseout_rows` / `--phaseout-only`, fork
  `docs/reporting.md` "Phasing out imported gas and oil"): one stacked-area chart per
  fuel, 2025 net imports per supplier group (Russia, US, Middle East, North Africa,
  Caspian, other, Norway, UK) held constant, Norway / UK on their production forecasts,
  domestic = the run's caps; black line = EU fossil demand (2025 statistics, then the
  run). New data: Eurostat `nrg_ti_oilm` / `nrg_te_oilm` (EU27, 2025 monthly).
  Published on the three online reports (Supply page only, Lemaitre4 jobs 8281317-319).
  Revised the same day (user): net imports per group (2025 stack = demand), Caspian in
  "other" for oil, third chart oil security view (Norway / UK surplus x export share, as
  the imports table), domestic oil 2025 = Eurostat 2024 crude + NGL (was 2025 crude
  only), Greece's gas "from Turkey" (TANAP) to the Caspian, aggregate partner codes out.
- 2026-12-12 **Run without green-molecule imports** (user; fork `c0acfbca`, overlay
  `…-ens-oil-sur-noimp`): -ens-oil-sur-imp-al with `sector.imports.enable: false` (no
  world-market H2, NH3, methanol, synthetic gas / oil in any region; their caps skipped).
  -sur-imp-al and -sur-noimp solved (Lemaitre4 8271599 / 8271842, optimal), reports
  published as `pypsa_results/reference-green_import/` and
  `pypsa_results/reference-no_green_imports/` (renamed copies); -sur-imp removed online.
- 2026-12-11 **Import prices aligned with the model's costs** (user; fork `1089a536`,
  `docs/energy.md` "World-market import prices"; `scripts/build_import_prices_aligned.py`):
  `data/import_prices_aligned.csv`, Hampp et al. 2023 chain designs re-costed with
  technology-data v0.15.0 (all technologies), 7 % cost of capital (pipelines 4 %), our
  electrolyser efficiency, H2 pipeline leg outside the EU only; lowest over Hampp's designs
  (upper bound). H2 (Morocco) 141.7 / 115.0 / 96.3, NH3 (Argentina) 155.0 / 128.5 / 108.0,
  methanol (Argentina) 198.4 / 166.2 / 142.1 EUR2025/MWh in 2030 / 2040 / 2050 (was 115 / 91
  / 77, 122 / 102 / 90, 169 / 141 / 121). Overlay `-ens-oil-sur-imp-al`, launched on
  Lemaitre4 (prep 8271598, solve 8271599).
- 2026-12-11 **Supply page: self-sufficiency per energy carrier** (user; pypsa2html
  `62baca5`, D30; `build_statistics_2025.primary_rows`; fork `docs/reporting.md`
  `7335a958`): section renamed "Self-sufficiency per energy carrier: EU and the other
  modelled regions"; one panel per carrier (fossil gas, fossil oil, fossil fuels,
  hydrogen, ammonia, green molecules = H2 + NH3, primary energy), one line per supply
  region (EU, CH, GB, NO, all modelled countries); electricity, molecules and
  electrofuels lines dropped; y-axes capped at 300 % with the value of off-scale points.
  Primary production now counts the ambient heat of heat pumps (Eurostat RA600); 2025
  point from `nrg_bal_c` TOTAL 2024 (EU, NO). No final-energy panel: no official method.
  The market-rule bullet of the oil / coal statistics became an info icon on those rows.
  Published the same day for -ens-oil, -sur (also as `reference-no_green_imports`) and
  -sur-imp: configs regenerated (-sur / -sur-imp gain `Europe` in `supply_regions`),
  `statistics_2025.csv` supply rows redone locally, jobs 8271592-594 (`jobs/report_supply.sh`,
  ~40 s, 6.2 GB each).
  Same day, user: the panels and the single-country lines rejected; back to **one chart**,
  only EU and the whole modelled region (`supply_regions`), title "... EU and the whole
  modelled region" (pypsa2html `1ec6a90`, D30 rewritten); republished (jobs 8271607-609).
  Then one colour per carrier from the report palette, the same for both regions, region
  as line style (pypsa2html `f5f9bed`); republished (jobs 8271809-811). Then the imports
  section EU only, renamed "EU imports per energy vector and import caps" (pypsa2html
  `3b24981`: `features.self_sufficiency_regions` for the chart; `pypsa2html_config`
  `1dd85e0`); republished (jobs 8271830-832).
- 2026-12-10 **Today's bioenergy used in full again** (user; fork `d23fe536`,
  `docs/energy.md` "Bioenergy supply"): `patex.unsustainable_bio_use: fixed` (default)
  restores upstream's forced use of PyPSA-Eur's "unsustainable" (phased-out) biomass with
  `bioenergy: self_sufficient` / `pypsa_potentials`; as an upper bound (audit #7) it
  stayed unused in 2030 even at a lower price. `upper_bound` reproduces the earlier
  runs. With `self_sufficient`, a PatEx cap below the forced amount raises an error.
  Not yet run.
- 2026-12-09 **Bioenergy, biogas cost and oil depletion options** (user; fork
  `57e79c83`, `docs/energy.md`): `patex.bioenergy: pypsa_potentials` (no bio imports,
  PyPSA-Eur's ENSPRESO ENS_Med residue potentials, no PatEx cap, no stemwood or crops);
  `patex.bio_phaseout_base_year: 2023` (today's bioenergy from Eurostat 2023, GB 2019 ×
  DUKES ratio); `patex.biogas_costs: dea_v0015` (manure feedstock + Danish Energy Agency
  catalogue v0015 digester / upgrading: biomethane ~51 instead of ~113 EUR/MWh in 2030);
  EU crude oil caps from `data/oil_production_projections.csv` (DK Energistyrelsen 2025
  expected course with the KF26 shape after 2030, NL NLOG reserves, 2P-reserve decline
  for IT, DE, PL, HU, HR, pooled R/P for the rest; `import_limits.
  production_projections` now takes a list). Overlay `…-pkl1203-hpt-tb-ens-oil`; not
  yet run. Sources: fork `data/fossil_production/oil_{projections,reserves}/`,
  `data/biogas_costs/`, `data/biomass_references/` (READMEs).

- 2026-12-10 **Biogas costs in EUR2025** (user; fork `a26bc97d`, `docs/energy.md`
  "Biogas costs"): the DEA v0015 plant and upgrading costs had been entered in EUR2020 (as
  published) while technology-data v0.15.0 gives every monetary value in EUR2025 (373 of
  375 rows); converted × 1.2257 (euro-area HICP). Biomethane 2030 ~56 instead of ~51
  EUR/MWh. From -ens-oil-sur-imp on (prep 8268348, solve 8268349).

- 2026-12-10 **World-market import prices per horizon; uncapped H2 / NH3 scenario** (user;
  fork `d8924bda`, `docs/energy.md` "World-market import prices"): option
  `import_limits.import_prices` (`data/import_prices.csv`, on in `config.patex.yaml`)
  replaces upstream's flat import prices (H2 74, NH3 97, methanol 121 EUR/MWh, unsourced)
  by Hampp et al. 2023 (PLOS ONE), 10 % WACC, delivered, EUR2015 × 1.2876 (euro-area
  HICP) = EUR2025: H2 by pipeline from Morocco 115 / 91 / 77, NH3 by ship 122 / 102 / 90,
  methanol 169 / 141 / 121 EUR/MWh (2030 / 2040 / 2050, linear between). Sources kept in
  fork `data/import_prices/` (IRENA, HYPAT, EHB, OIES, Dii, Hampp; README). Overlay
  `…-ens-oil-sur-imp`: H2 and NH3 imports without PatEx's caps (`uncapped_imports`).

- 2026-12-10 **Oil from modelled regions: surplus, security view** (user; fork
  `addef062`, pypsa2html `825254a`, `build_statistics_2025._market_rule` /
  `export_share_to`, `build_export_shares_destination.py`, `correct_export_share.py`):
  replaces the by-origin entry below, which made the statistics count who sells a barrel
  and the model who frees it. `export_share_basis: surplus`: net fossil flow <= f ×
  (cap - own fossil use) (written on production so that a net importer is not forced
  to draw from the pool) and <= f × cap; f = share of the country's oil exports going to
  the EU27, 2023-2024 (NO 0.727 own declarations, GB 0.829 mirror;
  `data/fossil_export_shares_destination.csv`). Statistics: surplus (net exports, 2024)
  × the share of its exports going to the region (EU 2024: NO 734 TWh, GB / CH net
  importers 0). Report: physical net pool flows again (origin attribution reverted).
  -ens-oil networks re-corrected from the originals (NO net 629 / 483 / 365 TWh).

- 2026-12-10 **Oil from modelled regions by origin** (user; fork `364fee27` shares,
  pypsa2html `7d0bc87`, `build_statistics_2025._market_rule`, `build_export_shares_origin.py`,
  `correct_export_share.py`): export shares = EU27 imports of the country's crude + NGL by
  origin / its crude + NGL production, 2023-2024 (NO 0.697, GB 0.717;
  `data/fossil_export_shares_origin.csv`, replaces the net-trade shares); statistics
  column = imports of crude + NGL by origin (EU 2024: 1047 TWh); model report attributes
  max(net flow, share × production) to the EU. -ens-oil networks re-corrected with these
  shares (NO net 663 / 513 / 391 TWh), key_figures, sankeys, costs, supply rebuilt.

- 2026-12-10 **Supply statistics: oil and coal with the model's market rule** (user;
  `build_statistics_2025._market_rule`, pypsa2html `6ceb620` bullet, fork `docs/reporting.md`):
  replaces the net-per-partner booking below. Each modelled partner's surplus (net
  exports), capped by the export share × production, flows in; the rest of the region's
  net need from the world; no flows back or to the world. EU oil 2024: 790 from modelled
  regions (NO), 4871 from the world. -ens-oil supply page rebuilt.

- 2026-12-10 **Supply statistics: oil and coal as net flow per partner** (user;
  `scripts/build_statistics_2025.py` `NET_PER_PARTNER`, fork `docs/reporting.md`
  `71204e42`): the model has one oil and one coal market and sees only net flows per
  outside country, so the statistics column books each modelled partner's net flow (EU
  oil 2024: imports from modelled regions 1324 gross -> 1040 net, exports 340 -> 56).
  -ens-oil supply page rebuilt.

- 2026-12-10 **GB / NO oil export share on the production cap** (user; fork `52226f94`,
  `docs/energy.md`; `scripts/build_export_shares_net.py`, `scripts/correct_export_share.py`):
  `import_limits.export_share_basis: cap` limits GB / NO net fossil oil into the EU pool by
  share × their production cap instead of share × their production (with which their
  exports followed their own oil use: -ens-oil Norway produced a third of its cap). Net
  2023-2024 shares (EU27 net oil trade / production) in `data/fossil_export_shares_net.csv`:
  NO 0.694, GB 0.672. On in `config.patex.yaml`, not yet run. -ens-oil networks corrected
  by post-process (originals `solved_<h>_before_export_share_correction.nc`, local and
  Lemaitre4); its key_figures, sankeys, costs and supply pages rebuilt.

- 2026-12-10 **Self-sufficiency of the whole modelled area** (user;
  `scripts/build_statistics_2025.py`, `scripts/pypsa2html_config.py`, fork
  `docs/reporting.md`): the supply page shows the region `Europe` (every modelled country)
  next to the EU region, with its 2025 statistics: Eurostat for the reporting countries,
  GB from DESNZ DUKES 2026 tables 1.1 and 6.1 (6.1 downloaded to the fork's
  `data/statistics_2025/dukes/`), CH from the BFE balance, their trade split by partner
  with mirror statistics. -ens-oil supply page rebuilt and published.

- 2026-12-10 **Run -hpt-tb-ens-oil and its report** (user): solved on Lemaitre4, report
  published at https://caneurope.squoilin.eu/pypsa_results/patex-s2enhdsnr-eu28-bz-2040-3h-2023-shift-bio-dc-pkl1203-hpt-tb-ens-oil/index.html. Report: direct electrification rate by sector on the
  key-figures page; self-sufficiency chart draws the statistics year as the first point
  of each line under the grey "statistics" band (pypsa2html `7be5e54`).

- 2026-12-09 **Self-sufficiency per fuel group** (user; pypsa2html `f7457e8`, fork
  `docs/reporting.md` `02a43a3a`): the chart "Self-sufficiency per supply region" adds
  fossil gas, fossil oil, fossil fuels (gas + oil), hydrogen (electrolytic), electrofuels
  and green molecules; gas and oil traded between regions split fossil / green /
  electrofuel by the exporter's mix; 2025 statistics points for gas, oil, fossil fuels
  and green molecules.

- 2026-12-09 **Report layout** (user): no page for bidding zones, not even built
  (pypsa2html `output.real_node_pages`; the two district-heating sections that read one
  zone's price dropped); imports page for the EU region only (`output.page_nodes`,
  `features.supply_regions`), domestic molecules split per vector, primary-energy block
  removed, a "2025 statistics" column from Eurostat (`build_statistics_2025.py`
  `supply_rows`, `--supply-only`; gas and electricity 2025 monthly, oil, coal and bio the
  2024 balance; fork `docs/reporting.md`). Data `data/statistics_2025/eurostat_trade/`.
  Rebuilt on Lemaitre4 for `…-pkl1203-hpt-tb` only (job 8264518: 8 min 22, 9.8 GB, 273
  pages, 0 failed; was 16 min) and published, its bidding-zone pages deleted online.

- 2026-12-08 **Reports of -hpt and -hpt-tb published** (Lemaitre4, 16 min each, 0 failed;
  caneurope `pypsa_results/<run>/`). `build_network_costs.py` and `pypsa2html_config.py`
  now read only `solved_<horizon>.nc` (the `_before_pool_correction` backups broke the
  horizon parse; -hpt's costs page rebuilt alone with `--only costs`).

- 2026-12-08 **Post-process correction of the pool origin** (user; `scripts/
  correct_pool_origin.py`, fork `docs/energy.md` "Tie-break kept on uncapped pool
  fuels"): for runs solved without `import_limits.uncapped_pool_tie_break`, moves the
  world-market import copies' dispatch of oil / coal to the tie-break allocation (each
  outside country's copy = its own net draw from the pool, the EU's original the rest;
  proportional where the world import is short, coal). No balance change; objective
  only by PyPSA-Eur's cost noise (~1e-4 EUR/MWh, which is also why the solver had
  picked CH). Validated on `…-pkl1203-hpt-tb` (reproduces the solver's allocation),
  applied to `…-pkl1203-hpt` locally and on Lemaitre4 (originals kept as
  `solved_<h>_before_pool_correction.nc`). Runs -hpt and -hpt-tb solved on Lemaitre4
  (solve 6 h 29 / 6 h 26, optimal in the three horizons).

- 2026-12-07 **Tie-break on uncapped pool fuels** (user, option a; fork
  `solve_network.add_supply_limits_per_fuel`, test `test_tie_break_on_uncapped_pool_fuel`,
  `docs/energy.md` "Fossil fuels without import caps", MODEL_CHANGES): the 0.01 EUR/MWh
  transit tie-break on the pool flows now also applies to oil and coal, uncapped since
  2026-12-03. Without it the regions' identical world-market import copies on the
  EU-wide bus were interchangeable (all of Europe's oil through CH in 2035 / 2040 of the
  pkl1203 runs). Behind `import_limits.uncapped_pool_tie_break` (default off, on in
  `config.patex.yaml`) so a run already started keeps its behaviour. Run
  `…-pkl1203-hpt-tb` (= -hpt + this fix) launched on Lemaitre4 the same day.

- 2026-12-07 **Imports page: molecule imports split per fuel vector** (user; pypsa2html
  `SupplyBalance.import_vectors`, `charts/supply_limits._vector_rows`): under
  "Molecules", the rows "of which from modelled regions outside <region>" and "of which
  from non-modelled countries (world market)" get one line per fuel vector (above 0.05
  TWh/a, largest first); the region tables are now cached (the supply page took ~33 s
  per node). Supply pages of the three pkl1203 runs rebuilt alone. The split shows the
  world-market oil entering through CH (TODO, open choices).

- 2026-12-07 **Report: PV / wind lines in GW/year, "gross" mix label** (user): the
  constant-growth curve is replaced by a straight line 2025 -> 2040 at the average
  deployment rate needed to reach the modelled 2040 capacity (GW/year, labelled above its
  middle), next to the recent pace (labelled below; category axis kept, labels placed
  in axis-domain fractions, 10 pt; a numeric axis tried in between changed the bar width
  and the reference shading; an earlier version joining the bar tops hid the first
  digits of its labels); the 2025 mix stays Ember, its note now says gross generation (`SRC_EMBER`,
  source text swapped in the six kept `statistics_2025.csv`). Key-figures pages only
  rebuilt (rule in the workspace CLAUDE.md: build only the changed pages).

- 2026-12-07 **Report: PV / wind extrapolation lines and the 2025 mix check** (user,
  report comments; pypsa2html `keyfigures.trend_lines`, `scripts/build_statistics_2025.py`
  `trend_rows` / `--trend-only`, fork `docs/reporting.md`): the key-figures Solar PV and
  Wind panels get two lines from the 2025 bar to 2040, the constant mean growth rate that
  reaches the modelled 2040 capacity and the recent deployment pace held linear (Ember
  installed capacity, least-squares slope 2021-2025, new table `trend.capacity`, MW/year,
  summed into the groups). Rows added with `--trend-only` to the four kept runs'
  `statistics_2025.csv` (old files `statistics_2025.before-trend.csv`) and to the three
  `…-pkl1203` runs on Lemaitre4; their key-figures pages rebuilt alone (`--only
  key_figures`, jobs 8259298-300) and published; the three older online reports unchanged. Mix check: the 2025 mix (Ember) is gross generation, about 5 % above Eurostat's
  net generation for the EU-27, +8 % in Belgium (Elia's 2025 review agrees with the net
  figures), net imports identical; data in the fork's `data/statistics_2025/eurostat_monthly/`.

- 2026-12-07 **Heat-pump cap from the market trend** (user, method B; fork `491d05c4`,
  `patex.heat_pump_cap_source: trend`, `scripts/build_heat_pump_trend.py`,
  `docs/buildings.md`): the decentral heat-pump cap can follow a logistic diffusion of
  the heat-pump share of decentral heat (2024 share from Eurostat `nrg_bal_c` ambient
  heat, one EU rate from the EHPA 19-country stock 2012-2024, ceiling = all decentral
  heat) instead of PatEx's heat-pump heat. Data in the fork's `data/heat_pumps/`
  (untracked; EHPA figures copyrighted). Tests in `test/test_build_heat_pump_trend.py`.
  Floor on the 2024 share of listed countries (`patex.heat_pump_trend_floor_countries`,
  `_quantile`, fork `1d07dfd4`; LV, HR, LU, HU at the lower quartile of the others,
  user: Eurostat ambient heat judged under-reported). Fixes before the first run (fork
  `6a535ce4`, `dd09b30f`): the cap was empty, because in the first myopic horizon the
  heat buses are still split by sector ("residential rural heat", ...) and have no
  `country` yet when `prepare_sector_network` adds it; heat loads now matched on the
  carrier suffix and mapped through their location. Two launches cancelled for it.
- 2026-12-07 **Resistive heaters at today's electricity** (user, option A for method B;
  fork `2c95c042`, `patex.resistive_heat_cap`, `docs/buildings.md`): per PatEx country,
  annual electricity of the decentral resistive heaters (existing and new) ≤ the 2023
  building space and water heating electricity minus the heat pumps' (Eurostat ambient
  heat / (SPF − 1)), held flat; global constraint `resistive heat limit <ct>`, built by
  rule `build_heat_pump_trend`. Without it resistive heaters fill in once the trend cap
  binds, as with the PatEx cap; the heating electricity cap (tied to PatEx's mix) is off
  with method B.

- 2026-12-06 **Heating electricity cap** (user, option A; fork `scripts/_heat_pumps.py`,
  `patex.heat_electricity_cap`, on in `config.patex.yaml`, `docs/buildings.md`): per PatEx
  country, annual electricity of the decentral heat pumps (1/COP of each snapshot) and
  resistive heaters ≤ the bundle's `electricity {residential,services} {space,water}`
  (global constraint `heat electricity limit <ct>`). With the heat-pump cap alone,
  resistive heaters took the heat PatEx leaves on boilers. Tests in
  `test/test_heat_pumps.py`.
  First run (S2-enhanced 3h 2030-2040, `…-pkl1203-hec`, Lemaitre4, 2026-12-07): every
  horizon optimal, ledger unchanged, CO2 = cap; heating electricity at PatEx's in the
  countries where it binds, resistive heat replaced mostly by gas boilers, higher CO2
  price and system cost in 2040 (figures in private FINDINGS).
- 2026-12-06 **Interactive gas balance map with the Norway gas hub** (fork `b753b25f`,
  `docs/energy.md` "Norwegian export pipelines"): `NO offshore gas` shares its zone's
  location, so the price map had duplicate region labels and failed ("cannot reindex on
  an axis with duplicate labels"); with `patex.enable` each region keeps its own bus
  `<location> <carrier>`. Other map carriers unchanged (checked on the S2 2040 network).
- 2026-12-05 **EU28 3h solves sized at 32 Gurobi threads** (fork `449b4088`,
  `config/patex/lm4-eu28-3h-solve-32c.yaml`): Gurobi's barrier memory grows with its thread
  count (threads 63 on nic5 ran out of memory in 2040 on 250 GB; threads 32 fit ~131 GB on
  nic6). S2 / S2-enhanced 3h 2030-2040 (pkl1203) runs moved to Lemaitre4, 32 cores / 192 GB.
- 2026-12-03 **Transmission network costs: existing grid at its tariff cost** (user's
  `comments_report`, option (b); pypsa2html `cb94407`, D29; fork `docs/reporting.md`):
  new `scripts/build_network_costs.py` writes `results/<run>/csvs/network_costs_calibrated.csv`
  per node: (infrastructure + system services) of ENTSO-E's unit transmission tariff 2025
  (Synthesis 2025, Chart 7.6, fork `data/transmission_tariffs/`) × national final
  electricity consumption 2024 × the node's share of the country's baseline load. The
  costs page draws it in place of the replacement-value annuity of the existing lines
  (kept as a memo line), with the model's new lines on top; `pypsa2html_config.py` sets
  `features.network_costs`. EU28 run T38 (co2-98): 47.0 bn€/a existing grid against
  11.6 bn€/a model valuation of the existing inter-node branches; new lines 2.2 / 5.3 /
  7.2 bn€/a in 2030 / 2035 / 2040. Lower bound (EHV base case); Sweden's tariff
  near zero.

- 2026-12-03 **Report data structure** (user's `comments_report`, "Data / data
  structure"; pypsa2html `4d26b54`, `4f96abd`, design decision D28): new section *CO2
  emissions by sector (net)*, biogenic credits on the burning sectors as in the
  inventory (rule of `scripts/co2_by_sector.py`, T35), 2025 = inventory; *Electricity
  uses* on the demands page (every electricity withdrawal: loads, electrolysis, heat,
  synthetic fuels, capture, compression, storage and grid losses; generation and net
  imports as markers); the energy Sankey draws decentral heat through one node
  "Decentral heat" read on the network (inputs' heat delivered, the buses' loads per
  sector) instead of the pro-rata split. Mapping fixes that change the CO2-by-sector
  chart: coal for industry / cooking were "heat and power", the fork's coal boilers
  (`heating_stock`) "other energy industry" and absent from the energy Sankey, biomass
  CHP CO2 "other energy industry", electrobiofuels uptake drawn as "biogas", and the
  generator `bio carbon in products` was not read (T38 EU28 2030: total 96 Mt short of
  the atmosphere). Real-network tests on the T38 run. Reports not yet rebuilt.

- 2026-12-03 **Fossil fuels without import caps** (user, after the T44 diagnosis; fork
  `e41915cb`, not yet run): `import_limits.uncapped_imports: [gas, oil, coal]` in every
  horizon and region, green-molecule caps kept, so that the CO2 cap decides the fossil
  volume (in 2030 the gas / oil / coal caps bound, the CO2 cap did not).
  `patex_domestic: eurostat`: PatEx countries' domestic production = Eurostat × the
  ENTSO-E / ENTSOG TYNDP 2024 EU27 domestic natural gas trajectory (National Trends+
  2030 / 2040, 2050 = 2040), gas per country, oil / coal flat over the region; PatEx's
  domestic production no longer used; 2030 gas from national forecasts where they exist
  (NL, RO, IT, DK, HU, IE; hybrid, user; fork `37ebf571`), EU caps 360 / 250 / 169 / 130
  TWh in 2030-2050. `domestic_production_discount` 0.2 EUR/MWh (EU
  fields, then GB / NO at 0.1, then outside supply). Data: fork
  `data/fossil_production/eu_gas_projections/` (TYNDP data figures workbook).

- 2026-12-03 **Decentral heat pumps (T44)** (user's `comments_report`, "too many heat
  pumps in 2030"; fork `a4eadcf8`, not yet run): in the first EU28 runs the 2030 decentral
  heat pumps ran as base load (~63 % load factor, at p_nom a quarter of the hours) with
  the existing boilers of `heating_stock` idle; the CO2 cap did not bind in 2030, the gas
  caps did, and a brownfield stock only removes capital cost. Now `patex.heat_pump_cap`
  (annual decentral heat-pump heat per PatEx country ≤ PatEx's, new bundle column
  `heat pump heat`) and `patex.heat_pump_profile` (output ≤ p_nom × bus heat load / its
  peak), both on in `config.patex.yaml`. Bundles need a re-export (levers2 done, old one
  kept as `pypsa_inputs_before_2026-12-03_hpcap`).

- 2026-12-03 **GB / NO oil share to the EU; green part of flows in the reports (T43)**
  (fork `3e12aeb3`, pypsa2html `5768ebf`): `import_limits.export_shares`, the net fossil
  oil flow of GB / NO into the EU <= the 2023-2024 share of their production that went
  to the EU (Eurostat; the rise from ~50 % to ~75 % came with the Russian crude
  embargo), held constant (user); imports page: green part of gas / oil flows between
  regions from the exporter's yearly supply mix (transit regions pass on their inflow
  mix).

- 2026-12-03 **GB / NO supply (T43), continued** (fork `d49de2c0`, `23c3acf7`, pypsa2html
  `e8e118a`): Norway 2040-2050 from the Offshore Directorate's Resource report 2026 Base
  scenario (chart digitised, within 2 % of the official 2030 / 2035 forecast) instead of
  the extrapolated decline; `import_limits.trade_outside_caps: [H2, methanol, NH3]`:
  trade of green molecules between the EU and GB / NO / CH no longer counts in the
  import caps (user), the reports still show it and their cap use follows the rule.

- 2026-12-03 **GB / NO supply (T43)** (user's `comments_report`, fork `a4bdccd6`, not
  yet run): upstream kept the six SciGRID entry points from Norway (183.5 GW) as supply
  from outside the model while the NO → DE / BE / FR pipelines had 0 capacity, so
  Norway's production cap limited almost nothing; now `import_limits.norway_gas_hub`
  (Norway's fields on one offshore bus feeding its export pipelines),
  `production_projections` (GB / NO caps = Eurostat × NSTA October 2026 / Norwegian
  Offshore Directorate trajectory, NO extrapolated after 2035) and
  `outside_production_discount` (0.1 EUR/MWh tie-break). GB / NO flows still count in
  the EU's PatEx import caps (user).

- 2026-12-03 **Report format** (user's `comments_report`, pypsa2html `9f03f57`): key
  figures, an info icon on every carbon-capture line listing the processes it counts;
  CO2 received by pipeline taken out of "CO2 captured" (not a capture) and two lines
  added, CO2 imported / exported by pipeline, so that the section balances (captured +
  imported = sent to storage + used + exported; pypsa2html `bef47e0`); installed capacities without the battery energy panel (it is in the storage
  chart; battery power stays); imports and self-sufficiency, "European electricity" and
  "European molecules" = all modelled countries together (imports from outside the model
  only; electricity is 100 % by construction, no line leaves the model), also in the
  summary table; demands, each bar's total written above it. Published reports are
  unchanged until the next rebuild.

- 2026-12-03 **Workspace clean-up; onshore wind workflow documentation** (user): deleted
  the fork's `resources/` and `logs/` of the levers2 runs whose results went on 2026-12-01,
  the overnight-test logs, superseded coupling runs (`runs/lever_grid`, `lever_fit`,
  `lever_fit2`, old `levers2/pypsa_inputs_before_*` of 11-16..11-19, the v3 S2-enhanced
  bundle, `before_nh3`) and the intermediate onshore results (v2-v6, v8-v11, turbine samples
  before v12, `nofor_v11`, `eu_v12x`; figures stay in `config.yaml` comments and `docs/energy.md`); branch
  `feature/ground-pv-atlite` (contained in `-atlite-2`). `workflow_onwind_eu/README.md`:
  version table v2-v13, commands to reproduce v13, the ladder and the cap file; a
  `README.txt` in every `data/` folder. `docs/energy.md`: the onshore cap is v13 (the
  text still said v12).

- 2026-12-03 **Report 2025 column: RES-E share** (user; `scripts/build_statistics_2025.py`,
  pypsa2html `key_figures_res_share`): the 2025 statistics now carry Eurostat's
  renewable share of electricity (`nrg_ind_ren`, `REN_ELC`, provisional) as row
  `electricity` beside `overall` (`REN`); the chart draws both 2025 bars (before: overall
  only, RES-E left blank). Axis scales above 100 % (NO). Chart text lists the method
  differences from Eurostat (normalisation, sustainability, RFNBO rules, heat-pump SPF,
  domestic navigation, gross vs net generation, aviation cap basis).
  The model's RES-E is now reported uncapped like Eurostat's (above 100 % in a net
  exporter; pypsa2html `873a3c6`); the capped value stays the renewable fraction of
  electricity as a carrier. `--res-share-only` swaps the renewable-share rows of an
  existing statistics file. Key-figures pages of both −98 % reports rebuilt and
  published 2026-12-03 (also brings in the feedstock fix `b909130`).

- 2026-12-02 **Report 2025 column: batteries from `existing_batteries`** (user;
  `scripts/build_statistics_2025.py`, fork `docs/reporting.md`): the battery rows (energy
  `Grid-scale battery`, power `battery power`) now come from the fork's
  `existing_batteries_2025.csv` for all 28 countries and are summed into the groups (EU
  77.3 GWh / 39.1 GW, all 95.9 GWh / 49.7 GW); before: SolarPower Europe for 6 countries
  and the EU total, no power. `--batteries-only` swaps the battery rows of an existing
  statistics file.

- 2026-12-02 **Existing batteries** (`existing_batteries`, user; fork `docs/energy.md`
  "Existing batteries", `7f144ea1`): upstream had no existing battery, every 2030 battery
  was new. The end-2025 fleet now enters the first horizon as fixed `battery`
  (utility-scale, AC) and `home battery` (low voltage) stores and inverters, split over
  the nodes by population, build year 2025, lifetime 15 years for both (technology-data's
  10-year inverter would strand the stores in 2035). Energy: SolarPower Europe (EU 77.3
  GWh, DE IT BG NL ES shares, GB 16 GWh), national statistics (PL, LU, SE, AT end 2024, FR,
  FI, IE, CH; NO 0), rest of the EU (13 countries) by PV capacity end 2025. Segment split
  DE / IT / GB from MaStR / Terna Gaudì / Modo, else SPE's 41 % utility-scale. Power:
  home 2.0 h (MaStR, Gaudì), utility DE 1.87, IT 3.85, GB 1.62 h, system-service fleets
  (FR, FI) 1.0 h (SCB Sweden), IE 1.1 h, else 2.0 h. Total 36.7 GWh / 20.1 GW utility +
  59.2 GWh / 29.6 GW home. Checked on the EU28 composed 2030 network (no solve).

- 2026-12-02 **Interconnection needs rule after 2030** (T42, user; fork `docs/energy.md`
  "Needs rule after 2030"): the factor 1.5 is replaced by ENTSO-E's TYNDP 2024 system
  needs (Infrastructure Gaps Report, Apr 2025: +108 GW in 2040, +224 GW in 2050 over the
  2030 grid; per-border classes from the System Needs Study Explorer map data, class
  middles, open class = rest of the total; `scripts/update_interconnection_needs.py`,
  `data/interconnection_needs_tyndp2024.csv`). Linear from 0 in 2030, MW one for one
  (not relative: the model's AC capacity is 1.88 x the NTC on the 2030 grid). Per border
  cap = max(planned grid, 2030 cap + 2.5 x need), borders without need take the mean need;
  budget over all borders = 2030 caps + 1.5 x the needs (+68 / +135 / +279 GW in 2035 /
  2040 / 2050). Config `needs_file`, `needs_base_year`, `budget_multiplier`,
  `border_multiplier`; 2030 unchanged. No EU target after 2030 (15 % by 2030).
- 2026-12-02 **Interconnection caps corrected** (`interconnection_limits`, user; fork
  `docs/energy.md` "Cross-border transmission"): (1) TYNDP books internal reinforcements
  on the borders they relieve (German HVDC corridors on DE-NL / DE-DK / DE-FR / BE-DE,
  lines inside LU, AT, CH, GR): 21 projects flagged `internal` by hand and not counted,
  since the base already takes the border lines as fully usable (19 GW before the factor;
  2040 caps DE-NL 26.9 → 14.3, DE-LU 11.0 → 7.4, DE-DK 18.2 → 15.5 GW). (2) Northern
  Ireland counts as IE for the border keys (`AREA_COUNTRY`, AC island of IE): GB-IE =
  Moyle + EWIC + Greenlink 1.5 GW (was 4.2 GW with the North-South lines, Moyle uncapped);
  TYNDP / NTC zone UKNI → IE. (3) Greenlink (500 MW, 2025), added at zero by upstream's
  `new_link_capacity: zero`, restored (`in_service_links`). (4) Offshore-hub projects
  (EE-OBZ-LV, DE-Bornholm-DK) merged into one onshore pair. `update_interconnection_projects.py
  --reclassify`; NTC 2030 regenerated from the local TYNDP 2026 file (GB-IE 1300 → 1450).
  Context for the factor: `scripts/interconnection_ntc_growth.py` (TYNDP 2026 reference
  grid +2.5 %/a 2025-2030, +2.0 %/a 2030-2040; T42). In the S2-enhanced EU28 run the caps
  bound on 21-28 of 59 borders; the corrected caps bind on DE-NL too. Takes effect at the
  next compose.
- 2026-12-02 **Carbon capture options and industry waste fuel bus** (user; fork
  `docs/energy.md` "Carbon capture options", `docs/industry.md`): no gas CHP CC
  (`sector.chp.fuel_cc: [solid biomass]`); BtL CC and biomass-to-methanol CC on (CO2
  separated by gasification anyway); SMR CC kept. Industry solid waste CO2 leaves
  `process emission` for its own bundle columns (`waste fuel emission`, `... kilns` =
  cement + lime) and bus `industry waste fuel emissions` with `industry waste fuel CC`
  (cost of `process emissions CC`); fallback countries scaled like the process emissions;
  older bundles unchanged in behaviour. levers2 bundle re-exported (process + waste =
  previous process total, other columns identical; backup
  `pypsa_inputs_before_2026-12-02_wastebus`). PatEx process emissions checked: CO2e
  (GWP-100) with a small N2O / CH4 share, kept as CO2 (user: negligible). pypsa2html: rows
  for the new carriers, capture row "of which fossil fuels" renamed "methane (any origin)
  and non-renewable waste" (gas capture is not split by origin). Size cap: T41.
- 2026-12-02 **Gas plants without closure year retire at 37 years** (`existing_lifetime`,
  default off, on in `config.patex.yaml` and `config.existing2025.yaml`; user): upstream
  dates them at commissioning + 25 years (technical lifetime of a new CCGT), which kept
  151 GW of the 225 GW of gas units in 2025 and 108 GW in 2030 (Ember 2025: 243 GW);
  99.8 % of the gas units have no reported closure. 37.1 years = observed average age of
  retired gas units (Tong et al. 2019, Nature 572, Methods): 189 GW in 2025, 185 GW in
  2030. Coal unaffected (71 % reported closures). Changes the 2030 starting fleet of
  every run from now on. Fork `docs/energy.md`.
- 2026-12-02 **Reports: "2025 statistics" column** (fork `docs/reporting.md`; pypsa2html
  `can-climact` D27; `scripts/build_statistics_2025.py`, `pypsa2html_config.py
  --reference`): capacities from the base-year network (gas at 37 years), batteries from
  SolarPower Europe (EU Battery Storage Market Review 2025: DE IT BG NL ES, EU total; GB
  16 GWh), generation Ember 2025, final energy Eurostat
  / DUKES / BFE 2024, CO2 Eurostat env_air_gge / UK inventory 2024; check against Ember
  2025 capacities with gaps above 5 % flagged. Key-figures panels also show nuclear and
  gas power plants on their electric output.
  pypsa2html `build --node NODE` rewrites only the pages of the given nodes.
  Key-figures battery panel in GWh (energy capacity), not discharge power (user). Column
  added to the −98 % S2 and S2-enhanced reports (latest runs, no tracking PV); the −90 %
  report is kept as is.
- 2026-12-02 **Ground PV per node (branch, not merged): temporary HNV scaling** (fork
  `feature/ground-pv-atlite-2`, `201b41a9` + `92863f08`): the atlite ground-PV rules
  re-applied on develop; without the EEA HNV raster (EEA servers down; it had been
  downloaded on 2026-11-12 and 2026-11-18 but kept only in scratch folders), the farmland
  of each country is scaled to `farmland_gw` of `data/ground_pv_potential.csv`: national
  totals exact, split within a country approximate (docs/energy.md). WDPA has no LU, LV
  country extracts (Natura only there).
- 2026-12-02 **Q21 answered: urea CO2 is not counted twice in PatEx** (docs only): PatEx
  calibrates ammonia process CO2 on inventory 2.B.1, which is net of the CO2 recovered for
  urea (IPCC 2006 Vol. 3 eq. 3.3), and urea application on 3.H; checked against UNFCCC v23.
  The excess over feedstock-gas carbon is the plant's fuel gas (2.B.1 covers feedstock +
  fuel). Fork `docs/industry.md` corrected; Q21 narrowed to the NL 3.H case (NL reports
  3.H as IE). Figures in private FINDINGS.

- 2026-12-01 **Data centres** (`patex.data_centers`, default off; fork `develop`, user):
  neither model has data centres as a demand (today's inside the measured load; PatEx
  has none, user 2026-12-01). Today's (JRC EUR 31841 Figure 2, 2022, read from the vector
  bars; IE CSO metered) are taken out of the measured load's shape only (PatEx's base
  load kept; `in_patex_base_load: true` would also subtract them); the horizon's added on
  top as flat load `data centres`: EU27 68 TWh 2024 /
  114 TWh 2030 (COM(2026) 500, from IEA), then the TYNDP 2026 EU27 growth (158 / 190 /
  234 TWh in 2035 / 2040 / 2050), split with TYNDP 2026 NT 2040 shares, no country below
  today's. TYNDP's own levels not used (220 TWh in 2030, IE 2030 below today's metered).
  Flat profile (EirGrid AIRAA 2025-2034). New `scripts/_patex_data_centres.py`,
  `data/data_centres_{today,tyndp2026}.csv` (from `PATEX_PyPSA/scripts/data_centres_tables.py`;
  sources stored in the fork's `data/data_centres/`), docs `energy.md` "Data centres";
  ledger: base load minus today's data centres, rows `data centres`; pypsa2html carrier.
  Checked on the composed 2030 network of the S2-enhanced EU28 run (base load = PatEx's,
  ratio 1; EU27 data centres 114 TWh on top). Fork tests 685 passed; patex_pypsa 40 / 41 (both envs);
  pypsa2html 616. No run yet. Open points Q26.

- 2026-12-01 **EV flexibility: Elia High Flex, extrapolated, as the default** (fork
  `7ab2a917`, `ff69fcef`, `develop`; user: base run, not a scenario): the `ev_flexibility`
  defaults `market_share` and `charging_weights` = PyPSA-Wal's `scen_evflex`: Elia AdeqFlex
  2025 "Current commitments - High Flex" to 2036, then the steerable share (ceiling 0.85 =
  1 - public charging) and the market share of it (ceiling 0.70, assumption) continued as
  saturating logistics: market share 0.131 / 0.270 / 0.355 / 0.493 in 2030 / 35 / 40 / 50
  (was 0.07 / 0.172 / 0.18 / 0.18). Nothing else changes (availability, 60 kWh, minimum
  state of charge 0.8 at 07:00, no V2G). Generator `scripts/build_ev_charging_weights.py`
  ported from PyPSA-Wal; tests pin the defaults to it. Docs `transport.md` (why: German NEP
  2037/2045 30-55 % of households market-oriented in 2045, TYNDP 2024 whole fleet).
  Research on per-country EV data: `private_notes/ev_research/`. Fork tests 676 passed.
  No run yet (next runs on Lemaitre4).
- 2026-12-01 **Carbon coherence** (fork `2661e840`, `develop`): under `patex.co2_intensity`,
  after brownfield, every link at one CO2 intensity per fuel (`scripts/_carbon_coherence.py`):
  combustion CO2 ports of every vintage sum to the horizon's intensity; fuels made from
  biomass, biogas, H2 or captured CO2 draw exactly their outputs' carbon (electrobiofuels
  and BtL drew technology-data's oil carbon while oil burns at PatEx's: CO2 created).
  Found by the report's tight balance check. Fork tests 672 passed. Next solve.
- 2026-11-30 **S2 / S2-enhanced: three methods side by side** (fork `f9f98b72`, `develop`):
  docs `downscaling.md` (T38), `downscaling_pac.md` (T38b, restored from `7f930493`),
  `lever_fit.md` (T39); one run overlay per method and scenario (run name and
  `coupling_dir` only). PatEx-PyPSA: `develop` reset to before T39 plus the shared fixes
  (refinery CO2 intensity 0 without refinery, per-country heating technologies with
  dynamic levers); T39 moved to `feature/lever-fit`, T38b branch recreated from `bba3601`.
- 2026-11-27 **Merge `develop` into `master`** (fork `06d009cb`, local, not pushed; user's
  go): national onshore wind cap v13 (`workflow_onwind_eu`, OSM dwellings, military
  layer, restriction ladder and its page), no solar-hsat in PatEx runs. Validated: fork
  tests 670 passed, `patex_pypsa` tests in both envs, dry runs of the PatEx test and
  production configs. Fix on the way: plotting schema gets the coal-boiler colours of
  `70e201ee` (`test_plotting_default_yaml_in_sync` failed). No PyPSA run with v13 yet.
- 2026-11-27 No single-axis tracking PV in PatEx runs (user; fork `2365a2c9`):
  `config.patex.yaml` `electricity.renewable_carriers` without `solar-hsat`.
- 2026-11-27 Ground PV land rules in the per-node potentials (atlite), **paused** (user):
  fork branch `feature/ground-pv-atlite` (`f2af3161`): under `patex.enable`,
  `determine_availability_matrix` builds a farmland and a brownfield / corridor
  exclusion container at 100 m for `solar` / `solar-hsat` and combines them with the
  national farmland shares; rule `build_ground_pv_masks`, script
  `prepare_ground_pv_wdpa.py`; national cap off. BE check: brownfield 5.3 GW vs 5.45 in
  the CSV (it caught an inverted slope test). Reverted on develop (`3014dba6`): the HNV
  raster (downloaded 2026-11-12 into a scratchpad, lost at the reboot of 2026-11-25) is
  unreachable (EEA SDI down), so runs keep the national cap. State:
  `private_notes/ground_pv_atlite/STATUS.md`.
- 2026-11-27 Onshore wind v13 and restriction ladder (user; fork `4bd6d161` .. `975bab3a`):
  setback distances re-researched for every jurisdiction (statute > guideline > noise
  limit via ISO 9613-2 > default 740 / 500 m; FI 1 250 m bill, NO 800 m, NIR 1 500 m),
  forest / landscape law checked (HU landscape zones excluded); 28 countries 4 943 ->
  4 732 GW; cap switched to v13. Ladder A technical .. F wider protection (10 325 / 14 216
  -> 3 816 GW), interactive page `workflow_onwind_eu/ladder_page/`.
- 2026-11-27 Onshore wind cap after 2030: national-law variant v12 instead of ENSPRESO
  (user, "for now"; fork `ee8526df`, `1faca831`): `config.patex.yaml`
  `onshore_potential_file: data/onshore_wind_potential_national_v12.csv` (CY, MT:
  ENSPRESO), `update_onshore_wind_potential.py --onwind-eu`; run summary script
  `workflow_onwind_eu/scripts/summarize_results.py` (regions / countries CSV, GeoPackage
  with regions and placed turbines).
- 2026-11-27 Onshore wind potential, national variant v12 (user; fork `61883796` ..
  `505d174e`, runs on nic6): existing-site exemption removed; transitional woodland-shrub
  (CLC 29) under the forest rule; military and defence areas excluded (OSM military areas,
  Forsvarsmakten 2026 stop / obstacle-free areas); OSM dwellings in every country
  (house-sized footprints with an address or a residential tag; replace GHSL in the 12
  countries with imported address registers, added to GHSL in the others). 28 countries
  6 874 -> 4 943 GW (OSM dwellings -1 106, CLC 29 -687, military -71, existing sites
  -21); FI 720 -> 122, SE 926 -> 415, PL 314 -> 160, IE 182 -> 80 GW.
- 2026-11-26 Onshore wind potential, national variant v11 (user; fork `f0642b3e`,
  `216c6703`, runs on nic6): every admitted forest type only within 3 km of a main road in
  every jurisdiction (was: conifers only; no road condition for "all" in seven German
  Laender, FI, SE, LV); landscape protection areas excluded in DE and PL (social
  acceptance; ~12 % of the large turbines stand in them). DE 407.8 -> 297.8, PL 394.2 ->
  313.9, FI 1255.1 -> 720.3, SE 1590.8 -> 926.0, LV 232.0 -> 206.0 GW; 28 countries
  8 290 -> 6 874 GW.
- 2026-11-26 Onshore wind potential, national variant v10 (user; fork `d9a81c70`, runs
  on nic6): Denmark's dwellings from OpenStreetMap address nodes on house-sized building
  footprints (calibrated on the 4 x height law: large turbines with two or more dwellings
  within 8 %), DK 62.2 -> 18.6 GW; the 19 other model countries added (rules: statute
  where found, else JRC109698 Table 2 lowered to the turbine 25th percentile; forest of
  every type in FI, SE, LV; Polish protected landscape areas allowed; AT by Land, ES-GA,
  ES-CL). Per-country OSM, WDPA and DEM jobs append to the shared layers.
- 2026-11-26 Onshore wind potential, national variant v9 (user; fork `abe91a62`,
  runs on nic6 in a separate worktree): dwellings from official registers (NL Kadaster
  BAG, Flanders GRAR, Wallonia SPW ICAR, LU OpenStreetMap addresses), turbine-site
  addresses and economic zones dropped; Denmark keeps GHSL (its OSM addresses are not
  dwellings); VOR beacons 3 km (calibrated on the turbines). BE 19.2 -> 11.9 GW (Flanders
  9.0 -> 3.8, Wallonia 9.9 -> 7.8), NL 40.3 -> 28.9, NWE9 2 435 GW. Not calibrated on
  eligible land or planning studies (user).
- 2026-11-25 Onshore wind potential, national variant v7 (user; fork `9bb29903`,
  `workflow_onwind_eu/`, not read by the model): proxies calibrated on the large existing
  turbines (OpenStreetMap 2026-11): GHSL dwelling threshold 1 000 m2 per cell (French
  500 m law), settlements = built-up clusters >= 5 ha, 500 m floor to dwellings where not
  statutory, flood areas admitted, airports 6 km (ICAO surfaces), slope 15 %, altitude
  <= 1 500 m, CF >= 0.20 (GWA 3), existing wind-farm sites repowered first and counted in
  the open-horizon rule. NWE9 2 458 GW net (v2: 1 587). Slope 20 / 15 / 10 %: 2 553 /
  2 458 / 2 307 GW. Peat bogs stay excluded; no WindBG area ceiling (user).
- 2026-11-24 Base-year run 2025, after the first solve (user; fork `4889edbb`,
  `eea192e4`): 2025 fuel prices (`data/custom_costs_existing2025.csv`: gas and coal from
  DG ENER quarterly reports Q4 2025, oil from World Bank Brent, lignite from ENTSO-E ERAA
  2025 with per-country groups `existing_only.fuel_prices_by_country`); fossil plants at
  their powerplantmatching efficiency (`existing_only.plant_efficiencies`); CH and NO
  building heating stock (`existing_only.existing_heating_file`,
  `scripts/build_existing_heating_ch_no.py`: BFE 2024, NVE/Energifakta 2024, SSB 2023,
  sized at the median stock/peak ratio of the EC-study countries). Load shedding in the
  first solve had been misplaced (`solving.options.load_shedding`, `defa9184`); V2G and
  EV smart charging off (`a0a60459`). Re-solve: heat shedding 44 → 2.8 TWh; CO2 vs
  inventory 2024 (Eurostat env_air_gge, DESNZ) in docs/existing_2025.md "Validation".
- 2026-11-24 Onshore wind potential with the pypsa-wal method (user; fork `cbe72799`,
  `workflow_onwind_eu/`, stand-alone, not read by the model): pypsa-wal's
  `workflow_onwind_wal` rules (Walloon setbacks for a 4 MW / 185 m turbine, nature,
  landscape, flood, slope >= 7 %, aviation, radar, machines placed 5 D apart in parks with
  the open-horizon rule, 25 % allowance) on European data: GHSL R2023A built-up
  (dwellings >= 375 m2/cell, residential zones >= 1000 m2), OSM 2026-11-22 (roads
  motorway-primary, railways, waterways, power lines; extracts filtered on nic6, job
  113293), WDPA Nov 2026 national designations (EEA CDDA server unreachable), GLO-90
  slope >= 7.5 %, JRC flood RP100, OurAirports 9.25 km, OPERA radars 5 km; thresholds
  calibrated on Wallonia (within 15 % of the Walloon workflow there). 139 NUTS2 regions
  of NWE9 in three variants (walloon zoning, generic, generic without landscape), 21 min
  locally; results and reading in the fork's `docs/energy.md` ("Cross-check with the
  pypsa-wal method"). EuroRegionalMap is not open data (OSM used instead).
  Same day, national-law variant (user): per German Land / UK nation / Belgian region /
  country, distances from settlements and isolated dwellings, forest, Natura 2000 and
  landscape areas from current rules (researched 2026-11-24, notes in
  `workflow_onwind_eu/rules_research/`); JRC ENSPRESO distances where the law sets none,
  Bavaria 1 000 m, forest outside Germany conifers only, Natura 2000 excluded (user's
  choices); 8 countries 997 GW net vs ENSPRESO 1 551.
- 2026-11-23 Base-year run 2025 on existing capacities (user; fork, on `develop`):
  `config/config.existing2025.yaml`, no PatEx, upstream demand (energy totals 2023,
  load and weather 2023, GB on DUKES), new section `existing_only`: power, grid and
  heating frozen at existing capacity (`scripts/_existing_only.py`), IRENA Renewable
  Energy Statistics 2026 (2024-2025 MW, `data/renewable_capacities_2025.csv`) in place of
  IRENASTAT's, CO2 at the 2025 EUA average 74 EUR/t (ESMA 2026), no cap, load
  shedding as backstop. Then (user: price rather than cap, ETS scope): the price is
  charged on the emitting links of the ETS sectors only (aviation 0.39, shipping 0.45,
  buildings / road / agriculture / waste incineration 0), and plastics end of life
  follows the inventory (2023 non-renewable waste burned for energy, Eurostat / DUKES /
  BFE, IPCC factors, must-burn in waste CHPs). Fork `docs/existing_2025.md`.
- 2026-11-23 International shipping fuel mix from the IEA NZE (user; fork and bundle, on
  `develop`): `patex.shipping_override` (`scripts/_shipping_override.py`, `add_shipping`)
  splits PatEx's international bunkers (all fuels) by the IEA Net Zero Roadmap 2023
  (p. 94) shares mapped by the user: ammonia 0 / 12.6 / 63 % (2030 / 2040 / 2050), gas
  3 / 9 / 15 %, methanol 0.6 / 1.8 / 3 %, oil the rest; new loads `shipping ammonia` (NH3
  bus) and `shipping gas` (gas bus, combustion CO2); final energy without conversion;
  domestic navigation unchanged. Bundle columns `hydrogen / electricity international
  navigation` (re-exported, other values unchanged); ledger check compares all shipping
  fuels with PatEx's total and prints the international shares. Needs the reruns.
- 2026-11-23 Nuclear fleet without the 4-year rule (user; fork, on `develop`):
  `nuclear_fleet.min_remaining_years: 0` in `config.patex.yaml`, so a reactor counts at
  every horizon it still runs after (fork default stays 4). From `data/nuclear_fleet.csv`
  (net GW, EU28 + CH + NO): 2030 98.3 → 100.5, 2040 54.5 → 79.1 (26 units ending
  2041–2044, mostly French 900 MW), 2050 18.4 → 22.4. Needs the reruns.
- 2026-11-23 Audits #11–#21 and #15 validated and merged into `master` (fork `9c483c39`,
  PATEX_PyPSA `ee2bdcd`), pushed with the user's go: EU28 −80 % 3h 2040-only run (nic6 jobs
  106466 / 106467) optimal, ledger = bundle on every PatEx row, fallback countries on their
  own rows, CO2 = cap in `co2_by_sector.py`, all audit log lines present; onshore caps at
  the ENSPRESO value in DK, BE, EE, IE, LU, NL (DE, PL, GB close). The EU28 ground-PV caps
  (audit #8) bind in every country. Figures in the private notes.
- 2026-11-19 Audit #15 (fork `c6f98af2`, on `develop`; user): onshore wind after 2030
  capped per country at JRC ENSPRESO "Reference – Large turbines" (current legal setbacks,
  one method for all; `renewable_limits.onshore_potential_file`), not at national goals
  (circular for a model meant to test plans; DE reported against its 160 GW goal, no
  exception). 2030: planned caps, present for every modelled country. CH 16.0 GW (BFE
  Windpotenzial Schweiz 2022), NO 115.5 GW (proxy Sweden, no official potential). Per-node
  potentials scaled down to the cap (one limit spread over nodes and classes, as offshore;
  fork `da3d3c02`).
- 2026-11-19 Audits #12–#21 (low; fork `31922120`, on `develop`): #12 agriculture split
  of non-IDEES countries by each use's IDEES share (upstream: electricity share for all,
  ~70 % of GB / NO agriculture energy lost); #13 no upstream CO2 for imported solid
  biomass (territorial cap); #14 refinery factor converted to the link's input basis
  (was too high by 1 / (1 − f / ci)); #16 oil cap scope documented (not binding); #17 ledger: EU sums only for
  EU-level loads, fallback countries on their own rows (also the naphtha feedstock CO2
  row), refinery checked per output; #18 NO 2030 offshore = National Trends+ 0 by the
  2030 rule (documented); #19 tracking PV × upstream land factor in the ground-PV cap;
  #20 cross-border base before brownfield; #21 CO2 intensities over the modelled PatEx
  countries (bundle `patex_co2_weights_{h}.csv`, re-exported). Nuclear scenario S3 chosen (user): the current `nuclear_fleet`
  configuration.
- 2026-11-19 Audit #11 (fork `79cf7bf4`, on `develop`): the LP kept fractions of
  reactors in their extension (2030: none of 31 French 900 MW units whole, trimmed to
  lower the must-run floor). `config.patex.yaml`: `nuclear_fleet.optional_extension:
  false` (every reactor runs its whole extension; extension or not = nuclear scenario
  S1–S4) and new key `extension_investment: 737` EUR2025/kW_e (NEA Projected Costs of
  Generating Electricity 2020, USD2018 700/kW_e central, ECB rate, euro-area HICP),
  annualised over 10 years at 7 % on top of the fixed O&M; fixed capacity, so only the
  reported costs change (user: cost in the results). Myopic "cannot come back" rule never
  binds with 10-year steps (documented). Fork `docs/energy.md`.
- 2026-11-19 Audit #10 (fork `6ccafec1`, PATEX_PyPSA `9e620d4`; merged with #8 and #9 into
  `master`, not pushed; NWE reference rerun validated, figures in the private notes):
  CO2 in the cap's 1990 baseline without a flow in the model (CRF 1.A.1.c coke ovens /
  other energy industries, 1.B fugitive, 3.G/H liming and urea) added as fixed
  emissions (`patex.non_modelled_emissions`, true in `config.patex.yaml`): bus
  `non-modelled emissions`, constant load per country, one link to `co2 atmosphere`, no
  capture (user: fixed emissions in the CO2 balance rather than a smaller cap). Bundle
  columns `non-modelled co2 solid fuels` / `fugitive` / `agriculture` (PatEx `others`
  CO2e × CO2 share of the last inventory year, dataset `elc/power-gaes-additional`;
  liming + urea CO2); fallback countries: UNFCCC share of the PatEx countries × PatEx EU
  value. Ledger section. Docs: fork `docs/energy.md`.
- 2026-11-19 Audit #9 closed (docs only, no model change; user): PatEx's energy-branch
  own use is not passed. Power-plant own use is in the net efficiencies and refinery fuel
  in the `oil refining` link loss; refinery gas and electricity, coke ovens, other energy
  industries and biogas-upgrading electricity are left out (second-order; gas import cap
  looser by that gas). Electricity grid losses are already modelled (distribution link
  0.97, endogenous line losses), so PatEx's rate is not added (double count); calibration
  as a sensitivity in TODO. Q23 to Climact (frozen branches). Fork `docs/energy.md`.
- 2026-11-18 Audit #8 closed (fork, not pushed): 2030 TYNDP values stay ceilings only
  (realistic upper bound, not national ambitions; no build rates after 2030, results meant
  to inform policy; user). Solar of AT, CH, HU, EE, NO had no 2030 cap (EU28 run: CH 92,
  HU 70, AT 66 GW): now IRENA end-2025 + 5 × mean addition 2023–25 (AT 21.1, CH 15.9,
  HU 14.7, EE 1.8, NO 1.8 GW; `update_renewables_planned.py --from-csv`, column
  `solar_source`). Ground-PV potential extended to the 19 other EU28 countries (national
  farmland rules read 2026-11-18, shares 0.5 % / 1 %, NWE values reproduced exactly).
  Existing PV rooftop share: national data replace the proxies of SE 0.923, PT 0.482,
  RO 0.559, SI 0.545, SK 0.550 (BE, LU, NO, HR, BG, LV keep a proxy). Docs:
  `docs/energy.md`.
- 2026-11-18 pypsa2html (local, D26): decentral heat buses shared out by sector pro rata
  of their loads (agriculture heat, low-temperature industry heat where no district
  heating): SE01 balances; agriculture heat gets its bus's real fuel mix. Fork docs
  (industry, agriculture, buildings) say where PyPSA-Eur puts these loads.
- 2026-11-18 Fork `c1adfc33` (merged, not pushed): `nuclear_fleet` places each reactor
  on the zone whose onshore region contains it. The nearest bus point had put Asco 1-2
  and Vandellos 2 on Mallorca (3.0 GW in 2030, 2.0 GW in 2040) and Torness 1-2 on
  Northern Ireland. All current runs have the old placement: rerun needed.
- 2026-11-18 pypsa2html `3093a7c`: gas (supply generators, pipeline trade), hydrogen
  pipelines, crude oil and refining, nuclear losses, carbon-neutral import links read
  on the model; border-link losses outside the node. Country Sankeys of both runs
  balance except SE01 heat (0.3 TWh, no district heating).
- 2026-11-18 pypsa2html `fb5fd7c`, `8c1d4b5` (Julien's review of the 24h report): CO2
  sequestration and CO2 pipeline export / import read on the model's links (BE's 27 Mt
  were pipeline exports shown as sequestered); EU-pool carriers (oil, methanol, coal,
  uranium, biomass imports) no longer loop through a country: shortfall from / surplus
  to the EU pool, imports from outside only on the study-wide Sankey; biomass supply
  from the model's generators; industry capture as process nodes with their
  electricity; condensation heat gains (outputs above the fuel's LHV) as inflows.
  Every country's energy and carbon nodes balance (tested on the NWE and EU28 runs).
- 2026-11-18 EU28 −80 % at 3h (job 104849, 2 h 04, 126 GB) validated; vs 24h: half the
  utility solar moves to wind and tracking PV, batteries appear, fuels and capture almost
  unchanged (FINDINGS). Old runs deleted locally and on nic6 (pre-audit NWE, BE-LU-NL,
  `-was24h` copies; user), with the four old online reports and the PatEx report.
- 2026-11-18 pypsa2html `d07a772`: renewable waste CHP CC uptake in the GHG attribution,
  carbon Sankey net = atmosphere in − all uptakes (carbon-neutral import uptakes were
  missing); run tests now on the NWE reference and the EU28 run (612 passed).
- 2026-11-18 pypsa2html (local branch `can-climact`, `518b584`, not pushed): Sankey balance
  on the EU28 run, 298 → 4 imbalanced node-years: biomass supply without potential file,
  renewable waste CHP / CC (energy and capture), district solar thermal, decentral heat
  vents, waste CHP CC residual counted twice, biogas upgrading CO2 stored read as negative
  uptake (inflated each country's fossil gas carbon; emissions unaffected).
- 2026-11-18 EU28 −90 % with load shedding at 3h (job 104850): 935 TWh shed (solid biomass
  771, coal for industry 162); figures in FINDINGS.
- 2026-11-18 EU28 3h runs resubmitted (jobs 104849 / 104850): the first jobs had solved
  at 24h, because `snapshot_weightings.csv` was copied with the 24h run's resources and
  `--rerun-triggers mtime` ignores a changed `clustering.temporal`. Rerun with
  `--forcerun time_aggregation` (2920 snapshots checked).
- 2026-11-17 EU28 3h runs submitted (2040 only, overlays `eu28-3h-2040-co2-80`,
  `eu28-3h-2040-co2-90-shed`, fork `bc98d570`): jobs 104059 / 104060.
- 2026-11-17 EU28 at −80 % in 2040 (overlay `co2-cap-80-2040-eu28`, job 103919):
  feasible without bio imports and DAC; full pipeline for 28 countries in 41 min, 15 GB
  (24h). Figures in FINDINGS.
- 2026-11-17 EU28 test region (overlay `levers2-eu28-bz-bio`: 25 PatEx countries + CH,
  GB, NO, bio self-sufficient): dry run and preparation on nic6 (jobs 103880, 103909);
  fix of duplicate Swiss regions in the biomass population (fork `77c20722`). Static
  carbon balance (FINDINGS): a larger region does not close the 2040 gap with levers2.
- 2026-11-17 Municipal waste outside PyPSA-Eur's 2020–2040 sustainable-share ramp with
  `patex.renewable_waste` (fork `cf0dd5d1`, user): the 2030 renewable waste cap is the
  full ENSPRESO potential. Validated by run 103861 (ledger unchanged, CO2 = cap);
  merged into `master` (not pushed).
- 2026-11-17 Merge of `develop` into `master` (both repos, not pushed): renewable
  waste, biogas upgrading capture, ENSPRESO NUTS0 fixes (municipal waste and sludge were
  0; then lost where NUTS codes changed, fork `7518bb2c`). Validated by run
  `...-24h-2023-shift` (job 103824): ledger unchanged, CO2 = cap, correction 0;
  objective +0.7 (2030, must-burn waste) / −2.3 bn EUR (2040).
- 2026-11-17 Renewable waste, biogas upgrading capture, ENSPRESO fix (audit #7, fork
  `bf749497`, `b44cc0c7`, `7518bb2c`): PatEx's renewable waste to power and heat (bundle column `waste to
  energy renewable fuel`, `emissions.waste_to_energy`) burned in waste CHPs with or
  without capture of its biogenic CO2, capped at ENSPRESO municipal waste; biogas
  upgrading CO2 capturable; ENSPRESO municipal waste and sewage sludge were 0 since the
  2025 Eurostat population archive (fixed).
- 2026-11-17 Merge of `develop` into `master` (both repos, not pushed): carbon in
  plastics as in the inventory (correction source, realistic bound after a loose barrier
  solution in run 103752), waste CHPs with capture, CO2 report by sector, bio
  self-sufficiency option (default off, test overlay only), domestic bio production in
  the bundle. Validated by run `...-24h-2023-shift` (job 103765, 2030 and 2040):
  correction 0, ledger unchanged, CO2 = cap, objective −0.006 / −0.74 bn EUR (waste
  capture).
- 2026-11-17 Carbon in plastics as in the inventory (`patex.inventory_product_carbon`,
  fork `fe1c1120`, on in `config.patex.yaml`; user): no constraint on what makes the
  plastics; when bio or synthetic liquids end in naphtha, a CO2 correction cancels the
  removal the model would count (inventory: 0). `scripts/co2_by_sector.py`: bio credit
  first to the uses that burn the fuel (the industry line was a large negative before,
  an artefact of the proportional split; the total was right). Waste incineration
  without energy recovery (CRF 5.C) stays out of model and baseline (small, fork docs).
- 2026-11-17 Audit #7, bioenergy supply (`patex.bioenergy: self_sufficient`, user):
  no bio imports into the modelled region; domestic bio per carrier over the region <=
  min(PyPSA-Eur potential, PatEx domestic + imports); PyPSA-Eur's forced "unsustainable"
  use made an upper bound. Bundle: new `patex_supply` columns `solid biomass / biogas /
  bioliquids production` (extraction rules). Test run overlay `24h-2023-shift-bio`.
- 2026-11-17 Merge of `develop` into `master` (both repos, not pushed): audit #6,
  validated by run `...-24h-2023-shift` (job 103500, 2030 and 2040): ledger unchanged,
  CO2 = cap, existing ground PV per country as the shares, ground caps freed where
  rooftop dominates (NL 2030, BE 2040).
- 2026-11-17 Audit #6, existing PV split rooftop / ground per country
  (`renewable_limits.existing_rooftop_share_file`, fork `8f25acbb`, data `24fe9f9a`):
  rooftop share of the existing stock from national statistics (DE MaStR, IT GSE, NL
  CBS, IE SEAI, DK Energistyrelsen), the IEA PVPS NSRs (AT, ES, FR, CH) or size / owner
  proxies (CZ, EE, FI, GB, GR, HU, LT, PL), bias of each noted in the fork's
  `docs/energy.md`; the 11 countries without a split take a similar country's share or
  the mean of two (user).
- 2026-11-16 Merge of `develop` into `master` (both repos, pushed with the user's go):
  audit #1–#5b, cooling load (Hotmaps), temperature shift, GB load to DUKES, cleanup of
  docs and run overlays. Validated by run `...-24h-2023-shift` (2023 weather, 2030 and
  2040; ledger 1 for every PatEx country) and `...-24h-audit` (2013, 2030–2050).
- 2026-11-16 GB measured load scaled to DUKES "electricity available" (`patex.gb_load_dukes`,
  fork `149a9595`, user): upstream fills GB with NESO National Demand, which excludes
  embedded wind and solar (2013 → 2023: −25 % vs −13 % for UK demand); GB is a fallback
  country, so the bias went into its base load. GB's load of each weather year is scaled
  to DUKES 5.1.2 (UK consumption + losses), hourly shape kept.
- 2026-11-16 Climate of the horizon (`patex.temperature_shift`, fork `d42b3a40`, user):
  with one weather year, a growing cooling volume only raised the same peaks. A uniform
  shift per horizon is added to the weather year's outdoor temperature for the heat
  demand profile, the cooling profiles, heat-pump COPs (air, ground) and district
  heating forward temperatures (new rules `build_{daily,hourly}_heat_demand_horizon`,
  `build_patex_cooling_horizon`); annual totals stay PatEx's, the heating and cooling
  held by the measured load keep the weather year's profiles. Run config
  `24h-2023-shift`: weather year 2023 (cutout `europe-2023-sarah3-era5`), +0.3 °C in
  2030, +0.7 °C in 2040 (0.4 °C per decade, Copernicus ESOTC / C3S), 2030 and 2040 only.
- 2026-11-16 Audit #5b, electric cooling as its own load (`patex.cooling`, user) and
  negative base-load hours set to 0: bundle columns `electricity {residential,services}
  space cooling` (PatEx end use cooling by building type), taken out of `electricity base
  load` (levers2 re-exported, old bundle kept as `pypsa_inputs_before_cooling_2026-11-16`).
  New rule `build_patex_cooling`: Hotmaps generic cooling profiles (Fraunhofer ISI, H2020
  Hotmaps D2.3, CC BY 4.0: slope per country, sector, day type and local hour × daily
  mean temperature above 18 °C; table `data/hotmaps_cooling_profiles.csv` from
  `scripts/hotmaps_cooling_table.py`) on population-weighted daily cooling degree days
  per node, and today's electric cooling per country and sector from JRC-IDEES (weather
  year). In `prepare_sector_network`: today's cooling out of the measured load with those
  profiles, negative hours set to 0 (IE: JRC-IDEES electric heating above the load in 8
  cold hours, no bug), rescaling, then load `<node> electricity cooling` = PatEx cooling
  × profiles. A first version (hourly cooling degree hours above 21 °C) was far too
  peaky (run `...-24h-audit` 102269/102270: a year of cooling in a few hundred hours) and was
  replaced (user: official / most relevant methodology). Fallback countries keep cooling
  in their residual (EU-trend factor on base load + cooling). Ledger row `electric
  cooling`; pypsa2html maps the carrier to the residential/tertiary electricity demand.
- 2026-11-16 Audit #5, shape of the electricity base load (user): PyPSA-Eur removes from
  the measured load the electric heating it holds, but read it from
  `pop_weighted_energy_totals` after the PatEx override, i.e. the horizon's PatEx
  electric heating. The residual (rescaled to PatEx's base load) then changed shape with
  the horizon: winter-heavy where PatEx's electric heating is below today's (heating
  counted twice), negative in winter hours where it is above (NO 2030/2040). Now
  `main()` keeps PyPSA-Eur's `electricity {residential,services} {space,water}` before
  the override and `build_heat_demand` subtracts those (new optional argument
  `electric_heat_in_load`); heat demand stays PatEx's. Same logic as industry (today's
  `current electricity`). The residual is now the same in every horizon; the log gives
  per country its TWh, Jan/Aug ratio and minimum before rescaling and warns if negative.
  Unit test `test_patex_electric_heat_subtraction.py`. Cooling (PatEx's grows much
  faster than the rest of the base load) left in the base load for now: Q23 / audit #5b.
  Fork `367127cd`. Not yet run (batch with #3 + #4).
- 2026-11-16 No direct air capture (`sector.dac: false` in `config.patex.yaml`, user):
  removals only through BECCS. Run `...-24h-wte` relied on DAC in 2040 and 2050: the
  feasibility and cost of the cap without it are to be checked in the next batch rerun.
- 2026-11-16 Audit #4, building useful heat and district heat (fork `4ca89cac`,
  `patex.heating_efficiencies`, user): PatEx outputs building heat as final energy by
  carrier; PyPSA-Eur converted it with today's carrier mix, so heat demand fell below
  PatEx's useful heat more and more with the horizon, heat-pump heat was electricity ×
  efficiency instead of electricity + ambient heat, and the district heat share (taken
  on final heat) gave the urban central bus PatEx's district heat × efficiency. New
  `patex_pypsa.heat`: PatEx useful heat rebuilt from the final energy by carrier and
  PatEx's efficiencies and technology mix (dataset, levers of the run: new export options
  `--levers-default` / `--levers-file`, also in `run_coupled.sh`); bundle parameters
  `total {sector} {use} efficiency` = useful / final, used by PyPSA-Eur for the PatEx
  countries; district heat share on useful heat. Ledger: `building heat (useful)` with
  PatEx efficiencies, new `district heat` [TWh] row. Q1 answered (moved to the fork's
  `docs/buildings.md`); Q22 (heat-pump COP, ambient vs electricity) for Climact. levers2
  re-exported (old bundle kept as `pypsa_inputs_before_useful_2026-11-16`). Not yet run.
- 2026-11-16 Audit #3, offshore wind classes (fork `570f70c5`, user): PyPSA-Eur's
  per-class offshore potentials are kept; where a country's cap is above its potential
  (BE, DE, NL at the 2050 goal; BE in 2030) all its classes are scaled by cap /
  potential before existing capacity is subtracted per class. Before, `p_nom_max = inf`
  in every country with a goal put the whole goal in the best near-shore AC class (DE
  69 GW in a 0.94 GW class): offshore 10-20 % too cheap, capacity factor too high in
  FR/IE/GB. 2030 cap unchanged (TYNDP 2026 NT+). Norway: government goal 30 GW by 2040,
  all Norwegian waters (was ENTSO-E's 15 GW, North Sea only, buildable anywhere).
  Not yet run (batched with the next audit fixes).
- 2026-11-16 Audit #2, plastics end of life and waste-to-energy (`patex.waste_to_energy`,
  user): inventory / PatEx / 1990-baseline convention. Naphtha carbon emits only at the
  steam cracker and where PatEx burns non-renewable waste for power and heat; that waste
  (new bundle columns `waste to energy fuel` / `co2`, PatEx power factor) must be burned
  in waste CHPs within the year (HVC stores, no `HVC to air`); the rest stays in products.
  Fallback countries: Eurostat share of the EU (TI_EHG_E, W6100_6220). CRF 5.C left out
  of model and baseline. Before: `HVC to air` emitted nothing and was free, so waste
  CHPs never ran and the waste-to-energy CO2 of the baseline was missing. levers2
  re-exported (old bundle kept as `pypsa_inputs_before_wte_2026-11-16`). Ledger and
  `co2_by_sector` (sector "waste to energy") updated; pypsa2html carbon balance feeds
  the waste CHP node from the naphtha node.
  Validated on run `...-24h-wte` (nic6): per country waste burned and CO2 equal the
  bundle in every horizon, no `HVC to air`, CO2 cap closes.
- 2026-11-12 Ammonia route optimised by PyPSA-Eur (fork `1ffbdab0`, PATEX_PyPSA
  `5af6d72`, user): NH3 demand = PatEx ammonia production × 5.166 MWh/t; ammonia's
  energy and process CO2 leave the industry carriers (`routes` target); export stops if
  industry + routes ≠ PatEx totals. Same for fallback countries. Methanol unchanged: no
  methanol material in PatEx (Q20). Urea / ammonia CO2 factor: Q21. levers2 bundle
  re-exported; run `...-24h-nh3` on nic6 (95899/95900).
  Validated 2026-11-16: loads equal the bundle in every PatEx country, sector and
  horizon; CO2 cap closes; GB has industry. The fallback base-load factor lets the NO
  residual load grow with the horizon (audit #5, electric heating subtracted per horizon).
- 2026-11-12 Countries outside PatEx on PatEx's EU trend (fork `4226f072`,
  PATEX_PyPSA `d9d87ea`, `patex.fallback_demand: eu_trend`, user): GB/NO/CH start from
  their own 2023 data (industry: Eurostat / UNFCCC relative to the PatEx countries) and
  follow the relative change of the PatEx sum; fuel shares proportional when falling,
  catch-up on the remainder when rising; base load as a factor on the measured load.
  Validation run `...-24h-fb` on nic6 (95822/95823).
- 2026-11-12 Audit #1 (fork `d8b6c1b9`): GB had no industry (Eurostat zeros after Brexit
  with `industry.reference_year: 2023`) and no non-EU country had non-ferrous production
  (label mismatch with JRC-IDEES 2023). Fixed upstream behaviour: latest Eurostat year
  with data (GB 2019), labels matched; build stops if a country has no industry.
  Needs a full rerun (runs 95527–95530 predate it).
- 2026-11-12 Rooftop cap at 50 % of the technical potential (fork `850885ed`,
  `renewable_limits.rooftop_pv_share: 0.5`, user): 749 GW for the 9 countries.
  nic6: 2h run `...-2h-grid-pv` (91082) failed out of memory at 68.4 GB (solver
  ordering, 2030); 3h `...-3h-grid-pv` (91050) done, MaxRSS 41.3 GiB; both used the
  2026-11-10 caps.
- 2026-11-12 Rooftop PV potential (fork `8e8fa670`, `renewable_limits.rooftop_pv_file`,
  user: JRC 2026, 100 % of the technical potential): country totals spread by
  population instead of 2 kW per inhabitant. GW: BE 72, DE 429, DK 48, FR 386, GB 369
  (ENSPRESO × 4.51), IE 30, LU 3.4, NL 92, NO 77 (Multiconsult); was 493 GW in total,
  now 1,497. Literature review in `private_notes/renewables_research/rooftop_2026-11-12.md`.
- 2026-11-12 Ground PV potential, stricter (fork `850f028c`, user: "potentials seem high"):
  no natural land (other land = brownfield and corridors only); farmland = CORINE 12–20
  outside Natura 2000, WDPA and EEA High Nature Value farmland, national shares applied
  to that area (DE too: 115 GW instead of the EEG's 177.5); cells excluded by centre /
  majority. Caps GW: BE 11, DE 149, DK 57, FR 150, GB 131, IE 43, LU 1.0, NL 17, NO 4.7
  (total 565, was 1,493 in the morning, 1,723 on 11-10). `--keep-landscape` variant
  (IUCN V eligible): DE 179, FR 165, GB 150.
- 2026-11-12 Ground PV potential, user's choices (fork `fa2d2e5f`): other land =
  Tröndle et al. (2019) rule (WDPA + Natura out, slope <= 10°, 10 % at 80 MW/km²) on
  natural open land plus brownfield and road/rail corridors (CORINE 3, 4, 7–9); CORINE 29
  dropped; 1 ha/MW kept (2.25 ha/MW = sensitivity). Slope computed from GEBCO by the
  script (`--gebco`); WDPA 2025+ schema (`REALM`) handled. National farmland rules read
  in the official texts (FR, NL, Wallonia, IE, DK, LU, NO; Flanders and IE's CAP25 target
  secondary): wording corrected, shares unchanged (no text sets a quantity). Caps
  in `data/ground_pv_potential.csv` (BE 14, DE 209, FR 238, GB 259, NL 19, NO 629 GW).
  The nic6 runs `...-3h-grid-pv` / `...-2h-grid-pv` used the previous caps.
- 2026-11-10 Ground-mounted PV potential per country (fork `25f56a2c`,
  `renewable_limits.ground_pv_file`, user): farmland share from national rules (DE: EEG
  ceiling 177.5 GW) + other eligible land at PyPSA-Eur's rule. Run 3h with network costs
  and PV caps launched (91049/91050); Tröndle variant of the other land computed
  (`update_ground_pv_potential.py --wdpa --slope`, not applied); 2h run launched
  (91081/91082).
- 2026-11-10 pypsa2html `8551ff8` (report review R7–R13): emissions charts equal the
  model's net CO2 (carbon-neutral import uptakes, discovered atmosphere ports, coal
  supply generator); self-sufficiency split into electricity / molecules / primary
  with gross pairwise electricity flows; small bar items merged into "Other" (2 %);
  NH3 out of the hydrogen demand group; "EU" group node in the report config. Four
  reports published (cap-50, −90 % 24h, −90 % 3h, −90 % 24h network costs).
- 2026-11-10 Network costs (fork `6c4e26a1` + `7ed4fe29`, user): one central regulated
  discount rate for network assets (`network_costs.discount_rate`, 4 % real; the 3.5 %
  set through `costs.overwrites` was ignored and is replaced), offshore wind
  connections included, distribution 620 €/kW, rooftop PV hosting 120 €/kWp, industry at
  transmission level off the LV bus (option `distribution_grid`), reversed DC twins no
  longer priced a converter pair (with `patex.enable`). Runs: 3h −90 % optimal
  (90617/90618); network-cost run launched (90694/90695); 3h report published.
- 2026-11-10 pypsa2html `2d8930d`: stacked bars sorted per bar (legend = first bar);
  carbon Sankey oil node conserves carbon (network oil intensity, refinery CO2 in,
  naphtha carbon kept in products) and a carbon imbalance check (build + tests);
  `568560a`: gas (network intensity, feedstock carbon kept in products) and methanol
  (country trade = node residual) likewise.
- 2026-11-10 Run `patex-levers2-nwe-bz-co2-90-2040-24h` optimal (nic6 90590/90591),
  published with the cap-50 NWE report rebuilt (pypsa2html `8d4f509`: bars ordered largest
  first by the earliest horizon, methanol storage shown); BE-LU-NL reports removed from
  caneurope (user). `config/patex/3h.yaml` (3-hourly overlay), run launched (90617/90618).
  Review of the report: `private_notes/REPORT_REVIEW.md`.
- 2026-11-10 `patex.fallback_import_caps: eu_per_capita` (user): import cap of each
  modelled non-PatEx country (GB, NO, CH) per fuel = EU import cap per person (PatEx caps,
  imports + production gap, of every bundle country / their population) × its
  population; population from JRC ARDECO (`SNPTD`, PyPSA-Eur's own source). Replaces its
  Eurostat imports (cap 0 for H2 / methanol / NH3 / synthetic fuels); domestic caps
  unchanged. Overlay `config/patex/co2-cap-90-2040-24h.yaml` (−50 % 2030, −90 % 2040 and
  2050). pypsa2html (local branch `can-climact`): page "Imports and self-sufficiency"
  (imports per vector and supply region from outside / from modelled regions, cap, use,
  dual; electricity exchanges; self-sufficiency per region). Run
  `patex-levers2-nwe-bz-co2-90-2040-24h` launched on nic6.
- 2026-11-09 `import_limits.transit_penalty` (0.01 EUR/MWh, user: trade with modelled
  non-EU countries at the cost of foreign imports, no fuel routed through the other side):
  tie-break on pool flows and on gas / H2 pipelines crossing the EU / non-EU boundary.
  NW Europe report published (caneurope `pypsa_results/patex-levers2-nwe-bz-co2-cap-50-24h/`).
- 2026-11-09 `import_limits`: EU-wide fuel pools (oil, coal, methanol, NH3) split per
  region (user): own import / production copies for each non-PatEx country, net annual
  flow of each into the pool counted as EU import (or as its own import); demand located
  (`regional_coal_demand`, `regional_methanol_demand`, `ammonia: regional` in
  `config.patex.yaml`). Electricity: no cap (self-sufficiency indicators). CO2 storage
  2030 change of the same day reverted (FID / built sites only in 2030, PatEx total).
- 2026-11-09 `import_limits` with non-PatEx countries (GB, NO): caps per region — PatEx
  countries together (PatEx imports; gross gas / H2 pipeline inflow from GB, NO counts as
  EU import) and each other country (Eurostat imports and production, latest year with
  data: GB 2019); EU-wide-bus fuels one summed cap. Tests; `docs/energy.md`. Run overlay
  `config/patex/levers2-nwe-bz.yaml` (GB, IE, Benelux, DE, FR, DK, NO; bidding zones;
  4 resource classes).
- 2026-11-09 T30 `interconnection_limits` on a physical basis (user): cap = factor[h] ×
  (usable capacity of PyPSA-Eur's grid + TYNDP 2024 transfer-capacity increase of the
  cross-border projects commissioned 2026..h, statuses 2–4, not already in PyPSA-Eur's
  TYNDP 2020 lines); `data/interconnection_projects_tyndp2024.csv`,
  `scripts/update_interconnection_projects.py`; NTCs logged for comparison only. Replaces
  the NTC-based cap of the entry below. `docs/energy.md` rewritten.
- 2026-11-09 T30 `interconnection_limits` (new top-level config section, standalone,
  default off; `scripts/_interconnection_limits.py`, `compose_network`, `solve_network`):
  usable cross-border capacity per border (AC × s_max_pu + DC, existing and new) ≤
  factor[horizon] × TYNDP 2026 reference-grid NTC 2030 (`data/interconnection_ntc_2030.csv`,
  `scripts/update_interconnection_ntc.py`); factor 1.0 in 2030, 1.5 after (config); existing
  above the cap kept, not expanded. Tests; `docs/energy.md`. On in `config.patex.yaml`.
- 2026-11-09 T31 `renewable_limits` (new top-level config section, standalone, default
  off; `scripts/_renewable_limits.py`, applied in `compose_network`, constraint in
  `solve_network`): offshore wind per country capped at its TEN-E 2050 goal at every
  horizon (`data/offshore_wind_goals.csv`, Member States' goals of January 2023 read in
  ENTSO-E's ONDP 2024), PyPSA-Eur's per-node offshore potential lifted there; 2030 onshore,
  offshore and solar capped at TYNDP 2026 National Trends+
  (`data/renewables_planned_2030.csv`, `scripts/update_renewables_planned.py`); existing
  capacity counted. Tests; `docs/energy.md`. On in `config.patex.yaml` and the PatEx test.
- 2026-11-09 T32 `co2_storage` (new top-level config section, standalone, default off;
  `scripts/_co2_storage.py`): CO2 sequestered per country and year capped at the
  injection capacity of its storage projects from the IEA CCUS Projects Database
  (`data/co2_storage_projects.csv`, `scripts/update_co2_storage_projects.py`, KAPSARC open
  copy or the IEA file); `GlobalConstraint` type `co2_storage_limit` per country, solved
  on all build years of the `co2 sequestered` stores (fixes upstream's per-build-year
  CO2StoP ceiling under myopic foresight, as PyPSA-Wal); CO2StoP `e_nom_max` removed.
  `patex.co2_sequestration` (true): total cap = PatEx CO2 stored over the modelled
  countries, instead of `sector.co2_sequestration_potential`. Tests; `docs/energy.md`.
  On in `config.patex.yaml` and the PatEx test config.
- 2026-11-09 T16 `ev_flexibility` (new top-level config section, standalone, default off;
  `scripts/_ev_flexibility.py`, `add_EVs`): Elia AdeqFlex 2025 market share flexible,
  inflexible load `land transport EV inflexible` on Elia's charging curves (local time
  per country; moved to low voltage), Elia availability, 60 kWh, no V2G; flexible load
  net of the charger loss. `patex.phev_fleet_factor` (0). Data `data/ev_charging/`.
  Tests; `docs/transport.md`. On in `config.patex.yaml`.
- 2026-11-07 `nuclear_fleet`: a horizon without any usable reactor no longer fails
  (BE-LU-NL 2040, found by the T37 run); test.
- 2026-11-07 `data/nuclear_fleet.csv` from IAEA PRIS (status, net MW, grid year per unit;
  `scripts/update_nuclear_fleet_from_pris.py`, raw `data/nuclear_pris.csv`).
- 2026-11-07 `nuclear_fleet.min_remaining_years` 5 → 4 (user): BE's Doel 4 / Tihange 3
  (end 2035) now in the 2030 horizon.
- 2026-11-07 T34 `nuclear_fleet` (new top-level config section, standalone, default off;
  `scripts/_nuclear_fleet.py`, applied in `compose_network` after the brownfield step):
  per-reactor links from `data/nuclear_fleet.csv`, duplicate generators removed, uranium
  supply, lifetime extension and must-run; `test/test_nuclear_fleet.py`; `docs/energy.md`.
  `config.patex.yaml`: on, 50 years default, margin 0.10. Colours for oil / coal production.
- 2026-11-07 T29 `import_limits` (new top-level config section, standalone, default off;
  `scripts/_import_limits_config.py`): caps on gross imports per fuel for the whole region
  and on domestic gas / oil / coal (`GlobalConstraint` types `import_limit` /
  `domestic_limit`, `solve_network.add_supply_limits_per_fuel`); gas fields split from the
  entries (`gas production`); `add_bio_imports` (`import biogas`, `import bioliquids`);
  `add_domestic_supply`. PatEx hook `patex.import_limits` (`patex_supply_{h}.csv`, Eurostat
  production for the gap). `config.patex.yaml`: import options on. Overlay
  `config/patex/co2-cap-50-24h.yaml`. Plot colours; `docs/energy.md`.
- 2026-11-06 T18 non-electric cooking: `add_patex_cooking_loads` (flat loads per fuel, links
  with the fuel's CO2, `H2 for cooking`), cooking columns split like PyPSA-Eur's cooking
  totals. T19 district heating losses: `add_heat` gets `no_district_heating_loss` (PatEx
  countries), `add_patex_district_heating_losses` (PatEx rate on building + industry heat of
  each urban central bus, `patex.district_heating`). Plot colours; `docs/buildings.md`,
  `docs/energy.md`.
- 2026-11-06 Pushed `develop` to origin (user consent).
- 2026-11-05 Gas storage from working gas, no clip (behind `patex.enable`;
  `build_gas_input_locations` param `patex_enable`); `docs/energy.md`.
- 2026-11-05 T27 reverted: no `scale_patex_industry_co2`, no industry intensity file; physical
  factors; `docs/energy.md` explains why (CRF calibration not transferred). Test overlay
  without cap at 24h (fast chain test).
- 2026-11-05 T26/T27: `scale_patex_industry_co2` (industry CO2 ports per country with PatEx's
  CRF-calibrated factors); `oil_refining_emissions` from the bundle; rules pass
  `patex_industry_co2_intensity_{h}.csv`; `compose_network` skips the `oil refining` row;
  `docs/energy.md` (calibration, refineries), `docs/README.md`.
- 2026-11-05 T24: `oil for industry` load (burnt industry liquids, oil CO2) in
  `add_industry`; `build_industrial_energy_demand_per_node` requires the column and sets the
  PatEx-only columns (`methane feedstock`, `oil for industry`) to 0 for fallback countries;
  plot colour; `docs/industry.md`.
- 2026-11-05 `docs/energy.md`, `docs/README.md`: CO2 accounting rule (process emissions from
  PatEx, every other emission computed by PyPSA-Eur with PatEx's fuel factors).
- 2026-11-05 BE-LU-NL overlays: solve `mem_mb` 25000, Gurobi 16 threads (measured on nic6);
  test overlay without CO2 cap: no `co2_stored` interactive map (empty balance without cap).
- 2026-11-03 Rule `build_patex_report` (`rules/patex.smk`, not in `all`).
- 2026-11-03 Pushed `master` and `develop` to origin (user consent).

- 2026-11-03 Remaining PatEx inputs, behind `patex.enable` (`MODEL_CHANGES.md`):
  process emissions and `ammonia`/`methanol` = 0 (industry file), `gas feedstock for
  industry` load without CO2, CO2 intensity of gas/oil/coal from the bundle
  (`compose_network.py`), district heating share from PatEx
  (`build_district_heat_share.py`), land-transport loads scaled per fuel and EV fleet
  from PatEx (`add_land_transport`, `add_EVs(number_evs=)`); config flags
  `co2_intensity`, `district_heating`. Upstream test: objective 570,205,121 (−0.0004 %).
- 2026-11-03 PatEx hooks, behind `patex.enable` (`pypsa_eur_integration/README.md`):
  `patex:` config section (in `config.default.yaml` and schema), rule
  `build_patex_demands`, energy totals, industry, base load, land transport (distance and
  shares per node), international shipping; `config/config.patex.yaml` (with T1 machinery
  shares, `"NO"` quoted), `config/test/config.patex.yaml`. Upstream test unchanged.
- 2026-11-03 New fork cloned from upstream `d02406c4`; `develop` created, `upstream`
  remote set. The old checkout (`Julien2000info/pypsa-eur`, no own commits) is removed.

- 2026-11-02 Added remote `upstream` (PyPSA/pypsa-eur), fast-forwarded `master` by 3
  upstream commits (`8d4b7d30`), created `develop`.

- 2026-11-04 `config/patex/levers2-be-lu-nl.yaml`: run overlay for BE, LU, NL (levers 2
  bundle, 10 nodes, 3h, solve memory 60 GB, Gurobi 32 threads);
  `config/patex/test-no-co2-cap.yaml`: technical test without CO2 cap (T11 open).
- 2026-11-04 `patex.plastics_eol_co2` (default false, PatEx convention) and
  `industry.waste_to_energy: true` in `config.patex.yaml` (T23); `docs/`: data flow per
  sector (buildings, transport, industry, agriculture, energy).
- 2026-11-04 Industry hydrogen split over nodes by gross uses (T22).
- 2026-11-05 T15, behind `patex.enable`: `add_shipping` fuel shares per country from
  PatEx, energy per fuel without conversion (config shares unchanged otherwise:
  refactored to per-node shares, same loads); `add_gas_vehicles` (new, gas road on the gas
  bus with CO2, ICE profile); `add_patex_transport_loads` (new: rail / aviation / shipping
  electricity with the base-load shape, H2 for rail flat); PatEx-only columns split like
  the related PyPSA-Eur column (`hydrogen road` now like `total road`, was population);
  old bundles fail (re-export). PatEx configs: colours of the new carriers, no methanol
  interactive map (empty without methanol ships). `docs/transport.md`, `energy.md`.
- 2026-11-05 `docs/<sector>.md`: "Why" sections (settled reasons moved from
  `SOFTLINKING_PLAN.md`, incl. the chlor-alkali research in `industry.md`).

## PatEx

Not modified. Used as is (`patex run`, dataset `47.x.4` on S3).

## PATEX_PyPSA

### 2026-12-14 — Electricity supply mix as one stacked area chart

Key figures of every node: the electricity mix pie (one button per horizon) became one
stacked area chart from the 2025 statistics to 2040 (user; pypsa2html `0e3c7a2`, D32).
Same groups and colours. Only the key-figures pages of the three published runs were rebuilt.

### 2026-12-01 — Report layout from Julien's `html_report` notes

- `scripts/pypsa2html_config.py`: key figures, emissions and Sankeys built per country, EU
  and all countries only (pypsa2html `output.aggregate_pages`, `e362b4b`); key-figures page
  = table (system cost, net GHG, capture and its origins, storage, utilisation, final and
  primary energy, self-sufficiency, net electricity import, battery discharge,
  curtailment, price statistics), electricity mix pie (year selector), capacity panels
  (PV, wind, batteries, electrolysis; storage by type) read on the networks; emissions
  page = by sector and by source.
- Primary energy of a region (Julien's choice): its share of the study-wide crude
  (refined oil and refinery losses), pro rata to its draw on the EU oil pool
  (pypsa2html `84d3176`); countries add up to the study-wide figure.
- Sankey balance fixes (pypsa2html `84d3176`), found with a tight-tolerance check of every
  region: gas carbon at the network's (PatEx) intensity; electricity trade over border
  branches only (internal line losses were booked as exports, which also inflated net
  exports and electricity self-sufficiency of the EU group and multi-zone countries); AC
  line losses as an edge; H2 compression electricity as a loss; naphtha process CO2 no
  longer booked as oil losses; home-battery losses no longer drawn twice.

### 2026-11-09 — T32 PatEx CO2 stored in the bundle

- Rule `co2 stored` (`patex_parameters_{h}.csv`, Mt/a): `clm_total-emissions-CCS` × −1;
  a country below 0 (PatEx's CO2 deficit booked as negative storage) is set to 0 at export
  with a warning (`export.CLIP_AT_ZERO`). Caps the total CO2 sequestration in the fork
  (`patex.co2_sequestration`). levers2 bundle re-exported.
- `check_network_ledger.py`: total sequestration cap vs PatEx, per-country caps and CO2
  sequestered. Tests.

### 2026-11-09 — T16 BEV and PHEV fleets

- Export `number bev` and `number phev` instead of `number evs`; ledger: EV grid draw
  (flexible / charger efficiency + inflexible) and fleet behind the chargers. Test.

### 2026-11-07 — CO2-cap run (T36) and its post-processing

- `co2_by_sector.py`: CO2 taken up on port 0 (carbon-neutral imports), imports as fuel
  supply; the sector total equals the CO2 in the atmosphere (= the cap).
- `CLUSTER_NIC6.md`: job sizes measured for a 24h run.

### 2026-11-07 — T29 supply caps in the bundle

- Export `patex_supply_{h}.csv`: gross imports per fuel (supply Sankey `source = import`,
  bioenergy `origin = import`) and `<fuel> production` (primary production of gas, oil,
  coal); methanol / NH3 = 0; rest of the supply Sankey and domestic bioenergy ignored.
- `check_network_ledger.py`: supply caps of the network vs the bundle. Test.

### 2026-11-06 — T18 cooking per fuel, T19 PatEx district heating loss rate

- Export: `{gas,oil,solid biomass,coal,hydrogen} cooking` (energy totals), `district heating
  loss` (parameters: heat distribution losses / heat delivered from
  `elc_energy-sankey-detailed`; rest of that Sankey explicitly ignored, coverage stays empty).
- Report Sankey: non-electric cooking goes to `Building cooking (non-electric)`.
- `check_network_ledger.py`: cooking per fuel, district heating loss rate, cooking CO2
  intensities; `co2_by_sector.py`: cooking carriers → buildings. Tests.
- `levers2` bundle re-exported; BE 2030 test ledger all 1.0000 (building heat now exact).
- Pushed `develop` (user consent, before this change).

### 2026-11-05 — T35: CO2 per sector with bio credits on consumers

- `scripts/co2_by_sector.py` (+ test): per country and sector, gross / bio credit / net;
  the bio credit of the gas, oil and methanol pools goes to their consumers (mass balance).

### 2026-11-05 — T27 reverted: PatEx's CRF calibration not transferred

- `emissions.industry_co2_intensity` and `patex_industry_co2_intensity_{h}.csv` removed;
  solid waste CO2 back to PatEx's factor; ledger checks the fuel factors. PatEx calibrates
  every sector on the inventory; its rates partly move emissions between sectors, which
  PyPSA-Eur counts physically. Baseline consistency moves to T11.

### 2026-11-05 — T26, T27: refinery CO2 and CRF-calibrated industry CO2

- `emissions.industry_co2_intensity`: per country and fuel, PatEx's industry factor ×
  its CRF calibration rates (per material, weighted by the fuel's use) →
  `patex_industry_co2_intensity_{h}.csv`; solid waste CO2 calibrated the same way.
- `emissions.refinery_co2_intensity`: refinery emissions before capture / refinery output
  → row `oil refining` of `patex_co2_intensity_{h}.csv`.
- Ledger: refinery and per-country industry factors; tests (calibration reproduces
  PatEx's combustion CO2).

### 2026-11-05 — T24: burnt industry oil with CO2

- `data/extraction_rules.csv`: `naphtha` = liquid feedstock only; new `oil for industry` =
  burnt liquids. Sankey node `Industry oil`; ledger check `industry oil`; test.
- Found by the CO2 accounting check (T24–T27): the CO2 of oil burnt in industry was lost in
  PyPSA-Eur's plastics chain.

### 2026-11-05 — T15: one load per transport fuel

- `data/extraction_rules.csv`: new `gas road`, `hydrogen rail`, `electricity aviation`,
  `electricity navigation`, `hydrogen navigation`; rail, aviation and shipping electricity
  out of `electricity base load`.
- `data/sankey_nodes.csv`, `sankey_flows.csv`: Land transport gas, Rail electricity /
  hydrogen, Aviation electricity, Shipping oil / hydrogen / electricity.
- `transport.land_transport_scale`: any engine column (gas). Ledger script: the new loads.
- `OPEN_QUESTIONS.md` Q14 (methanol / ammonia ships absent from PatEx), `MODEL_CHANGES.md`.

### 2026-11-05 — SOFTLINKING_PLAN.md → OPEN_QUESTIONS.md

- The plan is past: `OPEN_QUESTIONS.md` keeps only the open questions (Q1, Q3, Q5, Q8,
  Q9 kept; new Q10–Q16, incl. Q14 methanol / ammonia ships absent from PatEx). Closed
  questions, steps and the TIMES comparison removed; settled reasons moved to the fork's
  `docs/<sector>.md` ("Why"), the pitfalls table to `MODEL_CHANGES.md`, the 25-country
  PatEx run command and fallback countries to the README.

### 2026-11-04 — Cluster nic6 and pypsa2html

- `scripts/cluster/nic6_env.sh`, `scripts/cluster/pypsa_job.sh`: environment and generic
  Slurm job (any config files, snakemake on the job's cores and memory).
- `scripts/pypsa2html_config.py`: pypsa2html project config for one run, country groups
  from `n.buses.country` (any country set), network pattern `solved_{horizon}.nc`.

### 2026-11-04 — Docs cleanup

- `pypsa_eur_integration/` removed (one README repeating `MODEL_CHANGES.md` and the
  install notes); its content is in README, section "PyPSA-Eur side", with the BE test
  command. README layout lists the docs and `private_notes/`; test commands as in both envs.
- `SOFTLINKING_PLAN.md`: status, report row, district heating losses (T19) updated.
- `TODO.md`: T5, T18, T19 brought in line with the handover proposals.

### 2026-11-03 — Report: Sankey and PatEx indicators

- `patex_pypsa/sankey.py`, `data/sankey_flows.csv`, `data/sankey_nodes.csv`: every PatEx
  demand row once, fuel → sector → PyPSA-Eur input; reconciliation with the bundle.
- `patex_pypsa/indicators.py`, `data/indicators.csv`: PatEx output series.
- `patex_pypsa/pages.py`, CLI `report`: HTML pages (after TIMES_PyPSA), `run_coupled.sh`
  builds them. Export writes `sankey_flows.csv` and `patex_indicators.csv`.
- `extraction.signed_sum` (moved from the ledger script).

### 2026-11-03 — CO2, process emissions, district heating, EV fleet

- `MODEL_CHANGES.md`: what is passed and changed in each model, and why (for review).
- Rules: process emissions (olefins apart), `methane feedstock`, solid waste (→ CO2 at
  export), electric aviation/shipping into `electricity base load`, `district heat`,
  `number evs`. `ammonia`, `methanol` = 0.
- `patex_pypsa/emissions.py`: PatEx CO2 factors (dataset) → `patex_co2_intensity_{h}.csv`;
  `export-coupling --dataset`. New bundle files `patex_parameters_{h}.csv`,
  `patex_co2_factors.csv`.
- `patex_pypsa/transport.py`: `land_transport_scale` replaces `land_transport_from_energy`.
- Long table: `TWh` column → `value` + `unit` (a category mixing units fails).
- `check_network_ledger.py`: process emissions, feedstock gas, EV fleet, district heating
  share, CO2 intensities.

### 2026-11-03 — Hooks applied, land transport, ledger check

- `patex_pypsa/transport.py` (`land_transport_from_energy`): PatEx road energy by carrier
  → PyPSA-Eur driven distance and EV / fuel-cell / ICE shares per node.
- `extraction_rules.csv`: new column `hydrogen road`.
- `scripts/check_network_ledger.py`: composed network loads vs bundle, per country.
- `pypsa_eur_integration/`: the file copies are removed (they live in the fork); the
  README now documents the applied hooks.
- Paths `../../pypsa-eur` → `../../PyPSA-Eur-CANEU`; `origin` set to
  `IntSusEnergySystems/PatEx-PyPSA` (not pushed).

### 2026-11-02 — Agriculture split by use (`2941a7d`)

- `patex_pypsa/agriculture.py`, `data/agriculture_use_shares.csv`: PatEx agriculture by
  carrier → PyPSA-Eur electricity / heat / machinery, with the JRC-IDEES 2021 shares of
  each country (EU27 fallback). CLI `build-agriculture-shares`.
- Rules: agriculture extracted by carrier group; PatEx gasoline grouped with fuel oil.
- Electric machinery goes into `total agriculture electricity`; machinery = liquid fuel.
- `scripts/check_agriculture_split.py`: base-year check against IDEES.
- `config.patex.yaml`: machinery shares left commented out (TODO T1).

### 2026-11-02 — First version (`ddf5386`)

- Package `patex_pypsa`: read `patex run -o` pickles, signed extraction rules,
  coverage/sign/horizon checks, coupling bundle with manifest, country → node allocation.
- `data/extraction_rules.csv`, `data/mapping_countries.csv` (EL→GR, UK→GB).
- `pypsa_eur_integration/`: `patex:` config section, `build_patex_demands` rule, hooks
  documented; `fallback_countries` for AL BA CH GB ME MK NO RS XK.
- `scripts/run_coupled.sh`, tests (both environments).
