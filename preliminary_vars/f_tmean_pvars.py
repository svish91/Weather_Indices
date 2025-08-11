
import subprocess
import os
from cdo import Cdo
from f_percentile_calc_reference import f_percentile_calc_reference
from f_seas_ann_mon_vars import f_seasonal_annual_vars
import re
# from parallel_tmean import *
from f_find_ncfiles import *
import xarray as xr
import shutil
import glob
# === Processing function for each model folder ===
def is_kelvin(nc_file):
    """Returns True if any variable has units in Kelvin ('K' or 'kelvin')."""
    try:
        header = subprocess.check_output(['ncdump', '-h', nc_file], text=True).lower()
        # Look for lines like: units = "k" or units = "kelvin"
        return any(u in header for u in ['units = "k"', 'units = "kelvin"'])
    except Exception as e:
        # print(f" Could not read units from {nc_file}: {e}")
        return False

def map_files_by_year(file_list):
    file_map = {}
    for f in file_list:
        match = re.search(r'(\d{4})', f)
        if match:
            year = int(match.group(1))
            file_map[year] = f
    return file_map

def process_tmean_folder(product, model_folder_path, fpath_CI,
                            end_base_year =2023,
                            years = range(1980, 2024), 
                            model_folder = 0,
                            ipcc_start_date = "1995-01-01",
                            ipcc_end_date = "2014-12-31",
                            ipcc_period_nm = '1995_2014',
                            ipcc_period_yr = slice('1995','2014'),
                            ipcc_period_nm_meta = '1995-2014'):
    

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

    # create CDO object
    cdo = Cdo()
    # Create Preliminary_vars and Tmean folders
    if 'ssp245' in fpath_CI.lower():
        # print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    try:
        # print(f'{fpath_CI}/Preliminary_vars/Tmean')
        os.makedirs(f'{fpath_CI}/Preliminary_vars/Tmean', exist_ok=True)
        # print("Directory 'tif_files/' is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")
    nc_files = find_nc_files_varnames_filtered_generic(model_folder_path)

    # print summary of found files
    for var, files in nc_files.items():
        print(f"{product} | {os.path.basename(model_folder_path)} | {var} ({len(files)} files)")

    # Create output directory
    output_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'Tmean')
    os.makedirs(output_dir, exist_ok=True)

    # === PLACEHOLDER: your data processing commands here ===
    # Example of creating a Tmean by averaging tmin and tmax with cdo:
    # Make sure you have a matching number of tmin and tmax files and corresponding years.

    tmin_files = sorted(nc_files.get('tmin', []))
    tmax_files = sorted(nc_files.get('tmax', []))
    
    processed_years = []  # Track years that were actually processed
    temp_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'Tmean', 'temp')
    os.makedirs(temp_dir, exist_ok=True)

    for tmin_path, tmax_path in zip(tmin_files, tmax_files):
        print(tmin_path, tmax_path)
        # Extract year from filename for output naming
        year_match = re.search(r'(\d{4})', os.path.basename(tmin_path))
        if not year_match:
            # print(f"⚠️ Skipping file with unknown year: {tmin_path}")
            continue

        year = int(year_match.group(1))
        if year > end_base_year:
            # print(f"⏩ Skipping year {year} (after {end_base_year})")
            continue
        processed_years.append(year)
        tmp_output = os.path.join(temp_dir, f"Tmean_tmp_{year}.nc")
        final_output1 = os.path.join(output_dir, f"Tmean_daily_{year}_1.nc")
        final_output = os.path.join(output_dir, f"Tmean_daily_{year}.nc")

        # remove existing files if they exist
        if os.path.exists(tmp_output):
            os.remove(tmp_output)
            # print(f"Removed existing temporary file: {tmp_output}")

        if os.path.exists(final_output):
            os.remove(final_output)
            # print(f"Removed existing final output file: {final_output}")
        # Convert Kelvin to Celsius if needed
        tmin_fixed = tmin_path
        tmax_fixed = tmax_path

        if is_kelvin(tmin_path):
            tmin_fixed = os.path.join(temp_dir, f"tmin_C_{year}.nc")
            subprocess.run(['cdo', 'subc,273.15', tmin_path, tmin_fixed], check=True)

        if is_kelvin(tmax_path):
            tmax_fixed = os.path.join(temp_dir, f"tmax_C_{year}.nc")
            subprocess.run(['cdo', 'subc,273.15', tmax_path, tmax_fixed], check=True)

        try:
            # Run cdo to compute mean = (tmin + tmax)/2
            cdo_add = ['cdo', '-add', tmin_fixed, tmax_fixed, tmp_output]
            subprocess.run(cdo_add, check=True)
           
            cdo_div = ['cdo', 'divc,2', tmp_output, final_output1]
            subprocess.run(cdo_div, check=True)
            
            if os.path.exists(tmp_output):
                os.remove(tmp_output)
            # # print(f"Created {final_output}")

            # Rename variable to tmean
            with xr.open_dataset(final_output1) as ds:
                tmean_varnm1 = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
                # print(f"📌Detected tmax variable: {tmean_varnm1}")

            cdo_command_chnm = ['cdo','--no_history',
                                f'-setattribute,tmean@units=Celsius',
                                f'-chname,{tmean_varnm1},tmean',  #  Rename 
                       # Output: final file with renamed variable
                                final_output1, final_output]
            subprocess.run(cdo_command_chnm, check=True)
            if os.path.exists(final_output1):
                # print(f"🗑️ Removed intermediate file: {final_output1}")
                os.remove(final_output1)  # Clean up intermediate file
            # Update units attribute

        except subprocess.CalledProcessError as e:
            print(f"Error running cdo for year {year} in {model_folder_path}: {e}")
    
    # # # Merge files along time
    merged_output_file  = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc'
    try:
        os.remove(merged_output_file)
        print(f"Removed existing merged file: {merged_output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {merged_output_file}")
    
    
    tmean_files_created = sorted(glob.glob(os.path.join(output_dir, 'Tmean_daily_*.nc')))
    cdo.mergetime(input=' '.join(tmean_files_created), output=merged_output_file)

    # print(f"Merged Tmin saved: {merged_output_file}")

    # Cleanup temp files
    try:
        os.rmdir(temp_dir)
        # print(f"🧹 Temp directory removed: {temp_dir}")
    except Exception as e:
        print(f"Failed to remove temp directory {temp_dir}: {e}")
    # 🧹 Remove individual Tmin files after merging
    for f in tmean_files_created:
        if os.path.exists(f):
            try:
                os.remove(f)
                # print(f"Removed: {f}")
            except Exception as e:
                print(f"Could not remove {f}: {e}")
        else:
            print(f"File not found (probably already removed): {f}")

    # print(f"Finished processing {product} - {model_folder_path}")

    # === 2. Identify tmax Variable Name ===
    with xr.open_dataset(merged_output_file) as ds:
        tmean_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {tmean_varnm}")


    # Reference period
    # path_maxT = nc_files['tmax'][0]
    path_meanT = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc'

    # this is tmean = (tmin+tmax)/2 just for the reference period [but it will still be at daily time step]
    output_file = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_tmp.nc'
    cdo_tmean_command = ['cdo', #'divc,2', '-add',
                        f"-seldate,{ipcc_start_date},{ipcc_end_date}",path_meanT, output_file
                        ]

    # Sum the two files and calculate the mean in one command
    subprocess.run(cdo_tmean_command, check = True)

    try: 
        os.remove(f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_ref{ipcc_period_nm}.nc')
    except:
        print('file does not exist')
    
    cdo_command_2 = ['cdo','--no_history'] + general_metainfo_ref_ipcc + [
        f'-setattribute,tmean@long_name=daily mean temperature: {ipcc_period_nm_meta}',
        f'-setattribute,Description=tmean within reference period',
        f'-chname,{tmean_varnm},tmean',  # Rename 
        output_file,                 # Input: intermediate output file
        f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_ref{ipcc_period_nm}.nc'                   # Output: final file with renamed variable
    ]
    subprocess.run(cdo_command_2, check=True)

    os.remove(output_file)

    # 10th percentile
    # Specify the time range and percentile
    for percentile in [90, 10]:
        input_file = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_ref{ipcc_period_nm}.nc'
        tmp_output_file = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_{percentile}thpctl_tmp.nc'
        final_output_file = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_{percentile}thpctl_{ipcc_period_nm}.nc'
        time_aligned_output = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_{percentile}th_{ipcc_period_nm}_withTimeD.nc'
        try: 
            os.remove(final_output_file)
        except:
            print('file does not exist')

        # Calculate the percentile
        f_percentile_calc_reference(percentile, ipcc_start_date, ipcc_end_date, input_file, tmp_output_file)

        # Set attributes and rename variable
        cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_ref_ipcc + [
            f'-setattribute,tmean_10thp@long_name=mean temperature {percentile}th percentile: {ipcc_period_nm_meta}',
            f'-setattribute,Description={percentile}th percentile of tmean using reference period',
            f'-chname,{tmean_varnm},tmean_10thp',
            tmp_output_file,
            final_output_file
        ]
        subprocess.run(cdo_command_2, check=True)
        os.remove(tmp_output_file)

        # Add time dimension
        base_file = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc'
        cdo_command = [
            'cdo', '-add',
            final_output_file,
            '-sub',
            base_file,
            base_file,
            time_aligned_output
        ]
        subprocess.run(cdo_command, check=True)

    ####### Seasonal and annual vars ########
    ## Input file for estimation of seasonal mean
    input_file = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc'
    input_intermediate = None

    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Tmean_seasonal_{years[0]}_{end_base_year}.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/Tmean_ann_{years[0]}_{end_base_year}.nc'
    out_mon_path = f'{fpath_CI}/Monthly_Vars/Tmean_monthlyavg_{years[0]}_{end_base_year}.nc'


    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = out_mon_path,
                            product = product, 
                            input_intermediate = input_intermediate, 
                            ci_index = 'No',
                            var_name = 'tmean', 
                                general_metadata_info = general_metainfo_NRP,
                            var_long_name_seas = 'Seasonal mean temperature',
                            var_long_name_ann = 'Annnual mean temperature',    
                            var_long_name_mon = 'Monthly mean temperature',
                            description_ann = "Annual average of mean temperature",
                            description_seas = "Seasonal average of mean temperature", 
                            description_mon =  "Monthly average of mean temperature")
    

    # print(len(tmin_files), len(tmax_files))
    # if len(tmin_files) != len(tmax_files) or len(tmin_files) == 0:
    #     # tmin_by_year = map_files_by_year(tmin_files)
    #     # tmax_by_year = map_files_by_year(tmax_files)
    #     # tmin_files = tmin_by_year
    #     # tmax_files = tmax_by_year
    #     print(f"Skipping Tmean calculation for {fpath_CI} due to missing tmin/tmax files")
    #     # return