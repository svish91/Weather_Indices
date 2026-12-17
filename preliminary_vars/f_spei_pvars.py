"""SPEI calculation wrapper for ``process_climate_indices``."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Sequence

import xarray as xr


def _validate_input(path: str | Path, variable: str, label: str) -> Path:
    path = Path(path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"{label} input does not exist: {path}")
    with xr.open_dataset(path) as dataset:
        if variable not in dataset.data_vars:
            raise KeyError(f"Variable {variable!r} is not in {path}")
        if "time" not in dataset[variable].dims:
            raise ValueError(f"{variable!r} in {path} has no time dimension")
    return path


def process_spei(
    precipitation_file: str | Path,
    pet_file: str | Path,
    output_dir: str | Path,
    precipitation_variable: str,
    pet_variable: str,
    calibration_start_year: int,
    calibration_end_year: int,
    scales: Sequence[int] = (1, 3, 4),
    cli_tool: str = "process_climate_indices",
    multiprocessing: str = "all_but_one",
) -> list[Path]:
    """Calculate SPEI at requested month scales from monthly P and PET inputs."""
    precipitation_file = _validate_input(precipitation_file, precipitation_variable, "Precipitation")
    pet_file = _validate_input(pet_file, pet_variable, "PET")
    if calibration_start_year > calibration_end_year:
        raise ValueError("Calibration start year must not exceed end year")
    output_dir = Path(output_dir).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)

    outputs = []
    for scale in scales:
        if int(scale) < 1:
            raise ValueError(f"SPEI scale must be a positive number of months; got {scale}")
        output_base = output_dir / f"spei_{int(scale)}month"
        command = [
            cli_tool, "--index", "spei", "--periodicity", "monthly",
            "--netcdf_precip", str(precipitation_file),
            "--var_name_precip", precipitation_variable,
            "--netcdf_pet", str(pet_file), "--var_name_pet", pet_variable,
            "--output_file_base", str(output_base),
            "--scales", str(int(scale)),
            "--calibration_start_year", str(calibration_start_year),
            "--calibration_end_year", str(calibration_end_year),
            "--multiprocessing", multiprocessing,
        ]
        subprocess.run(command, check=True)
        outputs.append(Path(f"{output_base}_spei_gamma_{int(scale):02d}.nc"))
    return outputs
