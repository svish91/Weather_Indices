"""Product-independent NetCDF discovery helpers for preliminary variables."""

from __future__ import annotations

import os
import re
from pathlib import Path


def find_nc_files_varnames_filtered_generic(
    folder_path: str | os.PathLike[str],
    scenario_filter: tuple[str, ...] | None = None,
    recursive: bool = True,
) -> dict[str, list[str]]:
    """Find NetCDF files by recognizable variable names.

    With no ``scenario_filter``, all products and scenarios are eligible.
    Returned keys preserve those expected by existing PV functions.
    """
    aliases = {
        "tmax": ("tasmax", "tmax"),
        "tmin": ("tasmin", "tmin"),
        "prcp": ("prcp", "precipitation", "precip", "ppt", "pr"),
    }
    results = {name: [] for name in aliases}
    root = Path(folder_path).expanduser()
    if not root.is_dir():
        return results

    paths = root.rglob("*.nc") if recursive else root.glob("*.nc")
    tokens = tuple(value.lower() for value in scenario_filter) if scenario_filter else ()
    year_pattern = re.compile(r"(?<!\d)\d{4}(?!\d)")
    for path in paths:
        name = path.name.lower()
        if tokens and not any(token in str(path).lower() for token in tokens):
            continue
        if not year_pattern.search(path.name):
            continue
        for key, candidates in aliases.items():
            if any(
                re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", name)
                for alias in candidates
            ):
                results[key].append(str(path))
                break

    for files in results.values():
        files.sort()
    return results
