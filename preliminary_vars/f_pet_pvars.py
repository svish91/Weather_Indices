import os
import subprocess
import xarray as xr
from cdo import Cdo
from f_find_ncfiles import find_nc_files_varnames_filtered_generic


def process_pet_var( product, model_folder_path, fpath_CI,
                            end_base_year =2023,
                            years = range(1980, 2024), 
                            model_folder = 0,
                            ipcc_start_date = "1995-01-01",
                            ipcc_end_date = "2014-12-31",
                            ipcc_period_nm = '1995_2014',
                            ipcc_period_yr = slice('1995','2014'),
                            ipcc_period_nm_meta = '1995-2014'
):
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

    # === 1. Non-reference Period: Monthly Mean ===
    input_main = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc'
    output_tmp = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_monthlyavg_tmp.nc'
    final_main_out = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_monthlyavg_{years[0]}_{end_base_year}.nc'
    # reordered_main_out = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'
    try:
        os.remove(output_tmp)
    except FileNotFoundError:
        pass

    cdo.monmean(input=input_main, output=output_tmp)

    try:
        os.remove(final_main_out)
    except FileNotFoundError:
        pass

    cdo_command_main = ['cdo', '--no_history'] + general_metainfo_NRP + [
        '-setattribute,tmean_avg@long_name=Monthly mean temperature',
        '-setattribute,Description=Monthly average of mean temperature',
        '-chname,tmean,tmean_avg',
        output_tmp,
        final_main_out
    ]
    subprocess.run(cdo_command_main, check=True)
    os.remove(output_tmp)

    # Reorder dimensions and add units for PET
    # ds_main = xr.open_dataset(final_main_out)
    # ds_main['tmean_avg'] = ds_main['tmean_avg'].transpose('lat', 'lon', 'time')
    # ds_main['tmean_avg'].attrs['units'] = 'C'
    # ds_main.to_netcdf(reordered_main_out)
     # # === 6. Add Units and Reorder (Non-Ref) ===
    reordered_out = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'
    try:
        os.remove(reordered_out)
    except FileNotFoundError:
        pass
    cmd = ['ncpdq', '-a', '-lat,lon,time',  final_main_out, reordered_out]
    try:
        subprocess.run(cmd, check=True)
        print("ncpdq command executed successfully.")
        print(f"{product}:{model_folder}:ncpdq command executed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Command failed with return code {e.returncode}")
    except FileNotFoundError:
        print("ncpdq not found. Make sure NCO is installed and in your PATH.")
    
 
    # === 2. Reference Period: Monthly Mean ===
    input_ref = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_ref{ipcc_period_nm}.nc'
    final_ref_out = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_monthlyavg_ref{ipcc_period_nm}.nc'
    reordered_ref_out = f'{fpath_CI}/Preliminary_vars/Tmean/Tmean_monthlyavg_wUnitnDimreorder_ref{ipcc_period_nm}.nc'
    
    try:
        os.remove(final_ref_out)
    except FileNotFoundError:
        pass

    cdo.monmean(input=input_ref, output=output_tmp)

    cdo_command_ref = ['cdo', '--no_history'] + general_metainfo_ref_ipcc + [
        f'-setattribute,tmean@long_name=monthly mean temperature: {ipcc_period_nm_meta}',
        '-setattribute,Description=Monthly average of mean temperature within reference period',
        # '-chname,tmean,tmean',
        output_tmp,
        final_ref_out
    ]
    subprocess.run(cdo_command_ref, check=True)
    os.remove(output_tmp)

    # Reorder and add units for ref period
    try:
        os.remove(reordered_ref_out)
    except FileNotFoundError:
        pass
   
    cmd = ['ncpdq', '-a', '-lat,lon,time',  final_ref_out, reordered_ref_out]
    # Run the command
    try:
        subprocess.run(cmd, check=True)
        print(f"{product}:{model_folder}:ncpdq command executed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Command failed with return code {e.returncode}")
    except FileNotFoundError:
        print("ncpdq not found. Make sure NCO is installed and in your PATH.")
    # ds_ref = xr.open_dataset(final_ref_out)
    # ds_ref['tmean'] = ds_ref['tmean'].transpose('lat', 'lon', 'time')
    # ds_ref['tmean'].attrs['units'] = 'C'
    # ds_ref.to_netcdf(reordered_ref_out)
    # print(f"✅ Ref PET input written: {reordered_ref_out}")

    print("🎉 PET temperature preprocessing complete.")
