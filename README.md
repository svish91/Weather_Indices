# Weather Indices workflow

# Project Name

> **Note:** This repository contains the official code developed as part of the publication: *"Vishwakarma S, Ashfaq M, Efroymson R, Thornton P (2026) Spatiotemporal shifts in composite weather stress across US croplands. Environmental Research Letters"* (https://iopscience.iop.org/article/10.1088/1748-9326/aead01).

ARISE: Atlas for Resilience in the Southeast; https://www.se-resilience.com/about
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

This repository contains preliminary-variable (PV) preparation scripts and index-calculation routines. Prepare the required daily/monthly inputs first, then calculate selected indices from those products.

> **Latest code:** use the files in [`ATLAS/`](ATLAS/) for the latest ARISE_ATLAS CI routines and generic PV starter. The older `indices_development/` CI code and the standalone routines in `preliminary_vars/` are retained for legacy workflows. The ATLAS README documents its full index catalogue and required inputs.

## Repository layout

- `ATLAS/`: latest ARISE_ATLAS code set. It contains the current CI master, helper modules, a config-driven PV starter, and its own [`README.md`](ATLAS/README.md) with the complete index catalogue.
- `indices_development/f_developing_CI.py`: older CI implementation retained for legacy runs and reproducing earlier outputs. Its function names may overlap with ATLAS, but it is a separate code version.
- `preliminary_vars/`: standalone legacy PV routines, including PET, SPI, and SPEI wrappers. See [`preliminary_vars/README.md`](preliminary_vars/README.md).
- `environment.yml`: Conda environment specification for the repository tools.

Use the `ATLAS/` code and its documentation together for the latest index calculations. Avoid mixing helper modules or assumptions from `indices_development/` with ATLAS routines.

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

Latest index functions are in `ATLAS/f_developing_CI.py`. Most routines derive monthly values from daily inputs, then create seasonal and annual summaries. The full calculation descriptions and required inputs are in [`ATLAS/README.md`](ATLAS/README.md).

| Index or family | Function name(s) |
|---|---|
| DGDH | `process_dgdh` |
| NGDL and DGDL | `process_ngdl_dgdl` |
| PREL and PREH | `process_prel_preh` |
| DTR exceedance and DTR mean | `process_dtr`; `process_dtr_using_raw_val` |
| Frost days and summer days | `process_fd_sd` |
| Hot/cold days and hot/cold nights | `process_hd_hn_cd_cn` |
| Tropical nights | `process_tn` |
| Climate extreme index | `process_cei` |
| Growing degree days | `process_gdd_modified` (latest degree-day version); `process_gdd` (legacy threshold-day version) |
| Cooling/heating degree days | `process_cdd_hdd_modified` (latest degree-day version); `process_cdd_hdd` (legacy threshold-day version) |
| Potential evapotranspiration | `process_pet` |
| Climate moisture index | `process_cmi` |
| Precipitation indices and extremes | `process_prcp_index` |
| SPEI | `process_spei` |
| SPI | `process_spi` |
| KBDI exceedance and raw values | `process_kbdi`; `process_kbdi_using_raw_val` |

`indices_development/f_developing_CI.py` contains the older CI implementation, retained for legacy runs and reproducing earlier outputs.

## Reference periods and time ranges

Many PV and index functions accept `years`, `end_base_year`, `ipcc_start_date`, `ipcc_end_date`, `ipcc_period_nm`, `ipcc_period_yr`, and `ipcc_period_nm_meta` arguments. The default reference period in the legacy functions is 1995–2014. Set these arguments consistently in both PV and index calls when using another baseline. Projection calculations that use percentile thresholds need the corresponding historical threshold files.

For projection SPI/SPEI calculations, the monthly precipitation series (and PET for SPEI) may need to include the historical period before calibration. This repository does not currently include a generic historical/projection merge utility; prepare the combined monthly inputs separately and verify that their time axes have no duplicate months.

The legacy PET/SPI/SPEI wrappers accept explicit file paths; see [`preliminary_vars/README.md`](preliminary_vars/README.md) for usage. Set `PROCESS_CLIMATE_INDICES` if the CLI executable is not available as `process_climate_indices` on `PATH`.

## Environment setup

Create and activate the environment from the repository root:

```bash
conda env create -f environment.yml
conda activate weather-indices
```

The environment includes the CDO/NCO command-line tools and the Python `cdo` wrapper. The legacy Tmin/Tmax routines call `ncdump`, which is provided by the NetCDF command-line tools package.

No site-specific source or output paths should be assumed. Set paths for your own data and output directories in the relevant script or wrapper before running calculations.
