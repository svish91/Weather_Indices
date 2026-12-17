# Weather Indices workflow

# Project Name

> **Note:** This repository contains the official code developed as part of the publication: *"Vishwakarma S, Ashfaq M, Efroymson R, Thornton P (2026) Spatiotemporal shifts in composite weather stress across US croplands. Environmental Research Letters"* (https://iopscience.iop.org/article/10.1088/1748-9326/aead01).

---

## Citation
If you use this code in your research, please cite our paper:

```bibtex
@article{Vishwakarma_2026_aead01,
  title     = {Spatiotemporal shifts in composite weather stress across US croplands},
  author    = {Vishwakarma, Srishti and Ashfaq, Moetasim and Efroymson, Rebecca A. and Thornton, Peter E.},
  journal   = {Environmental Research Letters},
  year      = {2026},
  doi       = {10.1088/1748-9326/aead01},
  url       = {https://doi.org/10.1088/1748-9326/aead01}
}

```

This repository contains preliminary-variable (PV) preparation scripts and index-calculation routines. The intended order is to prepare the required daily/monthly inputs first, then calculate selected indices from those products.

> **Portability status:** the scripts are legacy workflow code and are not yet driven by one shared configuration. Before running them, replace the `PATH_TO_*` placeholders and review the year ranges, input layout, and reference-period arguments in the selected scripts. The repository currently does not provide a single command that runs all PV and index stages.

## Repository layout

- `preliminary_vars/`: preparation routines for Tmin, Tmax, Tmean, precipitation, DTR, PET, and KBDI.
- `preliminary_vars/f_spi_pvars.py` and `preliminary_vars/f_spei_pvars.py`: explicit SPI/SPEI calculation wrappers; see [`preliminary_vars/README.md`](preliminary_vars/README.md).
- `f_find_ncfiles.py`: shared, product-independent NetCDF file discovery for the legacy PV routines.
- `indices_development/f_developing_CI.py`: repository index calculation functions.
- `ATLAS/`: portable ARISE_ATLAS code, including the updated CI routines and generic PV starter; see [`ATLAS/README.md`](ATLAS/README.md).
- `preliminary_vars/process_climate_indices_pv.py`: PET/SPEI/SPI calls using the `process_climate_indices` command-line tool.
- `environment.yml`: portable Conda environment specification for the PV and CI scripts, including CDO, NCO, NetCDF tools, and Python packages.

## Preliminary variables

Run only the PV routines required by the indices you plan to calculate. The main routines are:

| Variable | Function | Inputs and outputs |
|---|---|---|
| Tmin | `process_tmin_combined` in `preliminary_vars/f_tmin_pvars.py` | Daily Tmin inputs; produces daily and aggregated products plus reference thresholds. |
| Tmax | `process_tmax_reference_data` in `preliminary_vars/f_tmax_pvars.py` | Daily Tmax inputs; produces daily and aggregated products plus reference thresholds. |
| Tmean | `process_tmean_folder` in `preliminary_vars/f_tmean_pvars.py` | Tmin and Tmax; produces daily and aggregated mean-temperature products. |
| Precipitation | `process_precipitation_inputs` in `preliminary_vars/f_ppt_pvars.py` | Daily or annual precipitation inputs, depending on the source layout; produces daily/monthly/aggregated products and a reference threshold. |
| DTR | `f_calculate_dtr_and_percentile` in `preliminary_vars/f_DTR_pvars.py` | Tmin and Tmax; produces daily DTR and its reference threshold. |
| PET | `process_pet_var` in `preliminary_vars/f_pet_pvars.py`, plus `process_climate_indices_pv.py` where applicable | Monthly Tmean-derived input and the `process_climate_indices` CLI. |
| KBDI | `calculate_kbdi` in `preliminary_vars/f_kbdi_pvars.py` | Daily Tmax and precipitation inputs; creates KBDI products. |
| SPI | `process_spi` in `preliminary_vars/f_spi_pvars.py` | Monthly precipitation totals and a configurable calibration period; scales default to 1, 3, and 4 months. |
| SPEI | `process_spei` in `preliminary_vars/f_spei_pvars.py` | Monthly precipitation totals and monthly PET with the same configurable calibration/scales. |

Check and convert temperature and precipitation units as required by the source data. The scripts use CDO, NCO, xarray, and `process_climate_indices`; the required external commands must be available in `PATH`.

## Index catalogue

Index functions are in `indices_development/f_developing_CI.py`. Most routines derive monthly values from daily inputs, then create seasonal and annual summaries.

| Index or family | Required preliminary inputs | Function |
|---|---|---|
| DGDH (thresholds 26–30 °C) | Tmax | `process_dgdh` |
| NGDL and DGDL | Tmin and Tmax | `process_ngdl_dgdl` |
| PREL and PREH | Precipitation | `process_prel_preh` |
| DTR exceedance | Daily DTR and its reference-period 90th percentile | `process_dtr` (in `ATLAS/f_developing_CI.py`) |
| DTR mean | Daily DTR | `process_dtr_using_raw_val` (in `ATLAS/f_developing_CI.py`) |
| Frost days (FD) and summer days (SD) | Tmin and Tmax | `process_fd_sd` |
| Hot/cold days and hot/cold nights | Tmax/Tmin and 90th/10th percentile thresholds | `process_hd_hn_cd_cn` |
| Tropical nights (TN) | Tmin | `process_tn` |
| Climate extreme index (CEI) | Precipitation | `process_cei` |
| Growing degree days (GDD) | Daily Tmean | `process_gdd_modified` (in `ATLAS/f_developing_CI.py`) |
| Heating and cooling degree days (HDD/CDD) | Daily Tmean | `process_cdd_hdd` (in `ATLAS/f_developing_CI.py`) |
| PET | PET preliminary product | `process_pet` |
| Climate moisture index (CMI) | Monthly precipitation and PET | `process_cmi` |
| Precipitation extremes | Precipitation, its 90th percentile, and monthly precipitation totals as needed | `process_prcp_index` |
| SPEI | Monthly precipitation and PET | `process_spei` |
| SPI | Monthly precipitation | `process_spi` |
| KBDI exceedance | Adjusted daily KBDI and a historical reference-period 90th percentile of absolute KBDI | `process_kbdi` (in `ATLAS/f_developing_CI.py`) |
| KBDI values | Verified adjusted daily KBDI | `process_kbdi_using_raw_val` (in `ATLAS/f_developing_CI.py`) |

The precipitation-extremes routine includes wet and dry day counts, precipitation extremes and their ratio, consecutive dry/wet days, maximum precipitation over a period, days above 25 mm, and wettest/driest month calculations.

### Updated degree-day, DTR, and KBDI notes (ATLAS)

The `ATLAS/f_developing_CI.py` version adds a cumulative degree-day implementation and clarifies the distinction between threshold exceedance counts and raw averages:

- **GDD:** `process_gdd_modified` uses daily mean temperature and accumulates `max(Tmean - base temperature, 0)` as monthly, seasonal, and annual sums. It writes degree-C days. The included base temperatures are 15.6°C (cotton), 13.3°C (peanuts), 10°C (corn, sweet corn, sorghum, rice, soybeans, and beans), 7.2°C (potato and sunflower), and 4.4°C (wheat, barley, rye, oats, canola, and lettuce).
- **CDD/HDD:** `process_cdd_hdd` uses a fixed 18.3°C reference. CDD accumulates daily mean-temperature degrees above that threshold; HDD accumulates degrees below it. Outputs are monthly, seasonal, and annual totals. These are degree-day totals, not counts of days crossing the threshold.
- **DTR:** `process_dtr` counts days when daily DTR exceeds the 90th percentile calculated over the configured reference period. `process_dtr_using_raw_val` instead reports mean DTR at monthly, seasonal, and annual frequencies. For projections, percentile-based calculations need the matching historical baseline threshold file.
- **KBDI:** `process_kbdi` counts days per month when the absolute value of adjusted daily KBDI exceeds its historical reference-period 90th percentile, then summarizes those monthly counts seasonally and annually. `process_kbdi_using_raw_val` provides monthly, seasonal, and annual means of adjusted daily KBDI without applying an exceedance threshold; it requires a verified adjusted KBDI input.

The earlier `indices_development/f_developing_CI.py` contains legacy versions of these routines. Use the ATLAS versions for the updated behavior described above, and follow `ATLAS/README.md` for their expected files and projection baseline arguments.

## Reference periods and time ranges

Many PV and index functions accept `years`, `end_base_year`, `ipcc_start_date`, `ipcc_end_date`, `ipcc_period_nm`, `ipcc_period_yr`, and `ipcc_period_nm_meta` arguments. The default reference period in the legacy functions is 1995–2014. Set these arguments consistently in both PV and index calls when using another baseline. Projection calculations that use percentile thresholds need the corresponding historical threshold files.

For projection SPI/SPEI calculations, the monthly precipitation series (and PET for SPEI) may need to include the historical period before calibration. This repository does not currently include a generic historical/projection merge utility; prepare the combined monthly inputs separately and verify that their time axes have no duplicate months.

The repository’s PET/SPEI/SPI driver currently contains `PATH_TO_SOURCE_DIRECTORY`, `PATH_TO_PRODUCT`, and `PATH_TO_YEAR_RANGE` placeholders. Set those values to your source tree, product folder, and file-year label before running it. Set `PROCESS_CLIMATE_INDICES` if the CLI executable is not available as `process_climate_indices` on `PATH`.

## Environment setup

Create and activate the environment from the repository root:

```bash
conda env create -f environment.yml
conda activate weather-indices
```

The environment includes the CDO/NCO command-line tools and the Python `cdo` wrapper. The legacy Tmin/Tmax routines call `ncdump`, which is provided by the NetCDF command-line tools package.

No site-specific source or output paths should be assumed. Set paths for your own data and output directories in the relevant script or wrapper before running calculations.
