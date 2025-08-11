import os
import subprocess
import xarray as xr
from cdo import Cdo
from f_percentile_calc_reference import f_percentile_calc_reference
from f_seas_ann_mon_vars import f_seasonal_annual_vars
from f_find_ncfiles import find_nc_files_varnames_filtered_generic
import re
import glob
import shutil
# def f_has_kg_m2_s1_units(nc_file):
#     """
#     Returns True if any variable in the NetCDF file has units like 'kg m-2 s-1'
#     indicating precipitation flux.
#     """
#     try:
#         header = subprocess.check_output(['ncdump', '-h', nc_file], text=True).lower()
#         # Define variants of the unit string to look for
#         unit_variants = [
#             'units = "kg m-2 s-1"',
#             'units = "kg/m2/s"',
#             'units = "kg m^-2 s^-1"',
#             'units = "kg/m^2/s"',
#             'units = "kg m**-2 s**-1"',
#         ]
#         return any(u in header for u in unit_variants)
#     except Exception as e:
#         print(f"Could not read units from {nc_file}: {e}")
#         return False


def process_precipitation_inputs(
                                product, model_folder_path, fpath_CI,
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
    # Create Preliminary_vars and Tmean folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    try:
        print(f'{fpath_CI}/Preliminary_vars/ppt')
        os.makedirs(f'{fpath_CI}/Preliminary_vars/ppt', exist_ok=True)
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
    # print(fpath_CI)

    # === 1. Merge Daily Files ===
    # Find all relevant NetCDF files
    nc_files = find_nc_files_varnames_filtered_generic(model_folder_path)
    # print('error here')
    path_PPT = nc_files['prcp']

    # print(model_folder_path)  # Print first 5 files for debugging
    selected_years = list(range(years[0], end_base_year + 1))
    print(selected_years)
    # print(selected_years)
    # 1 kg m-2 s-1 = 86400 mm/day
    filtered_files = [
        f for f in path_PPT
        if any(str(yr) in os.path.basename(f) for yr in selected_years)
    ]
    filtered_files.sort()
    print(len(filtered_files))
    # print(filtered_files)
    ppt_merged_file = f'{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{selected_years[0]}_{selected_years[-1]}.nc'
    try:
        os.remove(ppt_merged_file)
    except FileNotFoundError:
        pass
    temp_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'ppt', 'temp')
    os.makedirs(temp_dir, exist_ok=True)
    output_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'ppt')
    os.makedirs(output_dir, exist_ok=True)

    

    step1_files =  sorted(glob.glob(os.path.join(output_dir, f'{temp_dir}/step1_*.nc')))
    step2_files =  sorted(glob.glob(os.path.join(output_dir, f'{temp_dir}/step2_*.nc')))
    tmp_files =  sorted(glob.glob(os.path.join(output_dir, f'{fpath_CI}/Preliminary_vars/ppt/ppt_daily_*.nc')))

    for f in step1_files:
        try:
            os.remove(f)
            print(f" Removed: {f}")
        except Exception as e:
            print(f" Could not remove {f}: {e}")
    for f in step2_files:
        try:
            os.remove(f)
            print(f" Removed: {f}")
        except Exception as e:
            print(f" Could not remove {f}: {e}")
    for f in tmp_files:
        try:
            os.remove(f)
            print(f" Removed: {f}")
        except Exception as e:
            print(f" Could not remove {f}: {e}")

    for ppt_path in filtered_files:

        # Extract year from filename for output naming
        year_match = re.search(r'(\d{4})', os.path.basename(ppt_path))
        # if not year_match:
        #     print(f" Skipping file with unknown year: {ppt_path}")
        #     continue
        year = int(year_match.group(1))
        print(year)
        if year > end_base_year:
            print('Reached end of loop')
            print(f" Skipping year {year} (after {end_base_year})")
            break

        # tmp_output = os.path.join(temp_dir, f"ppt_tmp_{year}.nc")
        final_output = os.path.join(output_dir, f"ppt_daily_{year}.nc")
        # print(f_has_kg_m2_s1_units(ppt_path))
        # if f_has_kg_m2_s1_units(ppt_path):
        #     print('📌 Changing the unit')
        #     ppt_fixed = os.path.join(temp_dir, f"ppt_tmp_{year}.nc")
        
        #     # Step 1: Set values in [20000, 9e36] to missing
        #     subprocess.run(['cdo', 'setrtomiss,10000,10e36', ppt_path, f'{temp_dir}/step1_{year}.nc'], check=True)
        #     print("Step 1 completed: values in range set to missing.")

        #     # Step 2: Replace missing values with -9999
        #     subprocess.run(['cdo', 'setmissval,-9999', f'{temp_dir}/step1_{year}.nc', f'{temp_dir}/step2_{year}.nc'], check=True)
        #     print("Step 2 completed: missing values replaced with -9999.")

        #     # Step 3: Multiply all values by 86400
        #     subprocess.run(['cdo', 'mulc,86400', f'{temp_dir}/step2_{year}.nc', ppt_fixed], check=True)
        #     print(f"Step 3 completed: values multiplied by 86400. Output saved to {ppt_fixed}")
        #     # subprocess.run(['cdo', 'mulc,86400', ppt_path, ppt_fixed], check=True)
        #     print(f"Converted precipitation to mm/day: {ppt_fixed}")
        #     #os.remove(f'{temp_dir}/step1_{year}.nc')
        #     #os.remove(f'{temp_dir}/step2_{year}.nc')
        #     # except subprocess.CalledProcessError as e:
        #     #     print(f" CDO conversion failed: {e}")
            
        # else: 
        print('📌 Not Changing the unit: but settting fill and missing val')
        # Step 1: Set values in [20000, 9e36] to missing
        subprocess.run(['cdo', 'setrtomiss,10000,10e36', ppt_path, f'{temp_dir}/step1_{year}.nc'], check=True)
        print("Step 1 completed: values in range set to missing.")

        # Step 2: Replace missing values with -9999
        subprocess.run(['cdo', 'setmissval,-9999', f'{temp_dir}/step1_{year}.nc', f'{temp_dir}/step2_{year}.nc'], check=True)
        print("Step 2 completed: missing values replaced with -9999.")
        ppt_fixed = f'{temp_dir}/step2_{year}.nc'
        

        try:  
            # Rename variable to tmax
            with xr.open_dataset(ppt_fixed) as ds:
                ppt_varnm1 = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
                print(f"📌Detected ppt variable: {ppt_varnm1}")

            cdo_command_chnm = ['cdo','--no_history',
                                f'-setattribute,ppt@units=mm',
                                f'-chname,{ppt_varnm1},ppt',  #  Rename 
                    # Output: final file with renamed variable
                                ppt_fixed, final_output]
            subprocess.run(cdo_command_chnm, check=True)
            os.remove(f'{temp_dir}/step1_{year}.nc')
            os.remove(f'{temp_dir}/step2_{year}.nc')
        except subprocess.CalledProcessError as e:
            print(f"Error running cdo for year {year} in {model_folder_path}: {e}")
            

    #### merging
    ppt_files_created = sorted(glob.glob(os.path.join(output_dir, 'ppt_daily_*.nc')))
    
    try:
        os.remove(ppt_merged_file)
        print(f"Removed existing merged file: {ppt_merged_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {ppt_merged_file}")
    
    cdo.mergetime(input=' '.join(ppt_files_created), output=ppt_merged_file)
    print(f"✅ Merged daily PPT file: {ppt_merged_file}")


    # Cleanup temp files
    shutil.rmtree(temp_dir)
    # 🧹 Remove individual Tmax files after merging
    for f in ppt_files_created:
        try:
            os.remove(f)
            print(f" Removed: {f}")
        except Exception as e:
            print(f" Could not remove {f}: {e}")
    # === 2. Identify PPT Variable Name ===
    with xr.open_dataset(ppt_merged_file) as ds:
        ppt_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time','time_bnds')][0]
    print(f"📌 Detected PPT variable: {ppt_varnm}")

    # # === 3. 90th Percentile of Precip ===
    tmp_out = f"{fpath_CI}/Preliminary_vars/PPT_90thpctl_tmp.nc"
    try:
        os.remove(tmp_out)
    except FileNotFoundError:
        pass
    f_percentile_calc_reference(90, ipcc_start_date, ipcc_end_date, ppt_merged_file, tmp_out)
    final_pctl_out = f'{fpath_CI}/Preliminary_vars/ppt/PPT_90thpctl_{ipcc_period_nm}.nc'
    try:
        os.remove(final_pctl_out)
    except FileNotFoundError:
        pass
    subprocess.run([
        'cdo', '--no_history', 
        *general_metainfo_ref_ipcc,
        f'-setattribute,ppt_90thp@long_name=Precipitation 90th percentile: {ipcc_period_nm_meta}',
        '-setattribute,Description=90th percentile of ppt using reference period',
        f'-chname,{ppt_varnm},ppt_90thp',
        tmp_out,
        final_pctl_out
    ], check=True)
    os.remove(tmp_out)

    # === 4. Monthly Total ===
    monthly_total_out = f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlytotal.nc'
    try:
        os.remove(monthly_total_out)
    except FileNotFoundError:
        pass
    subprocess.run([
        'cdo', '--no_history', 'monsum',
        *general_metainfo_NRP,
        f'-setattribute,{ppt_varnm}@long_name=Monthly total Precipitation: {years[0]}-{end_base_year}',
        '-setattribute,Description=Monthly sum of precipitation',
        ppt_merged_file,
        monthly_total_out
    ], check=True)

    # # === 5. Monthly Mean (Non-Ref, for SPI/SPEI) ===
    monthly_mean_out = f"{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_{years[0]}_{end_base_year}.nc"
    daily_ppt_filter = f"{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_tmp.nc"
    subprocess.run([
        'cdo', '--no_history', 
        f'-expr,{ppt_varnm}=({ppt_varnm}>0.5)*{ppt_varnm}',
        ppt_merged_file,
        daily_ppt_filter])

    subprocess.run([
        'cdo', '--no_history', 'monmean',
        *general_metainfo_NRP,
        f'-setattribute,{ppt_varnm}@long_name=Monthly average Precipitation: {years[0]}-{end_base_year}',
        '-setattribute,Description=Monthly average of daily precipitation',
        # f'-expr,{ppt_varnm}=({ppt_varnm}>0.5)*{ppt_varnm}',
        daily_ppt_filter,
        monthly_mean_out
    ], check=True)
    try:
        os.remove(daily_ppt_filter)
    except FileNotFoundError:
        pass        
    # # === 6. Add Units and Reorder (Non-Ref) ===
    reordered_out = f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'
    try:
        os.remove(reordered_out)
    except FileNotFoundError:
        pass
    cmd = ['ncpdq', '-a', '-lat,lon,time',  monthly_mean_out, reordered_out]
    # Run the command
    try:
        subprocess.run(cmd, check=True)
        print("ncpdq command executed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Command failed with return code {e.returncode}")
    except FileNotFoundError:
        print("ncpdq not found. Make sure NCO is installed and in your PATH.")
    # ds = xr.open_dataset(monthly_mean_out)
    # ds[ppt_varnm].attrs['units'] = 'mm'
    # ds[ppt_varnm] = ds[ppt_varnm].transpose('lat', 'lon', 'time')
    # ds.to_netcdf(reordered_out, encoding={ppt_varnm: {'zlib': False, 'chunksizes': (100, 100, 12)}})
    print(f"✅ Non-ref monthly avg (PET ready): {reordered_out}")

    # === 7. Monthly/Seasonal/Annual Aggregation ===
    f_seasonal_annual_vars(
        in_file_path=ppt_merged_file,
        out_seas_path=f'{fpath_CI}/Seasonal_Vars/PPT_seasonal_{years[0]}_{end_base_year}.nc',
        out_ann_path=f'{fpath_CI}/Annual_Vars/PPT_ann_{years[0]}_{end_base_year}.nc',
        out_mon_path=f'{fpath_CI}/Monthly_Vars/PPT_monthlyavg_{years[0]}_{end_base_year}.nc',
        product=product,
        input_intermediate=None,
        ci_index='No',
        var_name=ppt_varnm,
        general_metadata_info=general_metainfo_NRP,
        var_long_name_seas='Seasonal precipitation',
        var_long_name_ann='Annual precipitation',
        var_long_name_mon='Monthly precipitation',
        description_ann="Annual average of daily precipitation",
        description_seas="Seasonal average of daily precipitation",
        description_mon="Monthly average of daily precipitation"
    )

    # === 8. Monthly Mean (Ref Period) ===
    ref_out = f"{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_ref{ipcc_period_nm}.nc"
    try:
        os.remove(ref_out)
    except FileNotFoundError:
        pass
    subprocess.run([
        'cdo', '--no_history', 'monmean',
        *general_metainfo_ref_ipcc,
        f'-setattribute,{ppt_varnm}@long_name=Monthly mean Precipitation: {ipcc_period_nm_meta}',
        '-setattribute,Description=Monthly mean of daily precipitation within reference period',
        f'-expr,{ppt_varnm}=({ppt_varnm}>0.5)*{ppt_varnm}',
        f'-seldate,{ipcc_start_date},{ipcc_end_date}',
        ppt_merged_file,
        ref_out
    ], check=True)

    # Reorder + Add units
    reordered_ref_out = f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_wUnitnDimreorder_ref{ipcc_period_nm}.nc'
    try:
        os.remove(reordered_ref_out)
    except FileNotFoundError:
        pass
   
    cmd = ['ncpdq', '-a', '-lat,lon,time',  ref_out, reordered_ref_out]
    # Run the command
    try:
        subprocess.run(cmd, check=True)
        print("ncpdq command executed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Command failed with return code {e.returncode}")
    except FileNotFoundError:
        print("ncpdq not found. Make sure NCO is installed and in your PATH.")
    # ds = xr.open_dataset(ref_out)
    # ds[ppt_varnm].attrs['units'] = 'mm'
    # ds[ppt_varnm] = ds[ppt_varnm].transpose('lat', 'lon', 'time')
    # ds.to_netcdf(reordered_ref_out, encoding={ppt_varnm: {'zlib': False, 'chunksizes': (100, 100, 12)}})
    print(f"✅ Ref monthly avg (PET ready): {reordered_ref_out}")

    # === 9. Annual Avg for Reference Period (KBDI) ===
    kbdi_out = f"{fpath_CI}/Preliminary_vars/ppt/PPT_annavg_ref{ipcc_period_nm}.nc"
    subprocess.run([
        'cdo', '--no_history', 'yearmean',
        *general_metainfo_ref_ipcc,
        f'-setattribute,{ppt_varnm}@long_name=Annual mean Precipitation: {ipcc_period_nm_meta}',
        '-setattribute,Description=Annual mean of daily precipitation within reference period',
        f'-expr,{ppt_varnm}=({ppt_varnm}>0.5)*{ppt_varnm}',
        f'-seldate,{ipcc_start_date},{ipcc_end_date}',
        ppt_merged_file,
        kbdi_out
    ], check=True)

    print("🎉 Precipitation processing complete.")
