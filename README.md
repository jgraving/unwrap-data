# unwrap-data

Datasets and model fits for the `jgraving/unwrap` analysis notebooks and the
paper *Unwrapping Circular Statistics with Bayesian Multilevel Models*. Kept in
a separate repository so that `unwrap` itself stays small — clone or download
only the parts you actually need. The `unwrap.datasets` loaders (Python) and
`ensure_data` (R) fetch it for you.

The two locust experiments were conducted at different times by different
people; their data live in separate directories and are unrelated.

## `directional/` — locust directional-preference data

Per-individual raw tracking data from the Sayin et al. (2025) VR directional
experiment. Each file is one locust's full trajectory.

- Split **losslessly** from the original `XY_raw_50cm_.h5` (32 animals,
  `XY_raw_50cm__*.parquet`) and `XY_raw_8cm_.h5` (22 animals,
  `XY_raw_8cm__*.parquet`) tables. The split files reassemble to exactly
  the original 6,247,337 rows.
- Columns: `X` (float64), `Y` (float64), `fname` (str, the animal/trip id
  also encoded in the filename).
- The original `.h5` files are >100 MB each (git limit); these per-animal
  parquets are the same data in a form that git can carry.

Downstream preprocessing (rediscretization to fixed step length, direction
annotation) is in the `unwrap` repo and in
`jgraving/sayin_locust_mixture_model`.

## `density_order/` — locust density/order data

Raw tracking data from the density-order experiment, as parquets switched
from the original tracking-export format (no further raw form exists).
Files are size-capped parts, not logical units — read them all:

```python
import glob, pandas as pd
files = sorted(glob.glob("density_order/*.parquet"))
df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
```

- Columns: `X` (float64), `Y` (float64), `fname` (str), `loss` (float),
  `order` (float; local orientation order parameter), `density` (float;
  local neighbour density), `groups` (int; trial grouping).
- 107 files, 53,226,544 rows in total.

## `beetle_security_light/` — beetle security-light preference data

Beetles' heading in a light-on vs. light-off apparatus, from the 2019
security-light experiment. Single tab-separated file (one row per beetle,
trial, and stimulus presentation):

- `beetle_security_light/SecurityLightBergsig.txt`
  (`Experiment`, `Beetle`, `Trial`, `Heading` in degrees).

The `unwrap/notebooks/beetle_light_pollution/` notebook loads it, converts headings to radians,
and refits a circular mixture model of light preference per beetle.

## `zebra_bearings/` — zebra escape-bearings data

Grevy's zebra positions and bearings before and after a drone approach, for
flights (observations) 066, 074, 083 and 088 (the input to
`unwrap/notebooks/zebra_group_escape/`):

- `zebra_bearings/zebra_bearings_blocks.parquet` — preprocessed block bearings
  (300-frame mean direction per track and condition):
  `Track` str, `Observation` str, `Condition` ordered str
  {`pre-approach`, `post-approach`}, `HeadingRadians` float64,
  `PostStimulus` int. 5,417 rows (observation088, all tracks with both
  conditions).
  This is an *exported view* of the raw data below — it can be reproduced
  exactly from `zebra_bearings/raw/`.
- `zebra_bearings/raw/*.parquet` — the raw per-frame bearings, one file per
  Grevy's zebra track (59 files across the four flights, 3,897,536 frames). Columns:
  `observation` (str), `track_number` (str), `frame` (int),
  `compass_bearing` (float, degrees), `pre_scare` (bool), `row_index` (int,
  the row number in the original CSV; needed to reassemble the exact
  original ordering). Split losslessly from `zebra_bearings.csv`; the files
  reassemble to exactly the original 3,897,536 rows.

  Note on `pre_scare`: in the raw files this flag flips at frame **53,903 for
  every observation**, which is `observation053`'s scare frame; the converter
  in the original `zebra_bearings.ipynb` looked up
  `scares[scares.observation == 'observation053']['scare_frame'][0]` inside
  the per-observation loop, so one row was used for all. The correct
  per-observation frames are in `scare_frames.csv` (066: 61,459; 074: 69,710;
  083: 75,405; 088: 72,703); analyses should take the cutoff from there per
  observation. `zebra_bearings.csv` carries the same flag, and
  `zebra_bearings_blocks.parquet`'s `PostStimulus` inherited the mistake
  (088 blocks split at 53,903, not 72,703). The raw files are kept as-is.
- `zebra_bearings/postures/observationXXX-i.parquet` — animal positions
  (UTM 37N meters) for the 59 Grevy's zebra tracks of flights 066, 074, 083
  and 088, one file per track (`frame`, `track_number`, `kp0_x`, `kp0_y`).
  Keypoint 0 is the animal centre, i.e. its trajectory. Track names match
  `raw/` and `spp_ids.csv` (`observationXXX-i` is track index `i`).
  Exported from the original posture arrays by
  `tools/prepare_zebra_map_data.py` in the `unwrap` repo.
- `zebra_panel_a/postures_observation088.parquet` — full posture keypoints
  (`frame`, `track_number`, `kp0_x..kp9_y`, UTM 37N meters) for the 18
  tracks of `observation088`, limited to the frames drawn in the escape-map
  figure's two callouts and its step panel (frames 13,052–13,159, i.e.
  13,100 ± 48 plus the focal step to 13,159, and 76,470 ± 48; 3,690 rows).
  Keypoints 8 (rump) and 3 (shoulder) are the body axis whose bearings are
  in `raw/`.
- `zebra_panel_a/088-5_f13100.jpg`, `088-5_f76470.jpg` and `extents.json` —
  the two cropped drone video frames drawn in the escape-map figure's callouts,
  with their map extents.
- `zebra_bearings/mosaic/manifest.json` + `tile_{000..007}.png` — a
  native-resolution (0.02707 m/px), lossless RGBA crop of the aerial
  orthomosaic `riverside4_5_11_merge_transparent_mosaic_group1.tif`
  (38645x44856 px, UTM 37N, EPSG:32637) covering the escape-map panel
  window (x 267510-267695, y 37275-37785 m), stored as PNG row-strips with
  the extent, CRS and per-tile row offsets in the manifest so the loader can
  stitch (and window) without GDAL. Each PNG decodes to exactly the pixels
  written (verified). Produced by `tools/prepare_zebra_map_data.py`.
- `zebra_bearings/scare_frames.csv` / `zebra_bearings/spp_ids.csv` — the two
  original metadata side-files (stimulus frame per observation; species per
  track) that the bearing preprocessing consumed. The processed `pre_scare`
  / condition columns already encode their effect; these are kept for
  provenance and to re-derive bearings from postures.

## `goldshtein_bats/` — bat homing-tracking data

Raw data for `unwrap/notebooks/bat_homing/` — post-localization homing
tracks of wild bats between their roost and a distant feeding site, with
each track tagged with a destination (roost vs lake). Columns are in the
original tracking-export layout; see the notebook for the coordinate
transform to web-mercator.

- `goldshtein_bats/dataAll_trackDest.xls` — the main input: raw
  post-localization tracking tracks with a per-track destination
  (read via `pd.read_excel`).
- `goldshtein_bats/all_bats_info.xls` — per-bat metadata table.
- `goldshtein_bats/agamon_hula_lake_outline.geojson` — shoreline polygon
  of the Agamon (Hula) lake used as the natural-homing destination.

## `periwinkles/` — blue periwinkle heading and distance data

Headings and distances moved by 31 small blue periwinkles (*Nodilittorina
unifasciata*) after they were transplanted downshore from the height at which
they normally live (Fisher 1993, Appendix B.20; data supplied by A. Underwood
and G. Chapman). Input to `unwrap/notebooks/periwinkle_rotation/`.

- `periwinkles/periwinkles.csv` — `distance` and `direction` (radians), one
  row per animal. Byte-identical to Bambi's `bmb.load_data("periwinkles")`
  file (figshare file 34446077, SHA-256 `50da9791...923a`), copied here so
  the analysis no longer fetches it unpinned.

## `black_bears/` — American black bear camera-trap occasions

Hourly camera-trap detections of American black bears (*Ursus americanus*)
at 100 sites in northern Minnesota, springs and falls of 2016 to 2018, from
Iannarilli, Gerber, Erb and Fieberg (2025). Input to
`unwrap/notebooks/periodic_not_circular.ipynb` (Python and R).

- `black_bears/occasions_cbind_Ursus_americanus_seasons.csv` — the authors'
  own occasion table (their Tutorial 5): one row per site (`Site`), hour of
  the day (`Time`, 0-23) and season (`Season`, `S` or `F`), with the number
  of one-hour occasions with a bear (`success`) and without one (`failure`).
  4,800 rows. A byte-for-byte copy of `data_output/occasions_cbind_Ursus_americanus_seasons.csv`
  in [FabiolaIannarilli/HMs_Activity](https://github.com/FabiolaIannarilli/HMs_Activity)
  at commit `1757b82812a108eaf52616db95dc6ac32fe81069` (MD5
  `640b6059f886cf394e68ecd5e90dc606`), copied here so the example does not
  depend on that repository staying as it is.

## `fit_cache/` — pinned model fits

The fits the notebooks and paper figures load instead of refitting, so results
reproduce without hours of sampling:

- `*.nc` — Python fits (ArviZ InferenceData), with a `*.meta.json` recording
  the formula, sampler settings, seed and the SHA-256 fingerprint of the data
  table (`data_sha256`) the fit was made on.
- `*.rds` — the matching R (brms/CmdStan) fits, where a study has one.
- `data_rows/<sha256>.json.gz` — the rows of the pinned study tables, named by
  the fingerprint their fits record, so a fit's input can be checked exactly.
- File names start with the study: `beetles_*`, `locust_*` (direction choice
  and density/order), `zebra_*`, `bats_*`, `periwinkles_*`, `periodic_*` and
  `circular_regression_*`. The zebra fits in use are `zebra_masked5m_k3_*`
  (group predictors from the 3 nearest neighbors).

## `loio/` — leave-one-individual-out CV

`loio/locust_density_order/` holds the exact leave-one-animal-out expected log
predictive density for each of the five locust density/order specifications
(one CSV per specification, 444 refits each). Its `README.md` describes the
model, sampler and convergence gates.

## `fit_cache/hac_*` — refits on thinned steps (serial-dependence appendix)

The trajectory models refitted to every second step of each animal's path
(density–order final fit on both halves, the locust direction-choice
bimodal mixture, the bat vMU and the zebra "+ neighbor alignment" model) and
the five density–order candidates refitted to every third step. Each uses the
specification, sampler settings and seed of the study's own pinned fit; the
thinned tables come from `notebooks/heading_autocorrelation/data.py` in
`jgraving/unwrap`. The locust mixture is the exception: with the study's
1,000 draws per chain it missed the gates on one locust (R-hat 1.030, bulk
ESS 158), so it is sampled with 3,000 (R-hat 1.006, ESS 840). The bat snapshot leaves out the per-step `mu`, `kappa`
and `p_goal`, which are rebuilt from the stored draws on load.

The zebra model now takes its group predictors from the 3 nearest neighbors
(`zebra_masked5m_k3_*`). `hac_zebra_masked5m_k3_M2_every2` is its "+ neighbor
alignment" model refitted to every second 5 m step, and
`hac_zebra_masked2m_k3_M2` the same model fitted to all steps of the zebra
table rediscretized at 2 m (15,548 steps; predictors standardized within the
2 m table) for the step-length section of the appendix. Both use the study's
sampler settings and seed 42. `hac_zebra_masked5m_M2_every2` is the
all-neighbor refit it replaces.

## Sources and attribution

The data in this repository are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (see `LICENSE`).
The files are reformatted (split, converted to Parquet, or cropped) from the
sources below, as described in each dataset's section above. If you use a
dataset, cite this repository and the source listed for that dataset.

| Directory | Source data | Source license | Cite |
|---|---|---|---|
| `directional/` | `VR_TwoBands_8cm.zip`, `VR_TwoBands_50cm.zip` in [10.5281/zenodo.14354634](https://doi.org/10.5281/zenodo.14354634) | CC BY 4.0 | Sayin et al. (2025) *Science* 387:995, [10.1126/science.adq7832](https://doi.org/10.1126/science.adq7832) |
| `density_order/` | `VR_DensityOrder_Part1.zip` to `Part3.zip` in the Sayin et al. (2025) Zenodo main record, [10.5281/zenodo.14353283](https://doi.org/10.5281/zenodo.14353283), and `VR_DensityOrder_Part4.zip` in its Subrepository1, [10.5281/zenodo.14354634](https://doi.org/10.5281/zenodo.14354634) | CC BY 4.0 | Sayin et al. (2025), as above |
| `beetle_security_light/` | `Behaviour/SecurityLightBergsig.txt` in [JJFosterLab/light-pollution](https://github.com/JJFosterLab/light-pollution), shared by the authors | Released here under CC BY 4.0 by the authors | Foster et al. (2021) *Curr. Biol.*, [10.1016/j.cub.2021.06.038](https://doi.org/10.1016/j.cub.2021.06.038) |
| `zebra_bearings/` | Bearings, positions, callout postures and mosaic crop for flights 066, 074, 083 and 088, collected by Blair R. Costelloe and the HerdHover project at Mpala Conservancy, Kenya, and released here for the first time with permission. observation088's trajectories and orthomosaic are also published in Koger et al. (2023) data, [10.17617/3.emrzgh](https://doi.org/10.17617/3.emrzgh) (CC0 1.0). | CC BY 4.0 (this repository) | This repository, Blair R. Costelloe and the HerdHover project; Koger et al. (2023) *J. Anim. Ecol.*, [10.1111/1365-2656.13904](https://doi.org/10.1111/1365-2656.13904), for observation088 |
| `goldshtein_bats/` | Goldshtein et al. (2024) data, [10.17632/fr48bmnhxj.1](https://doi.org/10.17632/fr48bmnhxj.1) | CC BY 4.0 | Goldshtein et al. (2024) *Science*, [10.1126/science.adn6269](https://doi.org/10.1126/science.adn6269) |
| `periwinkles/` | Bambi's `periwinkles` dataset ([figshare file 34446077](https://ndownloader.figshare.com/files/34446077)), transcribed from Fisher (1993) Appendix B.20 | Published data table, redistributed as in Bambi | Fisher (1993) *Statistical Analysis of Circular Data*, Cambridge University Press; data supplied by A. Underwood and G. Chapman |
| `black_bears/` | `data_output/occasions_cbind_Ursus_americanus_seasons.csv` in [FabiolaIannarilli/HMs_Activity](https://github.com/FabiolaIannarilli/HMs_Activity) at commit `1757b82`; archived with the paper's data at [10.13020/w1x9-3650](https://doi.org/10.13020/w1x9-3650) | CC BY 4.0 | Iannarilli et al. (2025) *J. Anim. Ecol.* 94:182, [10.1111/1365-2656.14213](https://doi.org/10.1111/1365-2656.14213) |
| `fit_cache/`, `loio/` | Model fits and derived outputs produced for this repository | CC BY 4.0 | This repository |

## How to cite

If you reanalyse one of these datasets, cite the original study and the
data deposit listed in the table above, as well as this repository.
[`CITATION.bib`](CITATION.bib) has BibTeX entries for every dataset here,
and the unwrap documentation lists each dataset's citation in plain text
and BibTeX at <https://circularstats.org/unwrap/datasets/>.

This repository:

> Graving, J. M., Sayin, S., Costelloe, B. R., Goldshtein, A., and Foster,
> J. J. unwrap-data: datasets and model fits for *Unwrapping Circular
> Statistics with Bayesian Multilevel Models*.
> <https://github.com/jgraving/unwrap-data>

## Notes

- All files are read-only research data; do not modify in place.
- Originals for the directional experiment are `VR_TwoBands_8cm.zip` and
  `VR_TwoBands_50cm.zip` in
  [10.5281/zenodo.14354634](https://doi.org/10.5281/zenodo.14354634),
  "The Behavioral Mechanisms Governing Collective Motion in Swarming Locusts
  (Subrepository1)" (Sayin et al. 2025, CC BY 4.0). The deposit's main
  record, [10.5281/zenodo.14353283](https://doi.org/10.5281/zenodo.14353283),
  holds `VR_DensityOrder_Part1.zip` to `VR_DensityOrder_Part3.zip`, and
  Subrepository1 holds `VR_DensityOrder_Part4.zip`.
