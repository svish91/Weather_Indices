"""CLI driver for SPI and SPEI preliminary products.

Use a monthly precipitation-total NetCDF for SPI. SPEI also needs monthly PET.
The script accepts explicit paths and periods; it does not scan product trees.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import subprocess
import xarray as xr

from f_spi_pvars import process_spi
from f_spei_pvars import process_spei


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--precip", help="Monthly precipitation-total NetCDF")
    parser.add_argument("--precip-variable", default="ppt", help="Variable name in --precip")
    parser.add_argument("--output-dir", required=True, help="Directory for SPI/SPEI outputs")
    parser.add_argument("--pet", help="Monthly PET NetCDF (required for SPEI)")
    parser.add_argument("--pet-variable", default="pet_thornthwaite")
    parser.add_argument("--tmean", help="Monthly mean temperature NetCDF (for PET calculation)")
    parser.add_argument("--tmean-variable", default="tmean_avg")
    parser.add_argument("--index", choices=("pet", "spi", "spei", "both"), default="both")
    parser.add_argument("--calibration-start-year", required=True, type=int)
    parser.add_argument("--calibration-end-year", required=True, type=int)
    parser.add_argument("--scales", nargs="+", type=int, default=(1, 3, 4))
    parser.add_argument(
        "--cli-tool",
        default=os.environ.get("PROCESS_CLIMATE_INDICES", "process_climate_indices"),
        help="CLI executable name or path",
    )
    parser.add_argument("--multiprocessing", default="all_but_one")
    args = parser.parse_args()

    out_root = Path(args.output_dir).expanduser()
    pet_file = args.pet
    needs_pet = args.index in {"pet", "spei", "both"}
    if args.index == "pet" or (needs_pet and not pet_file):
        if not args.tmean:
            parser.error("Provide --pet, or provide --tmean to calculate PET")
        tmean_path = Path(args.tmean).expanduser()
        if not tmean_path.is_file():
            parser.error(f"Tmean input does not exist: {tmean_path}")
        with xr.open_dataset(tmean_path) as dataset:
            if args.tmean_variable not in dataset.data_vars:
                parser.error(f"Variable {args.tmean_variable!r} is not in {tmean_path}")
        pet_dir = out_root / "PET"
        pet_dir.mkdir(parents=True, exist_ok=True)
        pet_base = pet_dir / "pet"
        subprocess.run([
            args.cli_tool, "--index", "pet", "--periodicity", "monthly",
            "--netcdf_temp", str(tmean_path),
            "--var_name_temp", args.tmean_variable,
            "--output_file_base", str(pet_base),
            "--multiprocessing", args.multiprocessing,
        ], check=True)
        pet_file = str(pet_base) + "_pet_thornthwaite.nc"

    needs_precip = args.index in {"spi", "spei", "both"}
    if needs_precip and not args.precip:
        parser.error("--precip is required for SPI and SPEI")

    if args.index in {"spi", "both"}:
        process_spi(
            args.precip, out_root / "SPI", args.precip_variable,
            args.calibration_start_year, args.calibration_end_year,
            args.scales, args.cli_tool, args.multiprocessing,
        )
    if args.index in {"spei", "both"}:
        process_spei(
            args.precip, pet_file, out_root / "SPEI", args.precip_variable,
            args.pet_variable, args.calibration_start_year,
            args.calibration_end_year, args.scales, args.cli_tool,
            args.multiprocessing,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
