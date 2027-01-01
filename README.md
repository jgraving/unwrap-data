# unwrap-data

Datasets for the `jgraving/unwrap` analysis notebooks and the
paper *Unwrapping Circular Statistics with Bayesian Multilevel Models*. Kept in
a separate repository so that `unwrap` itself stays small — clone or download
only the parts you actually need. The `unwrap.datasets` loaders (Python) and
`ensure_data` (R) fetch it for you.

The two locust experiments were conducted at different times by different
people; their data live in separate directories and are unrelated.

## Folder names

Each folder has the name of its example in
[`jgraving/unwrap`](https://github.com/jgraving/unwrap). In December 2026 the
folders were renamed. Only the paths changed, not the contents of the files:

| Folder | Former name |
|---|---|
| `bat_homing/` | `goldshtein_bats/` |
| `bear_activity/` | `black_bears/` |
| `beetle_light_pollution/` | `beetle_security_light/` |
| `locust_decision/` | `directional/` |
| `locust_marching/` | `density_order/` |
| `periwinkle_rotation/` | `periwinkles/` |
| `zebra_group_escape/` | `zebra_bearings/` |
| `zebra_group_escape/callouts/` | `zebra_panel_a/` |

The `unwrap` loaders read both names since version 0.1.0. Commits from
before the change, up to `ea092e3`, keep the former names. If you have an older version of
`unwrap-circular`, update it.

## `locust_decision/` — locust directional-preference data

Per-individual raw tracking data from the Sayin et al. (2025) VR directional
experiment. Each file is one locust's full trajectory.

- Split **losslessly** from the original `XY_raw_50cm_.h5` (32 animals,
  `XY_raw_50cm__*.parquet`) and `XY_raw_8cm_.h5` (22 animals,
  `XY_raw_8cm__*.parquet`) tables. The split files reassemble to exactly
  the original 6,247,337 rows.
- `XY_raw_8cm__20240127_1735.parquet` is **not in the Zenodo archive** (see
  "Sources and attribution"). It comes from the version of the 8 cm table that
  Sercan Sayin shared before the archive was published. It is about 5 minutes
  long, compared with 20 minutes for a full recording. The other 53 recordings
  match the archive.
- Columns: `X` (float64), `Y` (float64), `fname` (str, the animal/trip id
  also encoded in the filename).
- The original `.h5` files are >100 MB each (git limit); these per-animal
  parquets are the same data in a form that git can carry.
- `locust_decision_steps.csv` is calculated from these files, for the MATLAB
  version of the example: the 2,383 steps of 0.36 m that the Python example
  fits, from the 51 locusts with recordings long enough for a step.
  `individual` numbers the locusts, and `heading` is the direction of the step
  in radians, rounded to four decimals, with 0 along the forward direction and
  the two virtual groups at about -π/2 and π/2.

Downstream preprocessing (rediscretization to fixed step length, direction
annotation) is in the `unwrap` repo and in
`jgraving/sayin_locust_mixture_model`.

## `locust_marching/` — locust density/order data

Tracking data from the density-order experiment, as parquets switched from
the original tracking-export format. The raw recordings are on Zenodo (see
"Sources and attribution").
Files are size-capped parts, not logical units — read them all:

```python
import glob, pandas as pd
files = sorted(glob.glob("locust_marching/*.parquet"))
df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
```

- Columns: `X` (float64), `Y` (float64), `fname` (str), `loss` (float;
  share of the recording's frames that were dropped),
  `order` (float; local orientation order parameter), `density` (float;
  local neighbour density), `groups` (int; trial grouping).
- 111 files, 55,226,544 rows and 486 recordings in total.
- `XY_part_00010.parquet` to `XY_part_00013.parquet` were missing from the
  first version of this dataset. They were rebuilt from the raw recordings in
  `VR_DensityOrder_Part1.zip` and hold 16 recordings from September 1 and 2,
  2022, plus the missing stretches of `20220901_1132` and `20220902_1324`.

## `beetle_light_pollution/` — beetle security-light preference data

Beetles' heading in a light-on vs. light-off apparatus, from the 2019
security-light experiment. Single tab-separated file (one row per beetle,
trial, and stimulus presentation):

- `beetle_light_pollution/SecurityLightBergsig.txt`
  (`Experiment`, `Beetle`, `Trial`, `Heading` in degrees).

The `unwrap/notebooks/beetle_light_pollution/` notebook loads it, converts headings to radians,
and refits a circular mixture model of light preference per beetle.

## `zebra_group_escape/` — zebra escape-bearings data

Grevy's zebra positions and bearings before and after a drone approach, for
flights (observations) 066, 074, 083 and 088 (the input to
`unwrap/notebooks/zebra_group_escape/`):

- `zebra_group_escape/zebra_bearings_blocks.parquet` — preprocessed block bearings
  (300-frame mean direction per track and condition):
  `Track` str, `Observation` str, `Condition` ordered str
  {`pre-approach`, `post-approach`}, `HeadingRadians` float64,
  `PostStimulus` int. 5,435 rows (observation088, all tracks with both
  conditions), split at the flight's approach frame (72,703).
  This is an *exported view* of the raw data below. It is reproduced from
  `zebra_group_escape/raw/` by `tools/label_zebra_approach.py` in the `unwrap`
  repo.
- `zebra_group_escape/raw/*.parquet` — the raw per-frame bearings, one file per
  Grevy's zebra track (59 files across the four flights, 3,897,536 frames). Columns:
  `observation` (str), `track_number` (str), `frame` (int),
  `compass_bearing` (float, degrees), `pre_scare` (bool), `row_index` (int,
  the row number in the original CSV; needed to reassemble the exact
  original ordering). Split losslessly from `zebra_bearings.csv`; the files
  reassemble to exactly the original 3,897,536 rows.

  `pre_scare` is true for the frames before the flight's own approach frame
  in `scare_frames.csv` (066: 61,459; 074: 69,710; 083: 75,405; 088: 72,703).

  **Corrected in December 2026.** Earlier versions of these files used the
  approach frame of `observation053` (53,903) for every flight, so 667,757
  frames (17%) from between that frame and the flight's own approach were
  labelled as after the approach. The same mistake was in `Condition` and
  `PostStimulus` of `zebra_bearings_blocks.parquet`, which had 5,417 rows.
  If you downloaded the data before then, download these files again. Only
  the labels changed: the frames, bearings and row order are the same, and
  the original `zebra_bearings.csv`, which is not in this repository, still
  has the wrong flag. The analyses in `unwrap` read the approach frames from
  `scare_frames.csv` and were not affected.
- `zebra_group_escape/postures/observationXXX-i.parquet` — animal positions
  (UTM 37N meters) for the 59 Grevy's zebra tracks of flights 066, 074, 083
  and 088, one file per track (`frame`, `track_number`, `kp0_x`, `kp0_y`).
  Keypoint 0 is the animal centre, i.e. its trajectory. Track names match
  `raw/` and `spp_ids.csv` (`observationXXX-i` is track index `i`).
  Exported from the original posture arrays by
  `tools/prepare_zebra_map_data.py` in the `unwrap` repo.
- `zebra_group_escape/callouts/postures_observation088.parquet` — full posture keypoints
  (`frame`, `track_number`, `kp0_x..kp9_y`, UTM 37N meters) for the 18
  tracks of `observation088`, limited to the frames drawn in the escape-map
  figure's two callouts and its step panel (frames 13,052–13,159, i.e.
  13,100 ± 48 plus the focal step to 13,159, and 76,470 ± 48; 3,690 rows).
  Keypoints 8 (rump) and 3 (shoulder) are the body axis whose bearings are
  in `raw/`.
- `zebra_group_escape/callouts/088-5_f13100.jpg`, `088-5_f76470.jpg` and `extents.json` —
  the two cropped drone video frames drawn in the escape-map figure's callouts,
  with their map extents. The frames are under CC BY 4.0, like the mosaic.
- `zebra_group_escape/mosaic/manifest.json` + `tile_{000..007}.png` — a
  native-resolution (0.02707 m/px), lossless RGBA crop of the aerial
  orthomosaic `riverside4_5_11_merge_transparent_mosaic_group1.tif`
  (38645x44856 px, UTM 37N, EPSG:32637) covering the escape-map panel
  window (x 267510-267695, y 37275-37785 m), stored as PNG row-strips with
  the extent, CRS and per-tile row offsets in the manifest so the loader can
  stitch (and window) without GDAL. Each PNG decodes to exactly the pixels
  written (verified). Produced by `tools/prepare_zebra_map_data.py`.
- `zebra_group_escape/scare_frames.csv` / `zebra_group_escape/spp_ids.csv` — the two
  original metadata side-files (stimulus frame per observation; species per
  track) that the bearing preprocessing consumed. The processed `pre_scare`
  / condition columns already encode their effect; these are kept for
  provenance and to re-derive bearings from postures.

## `bat_homing/` — bat homing-tracking data

Raw data for `unwrap/notebooks/bat_homing/` — post-localization homing
tracks of wild bats between their roost and a distant feeding site, with
each track tagged with a destination (roost vs lake). Columns are in the
original tracking-export layout; see the notebook for the coordinate
transform to web-mercator.

- `bat_homing/dataAll_trackDest.xls` — the main input: raw
  post-localization tracking tracks with a per-track destination
  (read via `pd.read_excel`).
- `bat_homing/all_bats_info.xls` — per-bat metadata table.
- `bat_homing/agamon_hula_lake_outline.geojson` — shoreline polygon
  of the Agamon (Hula) lake used as the natural-homing destination. It is
  not from the Goldshtein et al. (2024) archive. It matches the lake's outline
  in [OpenStreetMap](https://www.openstreetmap.org), so credit
  "© OpenStreetMap contributors". Unlike the other files, it is available under
  the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/)
  (ODbL).
- `bat_homing/bat_homing_steps.csv` — calculated from the three files above, for
  the MATLAB version of the example: the 13,573 steps of 20 m that the Python
  example fits, from 67 bats. `individual` is the bat's tag, `treatment` its
  treatment, and `heading` the bearing of the step in radians, clockwise from
  the direction to the goal (the roost or the lake), rounded to four decimals.

## `periwinkle_rotation/` — blue periwinkle heading and distance data

Headings and distances moved by 31 small blue periwinkles (*Austrolittorina
unifasciata*, formerly *Nodilittorina unifasciata*) after they were transplanted
downshore from the height at which they normally live (Fisher 1993, Appendix B.20; data supplied by A. Underwood
and G. Chapman). Input to `unwrap/notebooks/periwinkle_rotation/`.

- `periwinkle_rotation/periwinkles.csv` — `distance` and `direction` (radians), one
  row per animal. Byte-identical to Bambi's `bmb.load_data("periwinkles")`
  file (figshare file 34446077, SHA-256 `50da9791...923a`), copied here so
  the analysis no longer fetches it unpinned.

## `bear_activity/` — American black bear camera-trap occasions

Hourly camera-trap detections of American black bears (*Ursus americanus*)
at 100 sites in northern Minnesota, springs and falls of 2016 to 2018, from
Iannarilli, Gerber, Erb and Fieberg (2025). Input to
`unwrap/notebooks/bear_activity/` (Python and R).

- `bear_activity/occasions_cbind_Ursus_americanus_seasons.csv` — the authors'
  own occasion table (their Tutorial 5): one row per site (`Site`), hour of
  the day (`Time`, 0-23) and season (`Season`, `S` or `F`), with the number
  of one-hour occasions with a bear (`success`) and without one (`failure`).
  4,800 rows. A byte-for-byte copy of `data_output/occasions_cbind_Ursus_americanus_seasons.csv`
  in [FabiolaIannarilli/HMs_Activity](https://github.com/FabiolaIannarilli/HMs_Activity)
  at commit `1757b82812a108eaf52616db95dc6ac32fe81069` (MD5
  `640b6059f886cf394e68ecd5e90dc606`), copied here so the example does not
  depend on that repository staying as it is.

## Model fits — moved to `jgraving/unwrap-fits`

The pinned model fits (`fit_cache/`: the `.nc` and `.rds` snapshots, their
`.meta.json` files and `data_rows/`) moved to
[`jgraving/unwrap-fits`](https://github.com/jgraving/unwrap-fits), at the same
paths and byte for byte (copied from this repository at `f80b86f`). That keeps
this repository to the data. The history here is unchanged, so every fit stays
available at the commits that `jgraving/unwrap` pins, and `unwrap.pinned`
downloads fits from unwrap-fits first.

## Superseded scores

Leave-one-individual-out scores of earlier models were in `loio/` until December
2026. They stay in the history of this repository, at commit `60e61c7`. The scores
in use are in [`jgraving/unwrap-fits`](https://github.com/jgraving/unwrap-fits).

## Checking that the data are original

Two scripts in `tools/` check the data. Neither changes a data file.

**Are these the data that the original authors published?**
`tools/check_originals.py` downloads the originals from their publishers and
compares them with the files here. Run it yourself from a fresh clone, with
[uv](https://docs.astral.sh/uv/):

```bash
git clone --depth 1 https://github.com/jgraving/unwrap-data
cd unwrap-data
uv run tools/check_originals.py          # beetles, bears, periwinkles, some locusts (40 MB)
uv run tools/check_originals.py --large  # all locusts (68 GB)
uv run tools/check_originals.py --bats "Data and codes.zip"
```

For the bats, first download the zip file from
[Mendeley Data](https://data.mendeley.com/datasets/fr48bmnhxj/1), which does not
let scripts do it. Every data file gets a result, including the files that differ
for a known reason or that have no public original to compare with. Those are most
of the zebra files, which are published here for the first time,
`locust_decision/XY_raw_8cm__20240127_1735.parquet` and the lake outline.

**Have the files changed since the list was made?**
`SHA256SUMS` holds the SHA-256 checksum of every data file. Compare them with
`sha256sum -c --quiet SHA256SUMS`, which prints nothing if all files match. Every pull request is
checked too: it fails if it changes, moves or deletes a data file, even if it
also updates the list. After adding files, run `python tools/checksums.py write`.

The list shows only that the files are the same as when it was made, and anyone
who can write to this repository can also change the list. To rule that out,
compare its own checksum (`sha256sum SHA256SUMS`) with a copy kept somewhere else.

## Sources and attribution

The data in this repository are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (see `LICENSE`),
except `bat_homing/agamon_hula_lake_outline.geojson`, which is under the
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
The files are reformatted (split, converted to Parquet, or cropped) from the
sources below, as described in each dataset's section above. If you use a
dataset, cite this repository and the source listed for that dataset.

| Directory | Source data | Source license | Cite |
|---|---|---|---|
| `locust_decision/` | `VR_TwoBands_8cm.zip`, `VR_TwoBands_50cm.zip` in [10.5281/zenodo.14354634](https://doi.org/10.5281/zenodo.14354634) | CC BY 4.0 | Sayin et al. (2025) *Science* 387:995, [10.1126/science.adq7832](https://doi.org/10.1126/science.adq7832) |
| `locust_marching/` | `VR_DensityOrder_Part1.zip` to `Part3.zip` in the Sayin et al. (2025) Zenodo main record, [10.5281/zenodo.14353283](https://doi.org/10.5281/zenodo.14353283), and `VR_DensityOrder_Part4.zip` in its Subrepository1, [10.5281/zenodo.14354634](https://doi.org/10.5281/zenodo.14354634) | CC BY 4.0 | Sayin et al. (2025), as above |
| `beetle_light_pollution/` | `Behaviour/SecurityLightBergsig.txt` in [JJFosterLab/light-pollution](https://github.com/JJFosterLab/light-pollution), shared by the authors | Released here under CC BY 4.0 by the authors | Foster et al. (2021) *Curr. Biol.*, [10.1016/j.cub.2021.06.038](https://doi.org/10.1016/j.cub.2021.06.038) |
| `zebra_group_escape/` | Bearings, positions, callout postures, two drone video frames and mosaic crop for flights 066, 074, 083 and 088, collected by Blair R. Costelloe and the HerdHover project at Mpala Conservancy, Kenya, and released here for the first time with permission. observation088's trajectories and orthomosaic are also published in Koger et al. (2023) data, [10.17617/3.emrzgh](https://doi.org/10.17617/3.emrzgh) (CC0 1.0). | CC BY 4.0 (this repository) | This repository, Blair R. Costelloe and the HerdHover project; Koger et al. (2023) *J. Anim. Ecol.*, [10.1111/1365-2656.13904](https://doi.org/10.1111/1365-2656.13904), for observation088 |
| `bat_homing/*.xls` | Goldshtein et al. (2024) data, [10.17632/fr48bmnhxj.1](https://doi.org/10.17632/fr48bmnhxj.1) | CC BY 4.0 | Goldshtein et al. (2024) *Science*, [10.1126/science.adn6269](https://doi.org/10.1126/science.adn6269) |
| `bat_homing/bat_homing_steps.csv` | Calculated from the tracks of Goldshtein et al. (2024) and, for the direction to the lake, the OpenStreetMap outline below | CC BY 4.0 (tracks), ODbL 1.0 (outline) | Goldshtein et al. (2024), as above; © OpenStreetMap contributors |
| `bat_homing/agamon_hula_lake_outline.geojson` | Outline of the lake in [OpenStreetMap](https://www.openstreetmap.org/copyright) | ODbL 1.0 | © OpenStreetMap contributors, <https://www.openstreetmap.org/copyright> |
| `periwinkle_rotation/` | Bambi's `periwinkles` dataset ([figshare file 34446077](https://ndownloader.figshare.com/files/34446077)), transcribed from Fisher (1993) Appendix B.20 | Published data table, redistributed as in Bambi | Fisher (1993) *Statistical Analysis of Circular Data*, Cambridge University Press; data supplied by A. Underwood and G. Chapman |
| `bear_activity/` | `data_output/occasions_cbind_Ursus_americanus_seasons.csv` in [FabiolaIannarilli/HMs_Activity](https://github.com/FabiolaIannarilli/HMs_Activity) at commit `1757b82`; archived with the paper's data at [10.13020/w1x9-3650](https://doi.org/10.13020/w1x9-3650) | CC BY 4.0 | Iannarilli et al. (2025) *J. Anim. Ecol.* 94:182, [10.1111/1365-2656.14213](https://doi.org/10.1111/1365-2656.14213) |

## How to cite

If you reanalyse one of these datasets, cite the original study and the
data deposit listed in the table above, as well as this repository.
[`CITATION.bib`](CITATION.bib) has BibTeX entries for every dataset here,
and the unwrap documentation lists each dataset's citation in plain text
and BibTeX at <https://circularstats.org/unwrap/datasets/>.

This repository:

> Graving, J. M., Sayin, S., Costelloe, B. R., Goldshtein, A., and Foster,
> J. J. unwrap-data: datasets for *Unwrapping Circular
> Statistics with Bayesian Multilevel Models*.
> <https://github.com/jgraving/unwrap-data>

The model fits are cited separately, as
[`jgraving/unwrap-fits`](https://github.com/jgraving/unwrap-fits).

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
