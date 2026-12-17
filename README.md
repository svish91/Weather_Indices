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
- `indices_development/f_developing_CI.py`: index calculation functions.
- `preliminary_vars/process_climate_indices_pv.py`: PET/SPEI/SPI calls using the `process_climate_indices` command-line tool.
- `environment.yml`: Python environment specification. Replace `PATH_TO_CONDA_ENVIRONMENT` with a local environment prefix, or remove the `prefix` line to let Conda choose its default environment location.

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

Check and convert temperature and precipitation units as required by the source data. The scripts use CDO, NCO, xarray, and `process_climate_indices`; the required external commands must be available in `PATH`.

## Index catalogue

Index functions are in `indices_development/f_developing_CI.py`. Most routines derive monthly values from daily inputs, then create seasonal and annual summaries.

| Index or family | Required preliminary inputs | Function |
|---|---|---|
| DGDH (thresholds 26–30 °C) | Tmax | `process_dgdh` |
| NGDL and DGDL | Tmin and Tmax | `process_ngdl_dgdl` |
| PREL and PREH | Precipitation | `process_prel_preh` |
| DTR exceedance | DTR and DTR reference threshold | `process_dtr` |
| Frost days (FD) and summer days (SD) | Tmin and Tmax | `process_fd_sd` |
| Hot/cold days and hot/cold nights | Tmax/Tmin and 90th/10th percentile thresholds | `process_hd_hn_cd_cn` |
| Tropical nights (TN) | Tmin | `process_tn` |
| Climate extreme index (CEI) | Precipitation | `process_cei` |
| Growing degree days (GDD) | Tmean | `process_gdd` |
| Heating and cooling degree days (HDD/CDD) | Tmean | `process_cdd_hdd` |
| PET | PET preliminary product | `process_pet` |
| Climate moisture index (CMI) | Monthly precipitation and PET | `process_cmi` |
| Precipitation extremes | Precipitation, its 90th percentile, and monthly precipitation totals as needed | `process_prcp_index` |
| SPEI | Monthly precipitation and PET | `process_spei` |
| SPI | Monthly precipitation | `process_spi` |
| KBDI exceedance | Adjusted KBDI and its 90th percentile | `process_kbdi` |

The precipitation-extremes routine includes wet and dry day counts, precipitation extremes and their ratio, consecutive dry/wet days, maximum precipitation over a period, days above 25 mm, and wettest/driest month calculations.

## Reference periods and time ranges

Many PV and index functions accept `years`, `end_base_year`, `ipcc_start_date`, `ipcc_end_date`, `ipcc_period_nm`, `ipcc_period_yr`, and `ipcc_period_nm_meta` arguments. The default reference period in the legacy functions is 1995–2014. Set these arguments consistently in both PV and index calls when using another baseline. Projection calculations that use percentile thresholds need the corresponding historical threshold files.

For projection SPI/SPEI calculations, the monthly precipitation series (and PET for SPEI) may need to include the historical period before calibration. This repository does not currently include a generic historical/projection merge utility; prepare the combined monthly inputs separately and verify that their time axes have no duplicate months.

The repository’s PET/SPEI/SPI driver currently contains `PATH_TO_SOURCE_DIRECTORY`, `PATH_TO_PRODUCT`, and `PATH_TO_YEAR_RANGE` placeholders. Set those values to your source tree, product folder, and file-year label before running it. Set `PROCESS_CLIMATE_INDICES` if the CLI executable is not available as `process_climate_indices` on `PATH`.

## Environment setup

```bash
# Edit environment.yml first if you want a custom Conda prefix.
conda env create -f environment.yml
conda activate <environment-name-or-prefix>
```

No site-specific source or output paths should be assumed. Set paths for your own data and output directories in the relevant script or wrapper before running calculations.
