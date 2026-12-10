# Exact leave-one-animal-out CV: locust density/order hierarchical model

Pointwise expected log predictive density for each animal (recording),
computed by refitting the hierarchical von Mises model in
`unwrap/notebooks/locust_density_order.ipynb` once per held-out animal
(444 refits per specification).

- Model: `y ~ <spec>`, `kappa ~ <spec> + (1 | animal_id)`, with the notebook's
  final-fit priors. A specification drops terms from both mu and kappa.
- Data: `density_order/` through `unwrap.datasets.load_density_order` and
  `rediscretize_density_order`. That gives 444 animals and 23,740 headings.
- Sampler: nuts-rs (the NUTS engine inside nutpie) with a low-rank mass matrix,
  4 chains × (1000 tune + 1000 draws), target_accept 0.9 and seed 1000 + animal index.
  A diagonal mass matrix mixed kappa_Intercept and kappa_t_density too slowly
  (R-hat up to 1.03 even on the full-data PyMC fit of the Bambi graph).
- Convergence gate per fold, over all 453 parameters: R-hat <= 1.01, bulk and
  tail ESS >= 400, and 0 divergences. A failing fold is refit once with seed
  50000 + animal and 2000 draws (`attempt` = 2). `ok` records the final result. The Rust logp computes the
  exact likelihood from per-animal sufficient statistics (n, Σcos y, Σsin y). It is
  checked against the Bambi/PyMC graph to 1e-14 relative error on the gradient.
- Held-out score: log p(y_i | y_-i), where the held-out animal's kappa offset
  is integrated over N(0, sigma^2) by 60-node Gauss-Hermite quadrature. The
  log-mean-exp is then taken over the 4000 posterior draws.

**Quadrature caveat.** 60-node Gauss-Hermite spread over the prior is not
converged for animals with many headings, whose likelihood in the offset is
much narrower than N(0, sigma^2). `unwrap.inference.loo_group_marginal` and
the R `loo_group_marginal` now default to adaptive quadrature (a sinh-mapped
trapezoid rule around each draw's and animal's mode, accurate to about 1e-4
per draw). On the full-data PSIS LOIO of the same five specifications, the
switch moves the ELPD by +2.9 (Density × Order) to +11.5 (Intercept-only),
so the two specifications without order gain about 8 to 9 relative to
Density × Order. These exact scores carry a bias of the same kind. The fold
posteriors were not kept, so they cannot be rescored without refitting the
folds. They are not used by the notebook, the figure or the paper.
- Code: `scratch/rust_loio/` on branch `scratch/rust-loio-bench` of `jgraving/unwrap`.

Columns: `animal` (model index), `animal_id`, `fname`, `density`, `order`,
`n_headings`, `elpd_loio`, `fit_seconds`, `divergences`, `max_rhat`,
`min_ess_bulk`, `min_ess_tail` (over all 453 parameters of that fold's fit), `attempt`, `ok`.
