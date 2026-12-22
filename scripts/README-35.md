# 35_table7_exploratory_v33.py

Supplementary, reproducible statistics for release v33. The script complements `scripts/33_stats_v33.py`, which computes the medians, p-values and the bootstrap interval for the Spearman coefficient. This script adds what that script does not compute:

- Part A ("Table 7" of the thesis): U, H and rho with p-values, Holm correction over the five release-cadence tests, rank-biserial r, epsilon squared (H/(n-1)) and the odds ratio, each with a 95 % interval.
- Part B (exploratory model, n = 78): Firth logistic regression with permutation tests of the three predictor groups, ridge logistic regression and random forest as sensitivity checks, a majority-class baseline, repeated stratified 5x5 cross-validation, AUC with bootstrap interval, F1, confusion matrix and expected calibration error (10 bins).

## Run

    pip install -r scripts/requirements-35.txt
    python3 scripts/35_table7_exploratory_v33.py

Input: `out/design_systems_v33.csv`. Output: `out/stats_v33_supplement/` (`table7_v33.csv`, `exploratory_model_v33.csv`, `exploratory_permutation_v33.csv`, `results_v33_supplement.json`). The text printed by the run of 21 December 2026 is saved as `out/stats_v33_supplement/expected_output.txt`. Run time is about two minutes.

## Fixed choices

- Seed 42, fixed before the first run and not tuned. Every random component uses its own stream derived from the seed.
- Bootstrap: 10,000 resamples (medians, r, epsilon squared, AUC); 5,000 for Spearman rho, as in `33_stats_v33.py`. The interval of r resamples inside each group, so group sizes stay fixed.
- Permutation tests: 9,999 permutations per predictor group; the statistic is the penalised likelihood ratio of the full and the reduced Firth model.
- AUC and ECE are computed on one out-of-fold probability per system (mean of the five repeats). F1 is the mean over the 25 folds at threshold 0.5. The confusion matrix sums the 25 folds.
- The baseline predicts the share of the positive class in the training part. Its prediction is constant inside a fold, so its AUC is 0.5 by definition and no interval is given.

## Reading the numbers

- The intervals of the median (7.00 to 11.90) and of rho for components (-0.68 to 0.05) differ in the second decimal from those of `33_stats_v33.py` (7.05 to 11.9; -0.67 to 0.06), because the two scripts use different seeds. The thesis reports those two intervals from `33_stats_v33.py` and all other effect sizes, intervals, Holm values and model results from this script.
- Results were obtained with Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1 and scikit-learn 1.9.1. Other versions can change bootstrap and random-forest digits.
- The model is exploratory. No model separates the classes better than chance; every AUC interval includes 0.5.
