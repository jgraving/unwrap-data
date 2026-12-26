# Leave-one-individual-out (LOIO): beetle light-pollution models

**Superseded.** The current tables, for all four beetle models, are
`fit_cache/beetles_loio_{light,pooled,additive,baseline}.csv` in
[jgraving/unwrap-fits](https://github.com/jgraving/unwrap-fits). The names have
changed: `light` below is the model with separate effects of light on direction
and concentration, which the current tables call `additive`. In them, `light` is
another model. The Pareto k̂ values here did not account for autocorrelation of
the posterior draws.

Leave-one-individual-out (LOIO) cross-validation for the two models in
`unwrap/notebooks/beetle_light_pollution/` (10 beetles, 196 exits):

- `light`: light (direction and concentration), the pinned snapshot
  `beetles_fit`.
- `baseline`: no light terms, the pinned snapshot `beetles_baseline_fit`.

Both pinned fits are loaded from `fit_cache/` at unwrap-data
`e1fb83f9ea854da8a16e40d826c28ee4bd782f61` (checked against their SHA-256),
not refitted. Each beetle is scored by PSIS on its group log-likelihood
(`posthoc.loio_comparison`, as in the notebook). Every (model, beetle) with
Pareto k̂ > 0.7 is then refitted without that beetle and scored exactly. The
held-out beetle's offsets are integrated out and the result is averaged over
the refit's draws (log-mean-exp).

- Code: `jgraving/unwrap`, branch `beetle-loio-figure`, commit 9634224
  (`963422447e804fce2a21d530b9621042707b8a69`), `scratch/beetle_loio/run.py`.
- Exact refit: same priors as the pinned fit, Bambi default PyMC NUTS,
  4 chains × (2000 tune + 2000 draws), target_accept 0.9, seed 42. Gate:
  0 divergences, R-hat ≤ 1.01, bulk and tail ESS ≥ 400 on every parameter
  (circular summaries for the direction terms). It passed on the first attempt.
- Software: bambi 0.22.0, pymc 6.4.0, arviz 1.3.0, numpy 2.5.5, Python 3.12.
- Machine: 171 (CPU sampling). 231 s in all,
  108 s for the refit.

## Results

Final ELPD (PSIS, with beetle 7 of `light` replaced by its exact refit):

| model | ELPD | SE | Δ vs best | SE Δ | max k̂ | k̂ > 0.7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| light | -180.55 | 16.75 | 0.00 | 0.00 | 0.74 | 1 |
| baseline | -271.69 | 33.18 | -91.14 | 31.78 | 0.70 | 0 |

PSIS only (before the refit): light -180.50 (SE 16.72), baseline -271.69
(SE 33.18), Δ -91.19 (SE Δ 31.77).

Δ and SE Δ are computed from per-beetle differences against the best model.
The k̂ columns are the PSIS diagnostics. The one beetle with k̂ > 0.7 (light,
beetle 7) is scored by its exact refit, so no beetle in the final ELPD rests on
an unreliable PSIS estimate. Excluding it, the largest light k̂ is 0.56.
Baseline beetle 6 has k̂ 0.699, just under the threshold.

### Exact refit

| model | beetle | k̂ | ELPD PSIS | ELPD exact | draws | divergences | max R-hat | min ESS bulk | min ESS tail | gate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| light | 7 | 0.741 | -27.22 | -27.27 | 8000 | 0 | 1.003 | 1152 | 1426 | pass |

## Files

- `loio_light.csv`, `loio_baseline.csv`: one row per beetle. Columns: `beetle`,
  `n_exits`, `elpd_psis`, `pareto_k`, `elpd` (final), `method` (`psis` or
  `exact_refit`).
- `loio_summary.json`: the PSIS and final tables, light − baseline, the refit
  record with its gate, the pinned-fit revision and hashes, the code commit,
  the machine and the timing.
The refit posterior is `fit_cache/beetles_loio_refit_light_without_7.nc` in
[jgraving/unwrap-fits](https://github.com/jgraving/unwrap-fits) (sha256
`f16890962747c4ce0673fd75d11ccdaf63b7edb53f4a89f5383ec49f9d2e9000`).

## sha256

```
0b11ddf063609aae17beaa3ad6d68dc312a3bd3fa5d3b965ede2f91490a90719  loio_baseline.csv
ec050ab7838eeec24565abda57f7c57d5ef8893c1775d6068ecbd8b696e52862  loio_light.csv
9a27473d58cb3518e5bb6fd8b2e68f986b48e2c6292cb2918d0829969a80fae0  loio_summary.json
```
