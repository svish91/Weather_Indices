
# === Your existing file finder function ===
def find_nc_files_varnames_filtered_generic(folder_path, 
                                            scenario_filter = ('historical', 'ssp585', 'ssp370'),  # only include these
                                            recursive=True):
    import os
    import re

    varname_map = {
        'tmax': ['tmax', 'tasmax'],
        'tmin': ['tmin', 'tasmin'],
        'prcp': ['prcp', 'pr']
    }

    
    nc_files = {var: [] for var in varname_map}
    year_regex = re.compile(r'(?<!\d)(\d{4})(?!\d)')  # exactly one 4-digit year

    if not os.path.isdir(folder_path):
        print(f"Folder does not exist: {folder_path}")
        return nc_files

    # Create file iterator
    if recursive:
        file_iter = (os.path.join(dp, f) for dp, dn, filenames in os.walk(folder_path) for f in filenames)
    else:
        file_iter = (os.path.join(folder_path, f) for f in os.listdir(folder_path))

    for full_path in file_iter:
        fname = os.path.basename(full_path)
        fname_lower = fname.lower()
        full_path_lower = full_path.lower()

        # Skip non-NetCDF
        if not fname_lower.endswith('.nc'):
            continue

        # Skip if not from one of the desired scenarios
        if not any(scen in full_path_lower for scen in scenario_filter):
            continue

        # Must contain 'vic4' but not '1deg'
        if 'vic4' not in fname_lower or '1deg' in fname_lower:
            continue

        # Must have exactly one 4-digit year
        years = year_regex.findall(fname)
        if len(years) != 1:
            continue

        # Check variable name
        matched_var = None
        for var, aliases in varname_map.items():
            if any(alias in fname_lower for alias in aliases):
                matched_var = var
                break

        if matched_var:
            nc_files[matched_var].append(full_path)

    return nc_files
