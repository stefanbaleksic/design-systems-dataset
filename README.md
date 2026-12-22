# Design Systems Dataset

A catalogue of publicly documented design systems with verifiable metadata: source repository, licence, npm release cadence, component counts, documentation signals and reachability. Every value names its source and collection date; unconfirmed values are recorded as not_checked.

**Version v33**, sources read on 2026-11-14: 345 design systems, 145 of them in the verified core tier, 87 columns.

| Start here | |
|---|---|
| [`out/README.md`](out/README.md) | datasheet: purpose, sample, method, limitations |
| [`out/design_systems_v33_core.csv`](out/design_systems_v33_core.csv) | verified core tier, the file to analyse |
| [`out/design_systems_v33.csv`](out/design_systems_v33.csv) | all rows (core + catalogue) |
| [`out/data_dictionary.md`](out/data_dictionary.md) | every column: meaning, allowed values, source, coverage |
| [`out/validation_report.md`](out/validation_report.md), [`out/check_report_v33.md`](out/check_report_v33.md) | automated checks on this version |
| [`out/thesis_values_govuk_carbon.md`](out/thesis_values_govuk_carbon.md) | values for the two case studies |
| [`REFRESH.md`](REFRESH.md) | how to rebuild and how to run the monthly refresh |

## Layout

- `out/` current release; `out_v28_frozen/` to `out_v31_frozen/` earlier releases used for comparison
- `frozen/` the original v27 input file and the SHA-256 of every release
- `scripts/` numbered build scripts; `sh scripts/run_all.sh` rebuilds `out/` and ends with the checks
- `work/` evidence collected on 2026-11-14 (JSON); bulky caches (repository trees, npm tarballs) are not stored and are fetched again when needed
- `docs/coding/` coding documentation: codebook, instructions for human and AI coders, empty forms, disagreement record and agreement tables (see docs/coding/README.md)
- `scripts/35_table7_exploratory_v33.py` supplementary statistics (effect sizes with intervals, Holm correction, exploratory model); results in `out/stats_v33_supplement/` (see scripts/README-35.md)

## Citation and licence

See [`CITATION.cff`](CITATION.cff). Data: CC BY 4.0. Scripts: MIT. See [`LICENSE.md`](LICENSE.md).

Cite the v33 version record: https://doi.org/10.5281/zenodo.24248035
Kaggle mirror of the same files: https://doi.org/10.34740/kaggle/dsv/22219838
The dataset holds facts and metadata only; the licence of each listed system is given in the `license` column and does not extend to this dataset.
