"""Shared inputs and helpers for historical and projection KBDI runs."""

from __future__ import annotations

import glob
import os

import numpy as np
import xarray as xr


def reference_annual_ppt_mean(fpath_CI, reference_period):
    """Return mean annual precipitation over a fixed historical reference period.

    KBDI's precipitation parameter is mean annual precipitation. Derive it from
    annual sums of monthly-total precipitation, then reuse the same field in
    historical and projection calculations.
    """
    start_year = int(reference_period.start)
    end_year = int(reference_period.stop)

    parts = os.path.normpath(fpath_CI).split(os.sep)
    if "projection" in parts:
        parts[parts.index("projection")] = "historical"
        reference_fpath = os.sep.join(parts)
    else:
        reference_fpath = fpath_CI

    ppt_dir = os.path.join(reference_fpath, "Preliminary_vars", "ppt")
    candidates = []
    for path in glob.glob(os.path.join(ppt_dir, "PPT_monthlytotal*.nc")):
        try:
            with xr.open_dataset(path) as candidate:
                years = np.asarray(candidate.time.dt.year.values, dtype=int)
                file_start = int(years.min())
                file_end = int(years.max())
        except (OSError, AttributeError, KeyError, ValueError):
            continue
        if file_start <= start_year and file_end >= end_year:
            candidates.append((file_end - file_start, path))
    if not candidates:
        raise FileNotFoundError(
            f"No historical PPT_monthlytotal file covers {start_year}-{end_year} "
            f"under {ppt_dir}"
        )
    ppt_path = min(candidates)[1]

    with xr.open_dataset(ppt_path) as ds:
        var_names = [
            name for name in ds.data_vars
            if name not in {
                "lat", "lon", "time", "time_bnds", "height", "bnds",
                "lon_bnds", "lat_bnds",
            }
        ]
        if len(var_names) != 1:
            raise ValueError(
                f"Expected one precipitation variable in {ppt_path}; found {var_names}"
            )
        # Filter by calendar year instead of constructing a December 31
        # timestamp. December 31 is invalid for 360-day calendars.
        time_year = ds.time.dt.year
        ppt = ds[var_names[0]].where(
            (time_year >= start_year) & (time_year <= end_year), drop=True
        )

        year_values = np.asarray(ppt.time.dt.year.values, dtype=int)
        years, month_counts = np.unique(year_values, return_counts=True)
        expected_years = np.arange(start_year, end_year + 1)
        if not np.array_equal(years, expected_years) or np.any(month_counts != 12):
            raise ValueError(
                f"Expected 12 monthly precipitation totals for every year in "
                f"{start_year}-{end_year}; found year counts "
                f"{dict(zip(years.tolist(), month_counts.tolist()))}"
            )

        annual_ppt = ppt.groupby("time.year").sum(dim="time", skipna=True)
        ppt_mean = annual_ppt.mean(dim="year", skipna=True).load()

    # Match the latitude ordering used by the KBDI daily fields and keep the
    # existing behavior of treating nonpositive precipitation parameters as 0.
    ppt_mean = xr.where(ppt_mean > 0, ppt_mean, 0)
    if "lat" in ppt_mean.coords:
        ppt_mean = ppt_mean.sortby("lat", ascending=False)
    return ppt_mean
