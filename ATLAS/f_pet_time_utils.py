"""Time-axis validation and copying helpers for PET processing."""

import re

import netCDF4
import numpy as np
import pandas as pd
import xarray as xr


def f_pet_month_keys(values, time_attrs, label):
    """Convert common CF monthly time units to ordered ``(year, month)`` keys."""
    units = str(time_attrs.get('units', '')).strip()
    raw_values = np.asarray(values, dtype='float64')
    month_match = re.match(
        r'^months since\s+(\d{4})-(\d{1,2})-(\d{1,2})', units, re.I
    )
    if month_match:
        year0, month0, _day0 = map(int, month_match.groups())
        base_index = year0 * 12 + month0 - 1
        month_indices = base_index + np.floor(raw_values + 1e-8).astype(int)
        return [(int(index // 12), int(index % 12 + 1)) for index in month_indices]

    cf_match = re.match(
        r'^(seconds?|minutes?|hours?|days?)\s+since\s+(.+)$', units, re.I
    )
    if not cf_match:
        raise ValueError(f'Unsupported PET time units in {label}: {units!r}')
    unit_name, origin_text = cf_match.groups()
    unit_name = unit_name.lower().rstrip('s')
    unit_map = {'second': 's', 'minute': 'm', 'hour': 'h', 'day': 'D'}
    timestamps = pd.Timestamp(origin_text.strip()) + pd.to_timedelta(
        raw_values, unit=unit_map[unit_name]
    )
    return [(int(timestamp.year), int(timestamp.month)) for timestamp in timestamps]


def f_pet_time_axis(path):
    """Read PET time values and attributes without decoding the time coordinate."""
    with xr.open_dataset(path, decode_times=False) as ds:
        if 'time' not in ds.variables:
            raise ValueError(f'PET time coordinate is missing: {path}')
        time = ds['time']
        return np.asarray(time.values), dict(time.attrs)


def f_copy_pet_time_axis_from_tmean(pet_path, tmean_path, expected_month_keys):
    """Copy Tmean timestamps only after PET and Tmean month order agree."""
    with netCDF4.Dataset(tmean_path) as reference:
        ref_var = reference.variables['time']
        ref_values = np.asarray(ref_var[:])
        ref_attrs = {
            name: ref_var.getncattr(name)
            for name in ref_var.ncattrs()
            if name != '_FillValue' and name != 'bounds'
        }
        ref_attrs['units'] = ref_var.getncattr('units')
        ref_attrs['calendar'] = (
            ref_var.getncattr('calendar')
            if 'calendar' in ref_var.ncattrs() else 'standard'
        )

    ref_keys = f_pet_month_keys(ref_values, ref_attrs, tmean_path)
    if ref_keys != expected_month_keys:
        raise ValueError(f'Tmean time axis does not match the requested period: {tmean_path}')

    with netCDF4.Dataset(pet_path, 'r+') as output:
        if 'time' not in output.variables:
            raise ValueError(f'PET time coordinate is missing: {pet_path}')
        out_time = output.variables['time']
        if len(out_time) != len(ref_values):
            raise ValueError(
                f'PET/Tmean record count differs: {pet_path} has {len(out_time)}, '
                f'{tmean_path} has {len(ref_values)}'
            )
        out_attrs = {name: out_time.getncattr(name) for name in out_time.ncattrs()}
        out_keys = f_pet_month_keys(np.asarray(out_time[:]), out_attrs, pet_path)
        if out_keys != expected_month_keys:
            raise ValueError(
                f'PET time axis does not match chronological Tmean months in {pet_path}; '
                'refusing to relabel potentially misordered values'
            )
        if out_time.dtype.kind in 'iu' and not np.allclose(
            ref_values, np.round(ref_values), rtol=0, atol=1e-8
        ):
            raise ValueError(
                f'PET time coordinate cannot store fractional Tmean timestamps: {pet_path}'
            )
        out_time[:] = ref_values
        for name in list(out_time.ncattrs()):
            if name != '_FillValue':
                out_time.delncattr(name)
        for name, value in ref_attrs.items():
            out_time.setncattr(name, value)
