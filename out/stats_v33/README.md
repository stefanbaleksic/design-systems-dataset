# Statistics for the thesis, dataset v33

Produced by `scripts/33_stats_v33.py` from `out/design_systems_v33.csv`. Seed 20261115, 10,000 bootstrap resamples.

## Population for release cadence (explicit rule)

in scope AND not a duplicate AND `release_gap_median_days` present AND `npm_mapping_verified` in {manual_ok, manual_corrected} AND `npm_mapping_evidence` in {repository_manifest, registry_repository}.

- Threshold n >= 10 stable releases gives exactly the 78 rows with `eligible_release_cadence = yes` (checked by an assertion in the script).
- `release_threshold_population_v33.csv` lists the members for thresholds 5, 10 and 20.
- `release_threshold_sensitivity_v33.csv` replaces `out/release_threshold_sensitivity.csv`, whose population of 88 cannot be reproduced from the v33 CSV. Medians there (8.9, 8.6, 7.6 days) match; the intervals are new.

## Files

- `stats_v33.json`: all statistics (cadence, sensitivity, automation, Spearman, Kruskal-Wallis, Fisher, documentation signals, downloads, first publish year, status, reachability).
- `automation_by_threshold_v33.csv`: Mann-Whitney per threshold.
- `figures/`: F01 to F11, PNG.

## Notes

- Documentation signals are analysed on the core tier only. Core requires a code location, so comparing tiers would confound definition with quality.
- Only the changelog has a negative value in the cadence subset (`not_found`). Storybook, component docs and accessibility are `yes` or `not_checked` there, so no test is run on them.
- Holm correction is applied where several tests are reported together.
