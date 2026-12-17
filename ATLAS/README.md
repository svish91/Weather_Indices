# ARISE_ATLAS

`ATLAS/` contains the ARISE_ATLAS climate-index (CI) routines, their helper modules, and a config-driven preliminary-variable (PV) starter. The code has no product-specific data discovery or parallel-processing master. This README documents the index routines in `f_developing_CI.py` and their expected inputs.

## Preliminary-variable starter

`preliminary_variables/prepare_generic_pv.py` accepts explicit NetCDF paths or glob patterns from a JSON file. Use [`config/pv_config.example.json`](config/pv_config.example.json) as a template, and set the source files, variable names, units, output directory, analysis years, and percentile-reference dates.

Run from the repository root:

```bash
python ATLAS/preliminary_variables/prepare_generic_pv.py \
  --config /PATH/TO/YOUR/pv_config.json
```

The current starter expects Tmin, Tmax, and precipitation together. It aligns their grids and timestamps, then writes daily Tmin, Tmax, Tmean, precipitation, and DTR; Tmin/Tmax 10th and 90th percentiles; precipitation/DTR 90th percentiles; and monthly Tmean and precipitation files. It is product-independent, but does not dispatch between the separate legacy `f_tmin` and `f_tmax` functions.

For historical data, `historical_baseline_inputs` may be `null`, so the percentile baseline is selected from the configured inputs. For projections, provide historical Tmin, Tmax, and precipitation there. Use the same reference-period dates when configuring CI calculations. The script requires exact grid and timestamp alignment across the fields, converts recognized temperatures to Celsius and precipitation to mm/day, and supports a `scale_factor` for other source units.

This starter does not calculate PET or KBDI. The repository-level [`preliminary_vars`](../preliminary_vars/README.md) folder contains PET, SPI, and SPEI routines; these are not yet integrated into one ATLAS PV-to-CI command.

## Index catalogue

Keep `f_developing_CI.py` and its helper modules together when running the ATLAS CI code. The main repository [`README.md` index catalogue](../README.md#index-catalogue) lists the latest index functions; this file focuses on ATLAS inputs, run setup, and percentile-baseline handling.

## Reference periods, paths, and environment

The CI routines accept analysis-year and reference-period arguments such as `years`, `end_base_year`, `ipcc_start_date`, `ipcc_end_date`, and `ipcc_period_nm`. Keep those values aligned with the PV baseline and threshold filenames. For projection percentile indices, supply `historical_baseline_dir` to `process_dtr`, `process_hd_hn_cd_cn`, `process_prcp_index`, and `process_kbdi`; it must identify the matching historical model output containing `Preliminary_vars/`.

All input/output locations are supplied by the user through function arguments or the PV JSON configuration. Install software dependencies from the repository `environment.yml`. No machine-specific paths are required.
