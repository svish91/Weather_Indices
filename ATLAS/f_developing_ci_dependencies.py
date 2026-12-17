import os


def _path(fpath_CI, *parts):
    return os.path.join(fpath_CI, *parts)


def _daily_file(fpath_CI, var_dir, prefix, years, end_base_year):
    return _path(
        fpath_CI,
        'Preliminary_vars',
        var_dir,
        f'{prefix}_daily_{years[0]}_{end_base_year}.nc',
    )


def _reference_fpath(fpath_CI, hist_vs_proj, historical_baseline_dir=None):
    if hist_vs_proj in ("H", "historical"):
        return fpath_CI
    if not historical_baseline_dir:
        raise ValueError(
            "Projection percentile inputs require an explicit historical_baseline_dir."
        )
    return historical_baseline_dir


def missing_developing_ci_inputs(index_name, product, model_folder, fpath_CI, years, end_base_year,
                                 ipcc_period_nm='1995_2014', hist_vs_proj='H',
                                 historical_baseline_dir=None):
    ref_fpath_CI = _reference_fpath(fpath_CI, hist_vs_proj, historical_baseline_dir)
    deps = {
        'cdd_hdd': [
            _daily_file(fpath_CI, 'Tmean', 'Tmean', years, end_base_year),
        ],
        'cei': [
            _daily_file(fpath_CI, 'ppt', 'PPT', years, end_base_year),
        ],
        'cmi': [
            _path(fpath_CI, 'Preliminary_vars', 'ppt', f'PPT_daily_{years[0]}_{end_base_year}.nc'),
            _path(fpath_CI, 'Preliminary_vars', 'ppt', f'PPT_monthlyavg_{years[0]}_{end_base_year}.nc'),
            _path(fpath_CI, 'Monthly_Vars', 'PET_thornthwaite_monthly_avg.nc'),
        ],
        'dgdh': [
            _daily_file(fpath_CI, 'Tmax', 'Tmax', years, end_base_year),
        ],
        'dtr': [
            _path(fpath_CI, 'Preliminary_vars', 'DTR_Daily.nc'),
            _path(ref_fpath_CI, 'Preliminary_vars', f'DTR_90thpctl_{ipcc_period_nm}.nc'),
        ],
        'dtr_raw': [
            _path(fpath_CI, 'Preliminary_vars', 'DTR_Daily.nc'),
        ],
        'fd_sd': [
            _daily_file(fpath_CI, 'Tmin', 'Tmin', years, end_base_year),
            _daily_file(fpath_CI, 'Tmax', 'Tmax', years, end_base_year),
        ],
        'gdd': [
            _daily_file(fpath_CI, 'Tmean', 'Tmean', years, end_base_year),
        ],
        'hdhncdcn': [
            _daily_file(fpath_CI, 'Tmax', 'Tmax', years, end_base_year),
            _daily_file(fpath_CI, 'Tmin', 'Tmin', years, end_base_year),
            _path(ref_fpath_CI, 'Preliminary_vars', 'Tmax', f'Tmax_90thpctl_{ipcc_period_nm}.nc'),
            _path(ref_fpath_CI, 'Preliminary_vars', 'Tmax', f'Tmax_10thpctl_{ipcc_period_nm}.nc'),
            _path(ref_fpath_CI, 'Preliminary_vars', 'Tmin', f'Tmin_90thpctl_{ipcc_period_nm}.nc'),
            _path(ref_fpath_CI, 'Preliminary_vars', 'Tmin', f'Tmin_10thpctl_{ipcc_period_nm}.nc'),
        ],
        'kbdi': [
            _path(fpath_CI, 'Preliminary_vars', 'KBDI', 'adjusted',
                  f'kbdi_adj_{product}_{years[0]}_{end_base_year}_avg.nc'),
        ],
        'kbdi_raw': [
            _path(fpath_CI, 'Preliminary_vars', 'KBDI', 'adjusted',
                  f'kbdi_adj_{product}_{years[0]}_{end_base_year}_avg.nc'),
        ],
        'ngdl_dgdl': [
            _daily_file(fpath_CI, 'Tmin', 'Tmin', years, end_base_year),
            _daily_file(fpath_CI, 'Tmax', 'Tmax', years, end_base_year),
        ],
        'pet': [
            _path(fpath_CI, 'Preliminary_vars', 'Tmean',
                  f'Tmean_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'),
        ],
        'prcp_index': [
            _daily_file(fpath_CI, 'ppt', 'PPT', years, end_base_year),
            _path(fpath_CI, 'Preliminary_vars', 'ppt', f'PPT_monthlytotal_{years[0]}_{end_base_year}.nc'),
            _path(ref_fpath_CI, 'Preliminary_vars', 'ppt', f'PPT_90thpctl_{ipcc_period_nm}.nc'),
        ],
        'prel_preh': [
            _daily_file(fpath_CI, 'ppt', 'PPT', years, end_base_year),
        ],
        'spei': [
            _daily_file(fpath_CI, 'ppt', 'PPT', years, end_base_year),
            _path(fpath_CI, 'Preliminary_vars', 'ppt',
                  f'PPT_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'),
            _path(fpath_CI, 'Preliminary_vars', 'pet_tmp_pet_thornthwaite.nc'),
        ],
        'spi': [
            _daily_file(fpath_CI, 'ppt', 'PPT', years, end_base_year),
            _path(fpath_CI, 'Preliminary_vars', 'ppt',
                  f'PPT_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'),
        ],
        'tn': [
            _daily_file(fpath_CI, 'Tmin', 'Tmin', years, end_base_year),
        ],
    }
    required_files = deps.get(index_name, [])
    if index_name == 'kbdi' and years[0] != 1980:
        required_files = required_files + [
            _path(ref_fpath_CI, 'Preliminary_vars', 'KBDI', 'adjusted',
                  f'KBDI_ref{ipcc_period_nm}_90thpctl.nc'),
        ]
    return [path for path in required_files if not os.path.isfile(path)]
