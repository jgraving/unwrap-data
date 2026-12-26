# PSIS leave-one-individual-out (LOIO): bat vMU treatment codings

**Superseded.** These scores are from fits with an earlier prior on how much the
bats' directions differ, on 13,573 steps. The current tables and fits are in
[jgraving/unwrap-fits](https://github.com/jgraving/unwrap-fits)
(`loio/bat_treatment/` and `fit_cache/bats_vmu_h2*`). The code is now in
`notebooks/bat_homing/checks/treatment_loio/`.

Leave-one-individual-out (LOIO) cross-validation for the bat homing von Mises–uniform
(vMU) mixture in `unwrap/notebooks/bat_homing/bat_homing.ipynb`, fitted
with three codings of treatment (67 bats, 13,573 steps):

- `full`: 4 treatment groups. This is the published snapshot `bats_vmu_h2`
  from `fit_cache/`, loaded and not refitted, so its posterior is not
  repeated here.
- `pooled`: control vs eye-covered (treatment index 1 = eye-covered).
- `null`: no treatment.

Each bat is scored as a new animal. Its three offsets (direction,
concentration, directed weight) are integrated over their population
distributions, and the resulting (draws × 67) log-likelihood matrix is scored
by PSIS.

- Code: `jgraving/unwrap`, `notebooks/bat_homing/loio/` (`fit.py`, `loio.py`,
  `vmu_marginal.py`), merged to `main` in jgraving/unwrap#552 unchanged from
  the commit that made these files.
- Fits: PyMC NUTS, 4 chains × (2000 tune + 4000 draws), target_accept 0.9,
  seed 123. Gate: 0 divergences, R-hat ≤ 1.01, bulk and tail ESS ≥ 400 on
  every latent parameter (`gate_*.json`; all pass).
- Integral: nested rule (sinh-trapezoid over concentration and weight with
  n_t 61, Gauss–Hermite over direction with K_b 9), float64, thin 4, giving
  4000 draws. Checked on 64 draws × 67 bats: n_t 61 vs 101 is within 2.0e-3
  per draw. (3-D Gauss–Hermite with K 9 was off by up to 2.65 on bat 7588.)
- Machine: 180 (NVIDIA RTX A5000). About 82–84 min per coding.

## Results

| coding | ELPD | SE | Δ vs best | SE Δ | max k̂ | k̂ > 0.7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pooled | -18661.77 | 1688.74 | 0.00 | 0.00 | 0.32 | 0 |
| full | -18662.33 | 1688.42 | -0.56 | 5.90 | 0.53 | 0 |
| null | -18663.28 | 1688.95 | -1.51 | 2.85 | 0.27 | 0 |

Δ and SE Δ are computed from per-bat differences against the best coding.
No exact refits were needed.

## Files

- `loio_<coding>.csv`: one row per bat. Columns: `tag`, `treatment`
  (4-level index), `n_steps`, `elpd`, `pareto_k`.
- `loio_summary.json`: the table above, plus run settings and timing.
- `gate_<coding>.json`: convergence gate of each fit.
- The pooled and no-treatment posteriors (4 × 4000 draws) are in jgraving/unwrap-fits as
  `fit_cache/bats_vmu_h2_pooled.nc` (sha256 055a0bdc…de2ddfbe) and
  `fit_cache/bats_vmu_h2_null.nc` (sha256 b2be17d6…be17ce37); they were moved there from here.
- `ll_<coding>.npy`: (4000, 67) marginal log-likelihood per draw and bat,
  draws ordered chain-major. Bats are in the CSV row order.

## sha256

```
51ce9a59f6f19fd0e1093a765806492c69aeea6d9add36d6b937adecd46268bd  gate_full.json
08d7a612079b83ce4e3cde261869bc7ccbc43cc860bd52b4492e67da015cb700  gate_null.json
82204a5acba2b8dac905e7b19a829b635ee0ebf97d80bf15f1eba9b89696a12f  gate_pooled.json
4a37b3bdc24023e3dd8e1dbaca8eed40277c7634c8e45ff0342264b41bdfdc60  ll_full.npy
dcc91e4a45bea12939b310599268607776a23cdd22661c036dc32bf2a8a5185e  ll_null.npy
f966d5fcf46a3a7eefc8394c9b7c1b2878718a601ca78e9680bc9daa3cab2db0  ll_pooled.npy
fa102b6cf234111adc008fa7735a32233a54d2358e77df0dda107ba3d382e97c  loio_full.csv
c06d14c837bd339c71c7e9c9a9533ff470a721a7de77ac8a97541f637bdd3d8c  loio_null.csv
ae68867a85fa8b33967f817162cb8bbf2ff77d7f6f505f137a85748732b0342a  loio_pooled.csv
a6b5ea3850490b6488e8ebd3144ba3a3458364d54f5cf921361f518303a5318b  loio_summary.json
```
