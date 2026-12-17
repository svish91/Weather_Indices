"""Create product-independent daily and threshold inputs for ARISE_ATLAS CI.

Input paths and variable names come from a JSON configuration. Source files
may be single NetCDF files, lists of files, or glob patterns. This utility does
not discover products/models or run a parallel workflow.
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
from typing import Any

import xarray as xr


COORD_NAMES = {
    "time", "lat", "lon", "latitude", "longitude", "x", "y",
    "time_bnds", "time_bounds", "lat_bnds", "lon_bnds", "bnds", "height",
}


def _expand_paths(value: str | list[str]) -> list[Path]:
    patterns = [value] if isinstance(value, str) else value
    found: list[Path] = []
    for pattern in patterns:
        matches = sorted(glob.glob(str(Path(pattern).expanduser())))
        found.extend(Path(p) for p in (matches or [str(Path(pattern).expanduser())]))
    paths = list(dict.fromkeys(found))
    missing = [p for p in paths if not p.is_file()]
    if missing:
        raise FileNotFoundError("Input file(s) not found: " + ", ".join(map(str, missing)))
    if not paths:
        raise ValueError("At least one input file must be configured")
    return paths


def _read_series(spec: dict[str, Any], canonical_name: str) -> xr.DataArray:
    paths = _expand_paths(spec["paths"])
    variable = spec.get("variable")
    pieces: list[xr.DataArray] = []
    for path in paths:
        with xr.open_dataset(path) as dataset:
            if variable is None:
                candidates = [name for name in dataset.data_vars if name.lower() not in COORD_NAMES]
                if len(candidates) != 1:
                    raise ValueError(
                        f"Set 'variable' for {path}; found data variables {candidates}"
                    )
                variable_name = candidates[0]
            else:
                variable_name = variable
                if variable_name not in dataset:
                    raise KeyError(f"Variable {variable_name!r} is missing from {path}")
            array = dataset[variable_name].load()
        if "time" not in array.dims:
            raise ValueError(f"Expected a time dimension in {path}")
        pieces.append(array)

    if len(pieces) == 1:
        result = pieces[0]
    else:
        result = xr.concat(pieces, dim="time", coords="minimal", compat="override")
    result = result.sortby("time")
    time_index = result.indexes.get("time")
    if time_index is not None and time_index.has_duplicates:
        raise ValueError(f"Duplicate timestamps found in input for {canonical_name}")

    scale = float(spec.get("scale_factor", 1.0))
    result = result.astype("float64") * scale
    units = str(spec.get("units", result.attrs.get("units", ""))).strip().lower()
    if canonical_name in {"tmin", "tmax"}:
        if units in {"k", "kelvin", "degrees_k", "degree_k"}:
            result = result - 273.15
        elif units and units not in {"c", "degc", "celsius", "degree_celsius", "degrees_celsius"}:
            raise ValueError(
                f"Unsupported temperature units {units!r} for {canonical_name}; "
                "provide Celsius/Kelvin units or an explicit scale_factor."
            )
        result.attrs["units"] = "degC"
    elif canonical_name == "ppt":
        if units in {"kg m-2 s-1", "kg m^-2 s^-1", "kg/m2/s", "kg/m^2/s"}:
            result = result * 86400.0
        elif units in {"m/day", "m d-1", "m d^-1"}:
            result = result * 1000.0
        elif units in {"cm/day", "cm d-1", "cm d^-1"}:
            result = result * 10.0
        elif units and units not in {"mm/day", "mm d-1", "mm d^-1", "mm", "kg m-2 day-1", "kg m^-2 day^-1"}:
            raise ValueError(
                f"Unsupported precipitation units {units!r}; provide mm/day-like units "
                "or an explicit scale_factor."
            )
        result.attrs["units"] = "mm/day"

    result.name = canonical_name
    return result


def _select_years(array: xr.DataArray, start: int, end: int) -> xr.DataArray:
    selected = array.where(
        (array.time.dt.year >= start) & (array.time.dt.year <= end), drop=True
    )
    if selected.sizes.get("time", 0) == 0:
        raise ValueError(f"No data found for requested analysis period {start}-{end}")
    return selected


def _reference_period(array: xr.DataArray, start: str, end: str) -> xr.DataArray:
    selected = array.sel(time=slice(start, end))
    if selected.sizes.get("time", 0) == 0:
        raise ValueError(f"No baseline data found between {start} and {end}")
    return selected


def _write(array: xr.DataArray, destination: Path, *, variable_name: str | None = None) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    output = array
    if variable_name:
        output = output.rename(variable_name)
    output.to_dataset(name=output.name).to_netcdf(destination)


def _write_threshold(array: xr.DataArray, q: float, destination: Path) -> None:
    threshold = array.quantile(q, dim="time", skipna=True)
    if "quantile" in threshold.coords:
        threshold = threshold.drop_vars("quantile")
    _write(threshold, destination)


def prepare(config: dict[str, Any]) -> list[Path]:
    analysis = config["analysis"]
    baseline = config["percentile_baseline"]
    start_year = int(analysis["start_year"])
    end_year = int(analysis["end_year"])
    baseline_start = str(baseline["start"])
    baseline_end = str(baseline["end"])
    baseline_inputs = config.get("historical_baseline_inputs") or config["inputs"]
    output_root = Path(config["output_dir"]).expanduser()
    year_span = f"{start_year}_{end_year}"
    baseline_label = f"{baseline_start[:4]}_{baseline_end[:4]}"

    current = {
        key: _select_years(_read_series(config["inputs"][key], key), start_year, end_year)
        for key in ("tmin", "tmax", "ppt")
    }
    reference = {
        key: _reference_period(_read_series(baseline_inputs[key], key), baseline_start, baseline_end)
        for key in ("tmin", "tmax", "ppt")
    }

    # Require matching timestamps and grid coordinates across required fields.
    tmin, tmax, ppt = xr.align(current["tmin"], current["tmax"], current["ppt"], join="exact")
    ref_tmin, ref_tmax, ref_ppt = xr.align(
        reference["tmin"], reference["tmax"], reference["ppt"], join="exact"
    )
    tmean = ((tmin + tmax) / 2).rename("tmean")
    dtr = (tmax - tmin).rename("DTR")
    ref_dtr = (ref_tmax - ref_tmin).rename("DTR")

    outputs: list[Path] = []
    daily = {
        "Tmin": (tmin, "Tmin_daily"),
        "Tmax": (tmax, "Tmax_daily"),
        "Tmean": (tmean, "Tmean_daily"),
        "ppt": (ppt, "PPT_daily"),
    }
    for folder, (array, prefix) in daily.items():
        filename = f"{prefix}_{year_span}.nc"
        path = output_root / "Preliminary_vars" / folder / filename
        _write(array, path)
        outputs.append(path)

    dtr_path = output_root / "Preliminary_vars" / "DTR_Daily.nc"
    _write(dtr, dtr_path)
    outputs.append(dtr_path)

    for key, array in (("Tmin", ref_tmin), ("Tmax", ref_tmax)):
        folder = key
        for q, label in ((0.1, "10th"), (0.9, "90th")):
            path = output_root / "Preliminary_vars" / folder / f"{key}_{label}pctl_{baseline_label}.nc"
            _write_threshold(array, q, path)
            outputs.append(path)

    ppt_pctl = output_root / "Preliminary_vars" / "ppt" / f"PPT_90thpctl_{baseline_label}.nc"
    _write_threshold(ref_ppt, 0.9, ppt_pctl)
    outputs.append(ppt_pctl)
    dtr_pctl = output_root / "Preliminary_vars" / f"DTR_90thpctl_{baseline_label}.nc"
    _write_threshold(ref_dtr, 0.9, dtr_pctl)
    outputs.append(dtr_pctl)

    # Monthly files needed by downstream PET/SPI/SPEI/index routines.
    tmean_monthly = tmean.resample(time="MS").mean(keep_attrs=True).rename("tmean_avg")
    tmean_month_path = output_root / "Preliminary_vars" / "Tmean" / f"Tmean_monthlyavg_{year_span}.nc"
    _write(tmean_monthly, tmean_month_path)
    outputs.append(tmean_month_path)
    tmean_cli_path = output_root / "Preliminary_vars" / "Tmean" / f"Tmean_monthlyavg_wUnitnDimreorder_{year_span}.nc"
    _write(tmean_monthly.transpose(..., "time"), tmean_cli_path)
    outputs.append(tmean_cli_path)

    ppt_monthly_total = ppt.resample(time="MS").sum(keep_attrs=True).rename("ppt")
    ppt_total_path = output_root / "Preliminary_vars" / "ppt" / f"PPT_monthlytotal_{year_span}.nc"
    _write(ppt_monthly_total, ppt_total_path)
    outputs.append(ppt_total_path)
    ppt_monthly_average = ppt.resample(time="MS").mean(keep_attrs=True).rename("ppt")
    ppt_average_path = output_root / "Preliminary_vars" / "ppt" / f"PPT_monthlyavg_{year_span}.nc"
    _write(ppt_monthly_average, ppt_average_path)
    outputs.append(ppt_average_path)
    ppt_cli_path = output_root / "Preliminary_vars" / "ppt" / f"PPT_monthlyavg_wUnitnDimreorder_{year_span}.nc"
    _write(ppt_monthly_average.transpose(..., "time"), ppt_cli_path)
    outputs.append(ppt_cli_path)
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to the JSON input configuration")
    args = parser.parse_args()
    config = json.loads(Path(args.config).expanduser().read_text())
    outputs = prepare(config)
    for path in outputs:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
