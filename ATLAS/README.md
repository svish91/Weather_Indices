# ARISE_ATLAS

`ATLAS/` contains the portable ARISE_ATLAS CI implementation, its helper modules, and a config-driven preliminary-variable starter. It has no product-specific data discovery and does not include a parallel-processing master.

## Preliminary-variable starter

`preliminary_variables/prepare_generic_pv.py` accepts explicit NetCDF file paths or glob patterns from a JSON file. The example is [`config/pv_config.example.json`](config/pv_config.example.json). Set the file patterns, variable names, units, output directory, analysis years, and percentile reference dates for your dataset.

Run it from the repository root:

```bash
python ATLAS/preliminary_variables/prepare_generic_pv.py \
  --config /PATH/TO/YOUR/pv_config.json
```

The current starter expects Tmin, Tmax, and precipitation together. It aligns their grids and timestamps, then writes daily Tmin, Tmax, Tmean, precipitation, and DTR; Tmin/Tmax 10th and 90th percentiles; precipitation/DTR 90th percentiles; and monthly Tmean and precipitation files. It is product-independent, but it does not select between the separate legacy `f_tmin` and `f_tmax` functions.

For a historical run, `historical_baseline_inputs` may be `null` and the baseline is selected from the configured inputs. For a projection run, provide historical Tmin, Tmax, and precipitation inputs there. Set baseline dates to the intended percentile years. The script requires exact grid and timestamp alignment across the three fields, converts recognized temperature units to Celsius and precipitation to mm/day, and allows `scale_factor` for other supported source-unit conversions.

The script does not calculate PET or KBDI. Those need separate preprocessing. The repository-level [`preliminary_vars`](../preliminary_vars/README.md) directory contains PET, SPI, and SPEI routines; those are not currently part of the ATLAS starter or a one-command ATLAS PV-to-CI run.

## CI routines and index calculations

Use `f_developing_CI.py` with its helper modules kept in this folder. The main calculation details are:

| Routine | Calculation and required inputs |
|---|---|
| `process_gdd_modified` | Accumulates `max(Tmean - base temperature, 0)` daily, then sums monthly, seasonally, and annually. Base temperatures are 15.6°C, 13.3°C, 10°C, 7.2°C, and 4.4°C, with crop labels in the output metadata. |
| `process_cdd_hdd` | Uses daily Tmean and a fixed 18.3°C reference. CDD sums degrees above the reference; HDD sums degrees below it. These are degree-day totals, not threshold-day counts. |
| `process_dtr` | Counts days when daily DTR exceeds its reference-period 90th percentile. Requires daily DTR and the matching DTR threshold. |
| `process_dtr_using_raw_val` | Reports mean daily DTR at monthly, seasonal, and annual frequencies without thresholding. |
| `process_kbdi` | Counts days when absolute adjusted daily KBDI exceeds the reference-period 90th percentile of absolute KBDI, then aggregates monthly counts seasonally and annually. |
| `process_kbdi_using_raw_val` | Aggregates verified adjusted daily KBDI values without applying a percentile threshold. |

The CI functions accept a reference-period name and date/year arguments. Use the same reference period in PV and CI processing. For projection runs, pass `historical_baseline_dir` to percentile-based DTR, hot/cold day/night, precipitation-extreme, and KBDI routines. It must point to the matching historical model output containing `Preliminary_vars/` and the threshold files for the chosen reference period.

The code folder is portable; supply your own input and output paths and confirm the expected file names before running. Install dependencies from the repository `environment.yml`. No data paths or output directory are prescribed here.
