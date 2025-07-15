import os
import subprocess
from f_percentile_calc_reference import f_percentile_calc_reference
from f_seas_ann_mon_vars import f_seasonal_annual_vars
from cdo import Cdo
from f_find_ncfiles import find_nc_files_varnames_filtered_generic
cdo = Cdo()
import xarray as xr
import re
import shutil
import glob
def is_kelvin(nc_file):
    """Returns True if any variable has units in Kelvin ('K' or 'kelvin')."""
    try:
        header = subprocess.check_output(['ncdump', '-h', nc_file], text=True).lower()
        # Look for lines like: units = "k" or units = "kelvin"
        return any(u in header for u in ['units = "k"', 'units = "kelvin"'])
    except Exception as e:
        print(f" Could not read units from {nc_file}: {e}")
        return False
    
def process_tmax_reference_data(product, model_folder_path, fpath_CI,
                            end_base_year =2023,
                            years = range(1980, 2024), 
                            model_folder = 0,
                            ipcc_start_date = "1995-01-01",
                            ipcc_end_date = "2014-12-31",
                            ipcc_period_nm = '1995_2014',
                            ipcc_period_yr = slice('1995','2014'),
                            ipcc_period_nm_meta = '1995-2014'
                                 ):

    # for non reference period
    general_metainfo_NRP = [#'--no_history',
        '-setattribute,history=""',
        f'-setattribute,time-period={years[0]}-{end_base_year}',  # This removes the history
        f'-setattribute,source={product}:{model_folder}',
        '-setattribute,project=Climate Atlas for the U.S. Southeast',
        '-setattribute,institution=Oak Ridge National Laboratory',
        '-setattribute,contact=Srishti Vishwakarma (vishwakarmas@ornl.gov) Moet Ashfaq (mashfaq@ornl.gov)']

    # for reference period
    general_metainfo_ref_ipcc = [#'--no_history',
        '-setattribute,history=""',
        f'-setattribute,time-period={ipcc_period_nm_meta}',  
        f'-setattribute,source={product}:{model_folder}',
        '-setattribute,project=Climate Atlas for the U.S. Southeast',
        '-setattribute,institution=Oak Ridge National Laboratory',
        '-setattribute,contact=Srishti Vishwakarma (vishwakarmas@ornl.gov) Moet Ashfaq (mashfaq@ornl.gov)']

    # === 1. Filter relevant years ===
    # create CDO object
    cdo = Cdo()
    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    try:
        print(f'{fpath_CI}/Preliminary_vars/Tmax')
        os.makedirs(f'{fpath_CI}/Preliminary_vars/Tmax', exist_ok=True)
        print("Directory 'tif_files/' is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")

    try:
        os.makedirs(f'{fpath_CI}/Monthly_Vars', exist_ok=True)
        os.makedirs(f'{fpath_CI}/Seasonal_Vars', exist_ok=True)
        os.makedirs(f'{fpath_CI}/Annual_Vars', exist_ok=True)

        print("Directory is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")
    print(fpath_CI)

    # Find all relevant NetCDF files
    nc_files = find_nc_files_varnames_filtered_generic(model_folder_path)
    path_maxT = nc_files['tmax']

    selected_years = list(range(years[0], end_base_year + 1))
    filtered_files = [
        f for f in path_maxT
        if any(str(yr) in os.path.basename(f) for yr in selected_years)
    ]

    if not filtered_files:
        print(f"⚠️ No Tmax files found for selected years in {fpath_CI}")
        return
    
    temp_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'Tmax', 'temp')
    os.makedirs(temp_dir, exist_ok=True)

    # Create output directory
    output_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'Tmax')
    os.makedirs(output_dir, exist_ok=True)
    
    for tmax_path in filtered_files:
        # Extract year from filename for output naming
        year_match = re.search(r'(\d{4})', os.path.basename(tmax_path))
        if not year_match:
            print(f"⚠️ Skipping file with unknown year: {tmax_path}")
            continue

        year = int(year_match.group(1))
        if year > end_base_year:
            print(f"⏩ Skipping year {year} (after {end_base_year})")
            continue
        # processed_years.append(year)
        tmp_output = os.path.join(temp_dir, f"Tmax_tmp_{year}.nc")
        final_output = os.path.join(output_dir, f"Tmax_daily_{year}.nc")

        # remove existing files if they exist
        if os.path.exists(tmp_output):
            os.remove(tmp_output)
            print(f"Removed existing temporary file: {tmp_output}")

        if os.path.exists(final_output):
            os.remove(final_output)
            print(f"Removed existing final output file: {final_output}")
        # Convert Kelvin to Celsius if needed
        tmax_fixed = tmax_path
        
        if is_kelvin(tmax_path):
            tmax_fixed = os.path.join(temp_dir, f"tmax_C_{year}.nc")
            subprocess.run(['cdo', 'subc,273.15', tmax_path, tmax_fixed], check=True)

        try:
            
            # Rename variable to tmax
            with xr.open_dataset(tmax_fixed) as ds:
                tmax_varnm1 = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
                print(f"📌Detected tmax variable: {tmax_varnm1}")

            cdo_command_chnm = ['cdo','--no_history',
                                f'-setattribute,tmax@units=Celsius',
                                f'-chname,{tmax_varnm1},tmax',  #  Rename 
                       # Output: final file with renamed variable
                                tmax_fixed, final_output]
            subprocess.run(cdo_command_chnm, check=True)
            # if os.path.exists(tmax_fixed):
            #     print(f"🗑️ Removed intermediate file: {tmax_fixed}")
            #     os.remove(tmax_fixed)  # Clean up intermediate file
            # # Update units attribute

        except subprocess.CalledProcessError as e:
            print(f"Error running cdo for year {year} in {model_folder_path}: {e}")
    # saving the converted files
    os.makedirs(f'{fpath_CI}/Preliminary_vars/Tmax', exist_ok=True)
    merged_output_file = f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{selected_years[0]}_{selected_years[-1]}.nc'
    
    try:
        os.remove(merged_output_file)
        print(f"Removed existing merged file: {merged_output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {merged_output_file}")
    
    # List all final output files in the folder
    tmax_files_created = sorted(glob.glob(os.path.join(output_dir, 'Tmax_daily_*.nc')))
    cdo.mergetime(input=' '.join(tmax_files_created), output=merged_output_file)
    print(f"Merged Tmax saved: {merged_output_file}")

    # Cleanup temp files
    shutil.rmtree(temp_dir)
    # 🧹 Remove individual Tmax files after merging
    for f in tmax_files_created:
        try:
            os.remove(f)
            print(f"🗑️ Removed: {f}")
        except Exception as e:
            print(f"⚠️ Could not remove {f}: {e}")

    # === 2. Identify tmax Variable Name ===
    with xr.open_dataset(merged_output_file) as ds:
        tmax_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {tmax_varnm}")

    # === 2. Seasonal / Annual / Monthly Mean ===
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Tmax_seasonal_{years[0]}_{end_base_year}.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/Tmax_ann_{years[0]}_{end_base_year}.nc'
    out_mon_path = f'{fpath_CI}/Monthly_Vars/Tmax_monthlyavg_{years[0]}_{end_base_year}.nc'

    for path in [out_seas_path, out_ann_path, out_mon_path]:
        try:
            os.remove(path)
            print(f"Removed existing file: {path}")
        except FileNotFoundError:
            print(f"No existing file to remove: {path}")

    f_seasonal_annual_vars(
        in_file_path=merged_output_file,
        out_seas_path=out_seas_path,
        out_ann_path=out_ann_path,
        out_mon_path=out_mon_path,
        product=product,
        input_intermediate=None,
        ci_index='No',
        var_name=f'{tmax_varnm}',
        unit_seas=None,
        unit_ann=None,
        unit_mon=None,
        general_metadata_info=general_metainfo_NRP,
        var_long_name_seas='Seasonal maximum temperature',
        var_long_name_ann='Annual maximum temperature',
        var_long_name_mon='Monthly maximum temperature',
        description_ann='Annual average of maximum temperature',
        description_seas='Seasonal average of maximum temperature',
        description_mon='Monthly average of maximum temperature'
    )
    print("✅ Seasonal/Annual/Monthly Tmax completed.")

    # === 3. Percentile Calculations ===
    for percentile in [90, 10]:
        temp_output = f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_{percentile}thpctl_tmp.nc'
        final_output = f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_{percentile}thpctl_{ipcc_period_nm}.nc'
        try:
            os.remove(final_output)
            print(f"Removed existing file: {final_output}")
        except FileNotFoundError:
            print(f"No existing file to remove: {final_output}")
             
        f_percentile_calc_reference(
            percentile=percentile,
            start_date=ipcc_start_date,
            end_date=ipcc_end_date,
            input_file=merged_output_file,
            output_file=temp_output
        )

        cdo_command = [
            'cdo', '--no_history',
            *general_metainfo_ref_ipcc,
            f'-setattribute,tmax_{percentile}thp@long_name=maximum temperature {percentile}th percentile: {ipcc_period_nm_meta}',
            f'-setattribute,Description={percentile}th percentile of tmax using reference period',
            f'-chname,{tmax_varnm},tmax_{percentile}thp',
            temp_output,
            final_output
        ]
        subprocess.run(cdo_command, check=True)
        os.remove(temp_output)

        print(f"✅ Tmax {percentile}th percentile created: {final_output}")

    print("🎉 All Tmax processing steps completed.\n")
