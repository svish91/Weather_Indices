# Preliminary-variable routines

This directory contains Tmin, Tmax, Tmean, precipitation, DTR, PET, KBDI, SPI, and SPEI preparation code.

## SPI and SPEI

SPI and SPEI are explicit reusable routines in `f_spi_pvars.py` and `f_spei_pvars.py`. Both use the `process_climate_indices` command-line program, installed by the `climate-indices` Python package in the repository environment. The shared `process_climate_indices_pv.py` driver accepts direct file paths and year/scale settings; it does not assume a product directory layout. It can also calculate PET from a supplied monthly Tmean file.

Use monthly **precipitation totals** for SPI and SPEI. The legacy precipitation preparation function writes `Preliminary_vars/ppt/PPT_monthlytotal.nc`; confirm the selected calibration years are present in that file. SPEI additionally needs monthly PET, for example the Thornthwaite output created from monthly Tmean.

Example for both indices:

```bash
python preliminary_vars/process_climate_indices_pv.py \
  --precip /PATH/TO/PPT_monthlytotal.nc \
  --precip-variable ppt \
  --pet /PATH/TO/pet_monthly.nc \
  --pet-variable pet_thornthwaite \
  --output-dir /PATH/TO/OUTPUT \
  --index both \
  --calibration-start-year 1995 \
  --calibration-end-year 2014 \
  --scales 1 3 4
```

For SPI alone, set `--index spi` and omit `--pet` and `--pet-variable`. For SPEI, either supply `--pet` or supply monthly `--tmean` and `--tmean-variable` so the driver calculates PET first. To calculate only PET, use `--index pet` with `--tmean`. Calibration years and scales are user inputs; keep the calibration period consistent with the analysis plan. For projection series, include an appropriate historical calibration period in the monthly inputs, with no duplicate months.

The other legacy PV functions use `preliminary_vars/f_find_ncfiles.py` for source discovery (the repository-root `f_find_ncfiles.py` is a compatibility import). Its default behavior is now product-agnostic; set `scenario_filter` explicitly only when intentionally restricting a run.
