import xarray as xr
import pandas as pd
# import numpy as np
import matplotlib.pyplot as plt
from cdo import *
# import time
import glob
import numpy as np
import subprocess
import warnings
import os
import gc
import shutil
import tempfile

warnings.filterwarnings("ignore", category= RuntimeWarning)

from f_seas_ann_mon_vars import f_seasonal_annual_vars
from f_percentile_calc_reference import f_percentile_calc_reference

# === Category Mapping ===
# grouped_categories = {
#     "Flood Stress": ['PREH'],
#     "Drought Stress": ['PREL', 'CMI', 'kbdi', 'spei_gamma_01', 'spei_gamma_03', 'spei_gamma_04',
#                        'spi_gamma_01', 'spi_gamma_03', 'spi_gamma_04'],
#     "Heat Stress": ['DGDH26', 'DGDH27', 'DGDH28', 'DGDH29', 'DGDH30', 'DTR'],
#     "Growing Degree Days": ['GDD_10', 'GDD_13pt3', 'GDD_15pt6', 'GDD_4pt4', 'GDD_7pt2'],
#     "Cold Stress": ['NGDL0', 'NGDL1', 'NGDL2', 'NGDL3', 'NGDL4', 'DGDL6', 'DGDL7', 'DGDL8', 'DGDL9', 'DGDL10', 'FD']
# }
def process_dgdh(product, model_folder_path, fpath_CI,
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

    # === 1. Filter relevant years ===
    # create CDO object
    cdo = Cdo()
    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    ############### DGDH    ###############
    tmax_file = f"{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # tmax_file =  '/lustre/orion/proj-shared/cli138/dr6/CMIP6-Downscaled-VIC/RegCM/ACCESS-CM2_ssp585_r1i1p1f1_RegCM_Daymet/tmax/ACCESS-CM2_ssp585_r1i1p1f1_RegCM_Daymet_VIC4_tmax_2024.nc'

    # Extract variable name and units from the first file
    with xr.open_dataset(tmax_file) as ds:
        tmax_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
        print(f"📌Detected tmax variable: {tmax_varnm}")


    # splitting data as the command is failing
    chunk_size = 5 # lower the chunk size if you have memory issues
    # chunk_size = 40 # higher chunk size if you have enough memory
    years_chunks = []

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)
   
    # Create temp dir for intermediate chunk outputs # remove previous files
    temp_dir = f"{fpath_CI}/tmp"
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'DGDH*.nc'))
        for f in files:
            os.remove(f) 

    # Create temp directory for intermediate files
    for thr in range(26, 31):
        try:
            os.makedirs(temp_dir, exist_ok=True)
            # ...existing code...
        except:
            print('folder exists')

        chunk_files = []
        for start_year, end_year in years_chunks:
            # Build output file for this chunk
            chunk_output = os.path.join(temp_dir, f"DGDH{thr}_monthlycount_{start_year}_{end_year}.nc")
            try:
                os.remove(chunk_output)
            except FileNotFoundError:
                print(f"Chunk output file {chunk_output} does not exist, continuing...")
            chunk_files.append(chunk_output)
            try:
                os.remove(chunk_output)
            except:
                print('file does not exist')
            # Expression with threshold adjustment
            # expr = f"DGDH{thr}=max({tmax_varnm}-{thr},0)"
            expr = f"DGDH{thr}=({tmax_varnm}-{thr})>0 ? ({tmax_varnm}-{thr}) : 0"
            
            cdo_command = ['cdo', '--no_history'] + [#general_metainfo_NRP + 

                f'-setattribute,DGDH{thr}@long_name=Monthly days growing degree high (DGDH {thr}C)',
                f'-setattribute,DGDH{thr}@units=days/month',
                f'-setattribute,Description=DGDH is the number of days in a month when maximum temperature is exceeding threshold temperature of {thr}C. It indicates extreme daytime heat stress for crop development.',
                '-monsum',
                '-gtc,0',
                '-abs',
                f'-expr,{expr}',
                f'-selyear,{start_year}/{end_year}',
                tmax_file,
                chunk_output
            ]
            print("Running CDO command for chunk:", " ".join(cdo_command))
            subprocess.run(cdo_command, check=True)

        # Now merge chunk outputs into final output file
        final_output = os.path.join(fpath_CI, f"Monthly_Vars/DGDH{thr}_monthlycount.nc")
        try:
            os.remove(final_output)     
        except FileNotFoundError:
            print(f"Final output file {final_output} does not exist, continuing...")
        merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
        print("Merging chunk files into final output:", " ".join(merge_command))
        subprocess.run(merge_command, check=True)
        print(f"Final merged output for threshold {thr} saved to: {final_output}")
        
        # remove chunk files
        if os.path.exists(temp_dir):
            files = glob.glob(os.path.join(temp_dir, f'DGDH{thr}_*.nc'))
            for f in files:
               os.remove(f)  # remove the first file
            # os.rmdir(temp_dir)
            print(f"Removed all contents of {temp_dir}")
        else:
            print(f"Directory {temp_dir} does not exist.")

    #Monthly/Seasonal/annual vars
    for thr in range(26, 31): 
        input_file = f'{fpath_CI}/Monthly_Vars/DGDH{thr}_monthlycount.nc'.format(thr)
        out_seas_path = f'{fpath_CI}/Seasonal_Vars/DGDH{thr}_season_avg.nc'.format(thr)
        out_ann_path = f'{fpath_CI}/Annual_Vars/DGDH{thr}_ann_avg.nc'.format(thr)
        out_mon_path = None

        if not os.path.exists(input_file):
            print(f" Skipping DGDH{thr}: {input_file} not found.")
            continue
        f_seasonal_annual_vars(in_file_path = input_file,
                                out_seas_path = out_seas_path, 
                                out_ann_path = out_ann_path, 
                                out_mon_path = out_mon_path,
                                product = product, 
                                input_intermediate = None, 
                                ci_index = 'Yes',
                                var_name = f'DGDH{thr}', 
                                general_metadata_info = general_metainfo_NRP,
                                unit_seas = 'days/season', # units are none if it is not a climate index
                                unit_ann = 'days/year',# units are none if it is not a climate index
                                unit_mon = None,
                                var_long_name_seas = f'Seasonal days growing degree high (DGDH {thr}C)',
                                var_long_name_ann = f'Annual days growing degree high (DGDH {thr}C)',    
                                var_long_name_mon = None,
                                description_ann = f"Annual average of monthly DGDH{thr}C. DGDH at monthly scale is the number of days when maximum temperature is exceeding threshold temperature of {thr}C. It indicates extreme heat stress for crop development.",
                                description_seas = f"Seasonal average of monthly DGDH{thr}C. DGDH at monthly scale is the number of days when maximum temperature is exceeding threshold temperature of {thr}C. It indicates extreme heat stress for crop development.", 
                                description_mon =  None)

def process_ngdl_dgdl(product, model_folder_path, fpath_CI,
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

    # === 1. Filter relevant years ===
    # create CDO object
    cdo = Cdo()
    ############### NGDL    ###############
    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return    
    tmin_file = f"{fpath_CI}/Preliminary_vars/Tmin/Tmin_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # tmax_file =  '/lustre/orion/proj-shared/cli138/dr6/CMIP6-Downscaled-VIC/RegCM/ACCESS-CM2_ssp585_r1i1p1f1_RegCM_Daymet/tmax/ACCESS-CM2_ssp585_r1i1p1f1_RegCM_Daymet_VIC4_tmax_2024.nc'

    # Extract variable name and units from the first file
    # Extract variable name and units from the first file
    with xr.open_dataset(tmin_file) as ds:
        temp_var = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
        print(f"📌Detected tmax variable: {temp_var}")

    # Adjust if units are in Kelvin
    # splitting data as the command is failing
    chunk_size = 5 # lower the chunk size if you have memory issues
    # chunk_size = 40 # higher chunk size if you have enough memory
    years_chunks = []

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)
    # Create temp dir for intermediate chunk outputs
    temp_dir = f"{fpath_CI}/tmp"
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'NGDL*.nc'))
        for f in files:
            os.remove(f) 
    # Create temp directory for intermediate files
    for thr in range(0, 5):
        try:
            # temp_dir = os.mkdir(f"{base_path}/{product}/{folders[model_select1]}/tmp")
                # ...existing code...
            temp_dir = f"{fpath_CI}/tmp"
            os.makedirs(temp_dir, exist_ok=True)
            # ...existing code...
        except:
            print('folder exists')


        chunk_files = []
        for start_year, end_year in years_chunks:
            # Build output file for this chunk
            chunk_output = os.path.join(temp_dir, f"NGDL{thr}_monthlycount_{start_year}_{end_year}.nc")
            try:
                os.remove(chunk_output)
            except FileNotFoundError:
                print(f"Chunk output file {chunk_output} does not exist, continuing...")
            chunk_files.append(chunk_output)
            # Expression with threshold adjustment
            # expr = f"NGDL{thr}=min({temp_var}-{thr},0)"
            expr = f"NGDL{thr}=({temp_var}-{thr})<0 ? ({temp_var}-{thr}) : 0"
            
            cdo_command = ['cdo', '--no_history'] + [#general_metainfo_NRP + 
            
                f'-setattribute,NGDL{thr}@long_name=Monthly nights growing degree high (NGDL {thr}C),NGDL{thr}@units=days/month',
                f'-setattribute,Description=NGDL is the number of nights in a month when minimum temperature is lower than threshold temperature of {thr}C. It indicates extreme nighttime cold stress for crop development.',
                '-monsum',
                '-gtc,0',
                '-abs',
                f'-expr,{expr}',
                f'-selyear,{start_year}/{end_year}',
                tmin_file,
                chunk_output
            ]
            print("Running CDO command for chunk:", " ".join(cdo_command))
            subprocess.run(cdo_command, check=True)
            # try:
            #     subprocess.run(cdo_command, check=True, capture_output=True, text=True)
            # except subprocess.CalledProcessError as e:
            #     print(f"Error for chunk {start_year}-{end_year}: {e.stderr}")
            #     raise
            
        # Now merge chunk outputs into final output file
        final_output = os.path.join(fpath_CI, f"Monthly_Vars/NGDL{thr}_monthlycount.nc")
        try:
            os.remove(final_output)
        except FileNotFoundError:
            print(f"Final output file {final_output} does not exist, continuing...")
        merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
        print("Merging chunk files into final output:", " ".join(merge_command))
        subprocess.run(merge_command, check=True)
        print(f"Final merged output for threshold {thr} saved to: {final_output}")

        # Delete large variables related to NGDL processing
        #del temp_var, units, unit_correction, chunk_size, years_chunks, temp_dir, chunk_files, chunk_output, expr, cdo_command, final_output, merge_command

        # Run garbage collection to free up memory
        gc.collect()

    # remove chunk files
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'NGDL*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir}")
    else:
        print(f"Directory {temp_dir} does not exist.")

    for thr in range(0, 5): 
        input_file = f'{fpath_CI}/Monthly_Vars/NGDL{thr}_monthlycount.nc'.format(thr)
        out_seas_path = f'{fpath_CI}/Seasonal_Vars/NGDL{thr}_season_avg.nc'.format(thr)
        out_ann_path = f'{fpath_CI}/Annual_Vars/NGDL{thr}_ann_avg.nc'.format(thr)
        out_mon_path = None

        f_seasonal_annual_vars(in_file_path = input_file,
                                out_seas_path = out_seas_path, 
                                out_ann_path = out_ann_path, 
                                out_mon_path = out_mon_path,
                                product = product, 
                                input_intermediate = None, 
                                ci_index = 'Yes',
                                var_name = f'NGDL{thr}', 
                                general_metadata_info = general_metainfo_NRP,
                                unit_seas = 'days/season', # units are none if it is a climate index
                                unit_ann = 'days/year',# units are none if it is a climate index
                                unit_mon = None,
                                var_long_name_seas = f'Seasonal nights growing degree high (NGDL {thr}C))',
                                var_long_name_ann = f'Annual nights growing degree high (NGDL {thr}C)',    
                                var_long_name_mon = None,
                                description_ann = f"Annual average of NGDL{thr}C. NGDL at monthly scale is defiwhen minimum temperature is lower than threshold temperature of {thr}C. It indicates extreme nighttime cold stress for crop development.",
                                description_seas = f"Seasonal average of NGDL{thr}C. NGDL at monthly scale is the number of nights exceeding threshold temperature in a month (min(tmin-theta,0) where theta={thr}C). It indicates extreme nighttime cold stress for crop development.", 
                                description_mon =  None)
            
    
    ############### DGDL    ###############
        
    tmax_file = f"{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # tmax_file =  '/lustre/orion/proj-shared/cli138/dr6/CMIP6-Downscaled-VIC/RegCM/ACCESS-CM2_ssp585_r1i1p1f1_RegCM_Daymet/tmax/ACCESS-CM2_ssp585_r1i1p1f1_RegCM_Daymet_VIC4_tmax_2024.nc'

    # Extract variable name and units from the first file
    with xr.open_dataset(tmax_file) as ds:
        temp_var = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
        print(f"📌Detected tmax variable: {temp_var}")
    # Adjust if units are in Kelvin
    # splitting data as the command is failing
    chunk_size = 5 # lower the chunk size if you have memory issues
    # chunk_size = 40 # higher chunk size if you have enough memory
    years_chunks = []

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)
    # Create temp dir for intermediate chunk outputs
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'DGDL*.nc'))
        for f in files:
            os.remove(f) 

    # Create temp directory for intermediate files
    for thr in range(6, 11):
        try:
            # temp_dir = os.mkdir(f"{base_path}/{product}/{folders[model_select1]}/tmp")
                # ...existing code...
            temp_dir = f"{fpath_CI}/tmp"
            os.makedirs(temp_dir, exist_ok=True)
            # ...existing code...
        except:
            print('folder exists')

        chunk_files = []
        for start_year, end_year in years_chunks:
            # Build output file for this chunk
            chunk_output = os.path.join(temp_dir, f"DGDL{thr}_monthlycount_{start_year}_{end_year}.nc")
            try:
                os.remove(chunk_output)
            except FileNotFoundError:
                print(f"Chunk output file {chunk_output} does not exist, continuing...")
            chunk_files.append(chunk_output)
            # Expression with threshold adjustment
            #expr = f"DGDL{thr}=min({temp_var}-{thr}, 0)"
            expr = f"DGDL{thr}=({temp_var}-{thr})<0 ? ({temp_var}-{thr}) : 0"

            cdo_command = ['cdo', '--no_history'] + [#general_metainfo_NRP + 
            
                f'-setattribute,DGDL{thr}@long_name=Monthly days growing degree high (DGDL {thr}C),DGDL{thr}@units=days/month',
                f'-setattribute,Description=DGDL is the number of days in a month when maximum temperature exceeds threshold temperature of theta={thr}C). It indicates extreme daytime cold stress for crop development.',
                '-monsum',
                '-gtc,0',
                '-abs',
                f'-expr,{expr}',
                f'-selyear,{start_year}/{end_year}',
                tmax_file,
                chunk_output
            ]
            print("Running CDO command for chunk:", " ".join(cdo_command))
            # subprocess.run(cdo_command, check=True)
            try:
                subprocess.run(cdo_command, check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                print(f"Error for chunk {start_year}-{end_year}: {e.stderr}")
                raise
            
        # Now merge chunk outputs into final output file
        final_output = os.path.join(fpath_CI, f"Monthly_Vars/DGDL{thr}_monthlycount.nc")
        try:
            os.remove(final_output)
        except FileNotFoundError:
            print(f"Final output file {final_output} does not exist, continuing...")
        merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
        print("Merging chunk files into final output:", " ".join(merge_command))
        subprocess.run(merge_command, check=True)
        print(f"Final merged output for threshold {thr} saved to: {final_output}")
        if os.path.exists(temp_dir):
            files = glob.glob(os.path.join(temp_dir, f'DGDL{thr}_monthlycount_*.nc'))
            for f in files:
               os.remove(f)  # remove the first file
            # os.rmdir(temp_dir)
            print(f"Removed all contents of {temp_dir} (folder kept)")
        else:
            print(f"Directory {temp_dir} does not exist.")
        # Delete large variables related to NGDL processing
    # del tmax_file, temp_var, units, unit_correction, chunk_size, years_chunks, temp_dir, chunk_files, chunk_output, expr, cdo_command, final_output, merge_command

    # Run garbage collection to free up memory
    gc.collect()

    for thr in range(6, 11): 
        input_file = f'{fpath_CI}/Monthly_Vars/DGDL{thr}_monthlycount.nc'.format(thr)
        out_seas_path = f'{fpath_CI}/Seasonal_Vars/DGDL{thr}_season_avg.nc'.format(thr)
        out_ann_path = f'{fpath_CI}/Annual_Vars/DGDL{thr}_ann_avg.nc'.format(thr)
        out_mon_path = None

        f_seasonal_annual_vars(in_file_path = input_file,
                                out_seas_path = out_seas_path, 
                                out_ann_path = out_ann_path, 
                                out_mon_path = out_mon_path,
                                product = product, 
                                input_intermediate = None, 
                                ci_index = 'Yes',
                                var_name = f'DGDL{thr}', 
                                general_metadata_info = general_metainfo_NRP,
                                unit_seas = 'days/season', # units are none if it is a climate index
                                unit_ann = 'days/year',# units are none if it is a climate index
                                unit_mon = None,
                                var_long_name_seas = f'Seasonal days growing degree low (DGDL {thr}C))',
                                var_long_name_ann = f'Annual days growing degree low (DGDL {thr}C)',    
                                var_long_name_mon = None,
                                description_ann = f"Annual average of DGDL{thr}C. DGDL at monthly scale is the number of days when maximum temperature exceeds threshold temperature of theta={thr}C). It indicates extreme daytime cold stress for crop development.",
                                description_seas = f"Seasonal average of DGDL{thr}C. DGDL at monthly scale is the number of days when maximum temperature exceeds threshold temperature of theta={thr}C). It indicates extreme daytime cold stress for crop development.", 
                                description_mon =  None)
        
    # remove chunk files
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'DGDL*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir}")
    else:
        print(f"Directory {temp_dir} does not exist.")


def process_prel_preh(product, model_folder_path, fpath_CI,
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

    # === 1. Filter relevant years ===
    # create CDO object
    # from cdo import Cdo 
    cdo = Cdo() 
    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    ############### PREL    ###############
    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # extracting ppt variable name
    ds = xr.open_dataset(ppt_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()
    # Create temp dir for intermediate chunk outputs
    try:
        # temp_dir = os.mkdir(f"{base_path}/{product}/{folders[model_select1]}/tmp")
            # ...existing code...
        temp_dir = f"{fpath_CI}/tmp"
        os.makedirs(temp_dir, exist_ok=True)
        # ...existing code...
    except:
        print('folder exists')

    chunk_size = 5 # lower the chunk size if you have memory issues
    # chunk_size = 40 # higher chunk size if you have enough memory
    years_chunks = []

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)

    thr = 2
    expr = f"PREL=({ppt_varnm}-{thr})<0 ? ({ppt_varnm}-{thr}) : 0"

    chunk_files = []
    for start_year, end_year in years_chunks:
        # Build output file for this chunk
        chunk_output = os.path.join(temp_dir, f"PREL_monthlycount_{start_year}_{end_year}.nc")
        try:
            os.remove(chunk_output)
        except FileNotFoundError:
            print(f"Chunk output file {chunk_output} does not exist, continuing...")
        chunk_files.append(chunk_output)
        # Construct the CDO command
        cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
            f'-setattribute,PREL@long_name=Monthly precipitation low,PREL@units=days/month',
            f'-setattribute,Description=PREL captures drought stress. Daily precipitation is lower than 2 mm indicates low precipitation that would affect crop growth.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value
            # f"-expr,PREL=min({ppt_varnm} - {thr}, 0)", # Expression calculation
            f"-expr,{expr}",
            f'-selyear,{start_year}/{end_year}',
            ppt_file,  # Input file
            chunk_output # Output file
        ]

        subprocess.run(cdo_command, check=True)

    # Now merge chunk outputs into final output file
    final_output = os.path.join(fpath_CI, f"Monthly_Vars/PREL_monthlycount.nc")
    merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
    print("Merging chunk files into final output:", " ".join(merge_command))
    subprocess.run(merge_command, check=True)
    # print(f"Final merged output for threshold {thr} saved to: {final_output}")
    # remove chunk files
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'PREL*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir}")
    else:
        print(f"Directory {temp_dir} does not exist.")


    input_file = f'{fpath_CI}/Monthly_Vars/PREL_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/PREL_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/PREL_ann_avg.nc'
    out_mon_path = None

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = out_mon_path,
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'PREL', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal precipitation high',
                            var_long_name_ann = f'Annual precipitation high',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of PREL. PREH captures dry stress. Daily precipitation is less than 2 mm indicates low precipitation that would affect crop growth.",
                            description_seas = f"Seasonal average of PREL. PREH captures dry stress. Daily precipitation is less than 2 mm indicates low precipitation that would affect crop growth.", 
                            description_mon =  None)
    ############### PREH   ###############
    chunk_size = 5 # lower the chunk size if you have memory issues
    # chunk_size = 40 # higher chunk size if you have enough memory
    years_chunks = []

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)
    # Create temp dir for intermediate chunk outputs
    try:
        # temp_dir = os.mkdir(f"{base_path}/{product}/{folders[model_select1]}/tmp")
            # ...existing code...
        temp_dir = f"{fpath_CI}/tmp"
        os.makedirs(temp_dir, exist_ok=True)
        # ...existing code...
    except:
        print('folder exists')
    # === PREH} ===
    
    thr = 0.1
    expr = f"PREH=({ppt_varnm}-{thr})>0 ? ({ppt_varnm}-{thr}) : 0"

    chunk_files = []
    for start_year, end_year in years_chunks:
        # Build output file for this chunk
        chunk_output = os.path.join(temp_dir, f"PREH_monthlycount_{start_year}_{end_year}.nc")
        try:
            os.remove(chunk_output)
        except FileNotFoundError:
            print(f"Chunk output file {chunk_output} does not exist, continuing...")
        chunk_files.append(chunk_output)
        # Construct the CDO command
        cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
            f'-setattribute,PREH@long_name=Monthly precipitation low,PREH@units=days/month',
            f'-setattribute,Description=PREH captures wet stress. Daily precipitation is higher than 0.1 mm indicates high precipitation that would affect crop growth.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value
            # f"-expr,PREH=max({ppt_varnm} - {thr}, 0)", # Expression calculation
            f"-expr,{expr}",
            f'-selyear,{start_year}/{end_year}',
            ppt_file,  # Input file
            chunk_output # Output file
        ]

        subprocess.run(cdo_command, check=True)

    # Now merge chunk outputs into final output file
    final_output = os.path.join(fpath_CI, f"Monthly_Vars/PREH_monthlycount.nc")
    merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
    print("Merging chunk files into final output:", " ".join(merge_command))
    subprocess.run(merge_command, check=True)
    print(f"Final merged output for threshold {thr} saved to: {final_output}")

    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, 'PREH*.nc'))
        for f in files:
            if os.path.isfile(f):
                os.remove(f)
            # elif os.path.isdir(f):
            #     shutil.rmtree(f)
        print(f"Removed all contents of {temp_dir} (folder kept)")
    else:
        print(f"Directory {temp_dir} does not exist.")

    
    input_file = f'{fpath_CI}/Monthly_Vars/PREH_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/PREH_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/PREH_ann_avg.nc'
    out_mon_path = None

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = out_mon_path,
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'PREH', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal precipitation high',
                            var_long_name_ann = f'Annual precipitation high',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of PREH. PREH captures wet stress. Daily precipitation is higher than 0.1 mm indicates high precipitation that would affect crop growth.",
                            description_seas = f"Seasonal average of PREH. PREH captures wet stress. Daily precipitation is higher than 0.1 mm indicates high precipitation that would affect crop growth.", 
                            description_mon =  None)
    
def process_dtr(product, model_folder_path, fpath_CI,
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
    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    ########### DTR ########
    out_dir = f'{fpath_CI}/Monthly_Vars'
    directory = f'{fpath_CI}/Preliminary_vars'
    percentile = 90
    #  Construct the CDO command
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
        f'-setattribute,DTR@long_name=Monthly diurnal temperature,DTR@units=days/month',
        f'-setattribute,Description=Monthly DTR is the number of days in a month when DTR exceeds 90th percentile of DTR between {ipcc_period_nm_meta}.',
        '-gtc,0',                    # Greater than comparison with 0
        '-abs',                      # Absolute value
        '-gt', # DTR > DTR_90th
        f'-selyear,{years[0]}/{end_base_year}',
        f'{directory}/DTR_Daily.nc',           # Greater-than operation with percentile file
        f'{directory}/DTR_{percentile}thpctl_{ipcc_period_nm}.nc',  # Percentile file
        #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
        f'{out_dir}/DTR_Monthlycount.nc'      # Final output file
    ]

    subprocess.run(cdo_command, check=True)


    input_file = f'{fpath_CI}/Monthly_Vars/DTR_Monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/DTR_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/DTR_ann_avg.nc'

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'DTR', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal diurnal temperature',
                            var_long_name_ann = f'Annual diurnal temperature',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of DTR monthly count. Monthly DTR is the number of days in a month when DTR exceeds 90th percentile of DTR between {ipcc_period_nm_meta}.",
                            description_seas = f"Seasonal average of DTR monthly count. Monthly DTR is the number of days in a month when DTR exceeds 90th percentile of DTR between {ipcc_period_nm_meta}.", 
                            description_mon =  None)
    
def process_fd_sd(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return

    ############### FD    ###############
    try:
        # temp_dir = os.mkdir(f"{base_path}/{product}/{folders[model_select1]}/tmp")
            # ...existing code...
        temp_dir = f"{fpath_CI}/tmp"
        os.makedirs(temp_dir, exist_ok=True)
        # ...existing code...
    except:
        print('folder exists')

    chunk_size = 5 # lower the chunk size if you have memory issues
    # chunk_size = 40 # higher chunk size if you have enough memory
    years_chunks = []

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    ######## Frost Days ########
    tmin_file = f"{fpath_CI}/Preliminary_vars/Tmin/Tmin_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    with xr.open_dataset(tmin_file) as ds:
        tmin_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {tmin_varnm}")

    chunk_files = []
    for start_year, end_year in years_chunks:
        # Build output file for this chunk
        chunk_output = os.path.join(temp_dir, f"FD_monthlycount_{start_year}_{end_year}.nc")
        try:
            os.remove(chunk_output)
        except FileNotFoundError:
            print(f"Chunk output file {chunk_output} does not exist, continuing...")
        chunk_files.append(chunk_output)
    #  Construct the CDO command
        cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
            '-setattribute,FD@long_name=Monthly frost days,FD@units=days/month',
            f'-setattribute,Description=Number of days in a month when the minimum temperature is below 0C.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value
            f"-expr,FD=({tmin_varnm}<0)", 
            f'-selyear,{start_year}/{end_year}',
            tmin_file ,
            chunk_output #f'{fpath_CI}/Monthly_Vars/FD_monthlycount.nc'
        ]
        subprocess.run(cdo_command, check=True)

    # Now merge chunk outputs into final output file
    final_output = os.path.join(fpath_CI, f"Monthly_Vars/FD_monthlycount.nc")
    try:
        os.remove(final_output)
    except FileNotFoundError:
        print(f"file does not exist, continuing...")
    merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
    print("Merging chunk files into final output:", " ".join(merge_command))
    subprocess.run(merge_command, check=True)

    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'FD*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir}")
    else:
        print(f"Directory {temp_dir} does not exist.")

    # print(f"Final merged output for threshold {thr} saved to: {final_output}")

    input_file = f'{fpath_CI}/Monthly_Vars/FD_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/FD_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/FD_ann_avg.nc'

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'FD', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal frost days',
                            var_long_name_ann = f'Annual frost days',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of FD monthly count. Monthly FD is the number of days in a month when the minimum temperature is below 0C.",
                            description_seas = f"Seasonal average of FD monthly count. Monthly FD is the number of days in a month when the minimum temperature is below 0C.", 
                            description_mon =  None)
    
    ########## Summer days ##########
    tmax_file = f"{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    with xr.open_dataset(tmax_file) as ds:
        tmax_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {tmax_varnm}")

    #  Construct the CDO command
    chunk_files = []
    for start_year, end_year in years_chunks:
        # Build output file for this chunk
        chunk_output = os.path.join(temp_dir, f"SD_monthlycount_{start_year}_{end_year}.nc")
        try:
            os.remove(chunk_output)
        except FileNotFoundError:
            print(f"Chunk output file {chunk_output} does not exist, continuing...")
        chunk_files.append(chunk_output)
        cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
            '-setattribute,SD@long_name=Monthly summer says,SD@units=days/month',
            f'-setattribute,Description=Number of days in a month when the maximum temperature is above 25C.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value
            f"-expr,SD=({tmax_varnm}>25)", # Expression calculation
            f'-selyear,{start_year}/{end_year}',
            tmax_file,  # Input file
            chunk_output# Output file
        ]

        subprocess.run(cdo_command, check=True)

    final_output = os.path.join(fpath_CI, f"Monthly_Vars/SD_monthlycount.nc")
    try:
        os.remove(final_output)
    except FileNotFoundError:
        print(f"file does not exist, continuing...")
    merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
    print("Merging chunk files into final output:", " ".join(merge_command))
    subprocess.run(merge_command, check=True)

    

    input_file = f'{fpath_CI}/Monthly_Vars/SD_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/SD_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/SD_ann_avg.nc'

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'SD', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal summer days',
                            var_long_name_ann = f'Annual summer days',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of SD monthly count. Monthly SD is the number of days in a month when the maximum temperature is above 25C.",
                            description_seas = f"Seasonal average of SD monthly count. Monthly SD is the number of days in a month when the maximum temperature is above 25C.", 
                            description_mon =  None)
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'SD*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir}")
    else:
        print(f"Directory {temp_dir} does not exist.")

def process_hd_hn_cd_cn(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
        ########## hot days ##########
    percentile = 90
    cdo_command = ['cdo', '-O', 'monsum',       # Monthly sum operation
        '-gtc,0',                    # Greater than comparison with 0
        '-abs',                      # Absolute value
        '-gt', # Tmax > Tmax_90th
        f'-selyear,{years[0]}/{end_base_year}',
        f"{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc",           # Greater-than operation with percentile file
        f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_{percentile}thpctl_{ipcc_period_nm}.nc',  # Percentile file
        #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
        f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount_tmp.nc'      # Final output file
    ]
    subprocess.run(cdo_command, check=True)

    cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
        '-setattribute,Hot_days@long_name=Monthly hot days, Hot_days@units=days/month',
        f'-setattribute,Description=Number of days in a month when maximum temperature remains above the 90th percentile of the maximum temperature which is estimated using reference period {ipcc_period_nm_meta}.',
        '-chname,tmax,Hot_days',  # Rename tmax to Hot_days
        f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount_tmp.nc',                   # Input: intermediate output file
        f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount.nc'                   # Output: final file with renamed variable
    ]
    subprocess.run(cdo_command_2, check=True)

    os.remove(f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount_tmp.nc')

    input_file = f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Hot_days_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/Hot_days_ann_avg.nc'

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'Hot_days', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal hot days',
                            var_long_name_ann = f'Annual hot days',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly hot days. The number of hot days in a month is when maximum temperature remains above the 90th percentile of the maximum temperature which is measured using reference period {ipcc_period_nm_meta}.",
                            description_seas = f"Seasonal average of monthly hot days. The number of hot days in a month is when maximum temperature remains above the 90th percentile of the maximum temperature which is measured using reference period {ipcc_period_nm_meta}.", 
                            description_mon =  None)
    
    ###### Cold days ######
    percentile = 10
    cdo_command = [
        'cdo', '-O', 'monsum',       # Monthly sum operation
        '-gtc,0',                    # Greater than comparison with 0
        '-abs',                      # Absolute value
        '-lt', # # Tmax < Tmax_10th
        # f'-selyear,{years[0]}/{end_base_year}',
        f"{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc",           # Greater-than operation with percentile fil
        f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_{percentile}thpctl_{ipcc_period_nm}.nc',  # Percentile file
        #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
        f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount_tmp.nc' # final output
    ]
    subprocess.run(cdo_command, check=True)

    cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
        '-setattribute,Cold_days@long_name=Monthly cold days,Cold_days@units=days/month',
        f'-setattribute,Description=Number of days in a month when maximum Temperature is less than the 10th percentile of the maximum temperature which is estimated using reference period {ipcc_period_nm_meta}.',
        '-chname,tmax,Cold_days',  # Rename tmax to Cold_days
        f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount_tmp.nc',                   # Input: intermediate output file
        f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount.nc'                   # Output: final file with renamed variable
    ]
    subprocess.run(cdo_command_2, check=True)

    os.remove(f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount_tmp.nc')

    input_file = f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Cold_days_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/Cold_days_ann_avg.nc'

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'Cold_days', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal cold days',
                            var_long_name_ann = f'Annual cold days',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly cold days. The number of hot days in a month is when maximum temperature remains below the 10th percentile of the maximum temperature which is measured using reference period {ipcc_period_nm_meta}.",
                            description_seas = f"Seasonal average of monthly cold days. The number of hot days in a month is when maximum temperature remains below the 10th percentile of the maximum temperature which is measured using reference period {ipcc_period_nm_meta}.", 
                            description_mon =  None)
    
    ###### Hot nights ######
    percentile = 90
    cdo_command = [
        'cdo', '-O', 'monsum',       # Monthly sum operation
        '-gtc,0',                    # Greater than comparison with 0
        '-abs',                      # Absolute value
        '-gt',                          # Tmin > Tmin_90th
        f'-selyear,{years[0]}/{end_base_year}',
        f"{fpath_CI}/Preliminary_vars/Tmin/Tmin_daily_{years[0]}_{end_base_year}.nc",           # Greater-than operation with percentile fil
        f'{fpath_CI}/Preliminary_vars/Tmin/Tmin_{percentile}thpctl_{ipcc_period_nm}.nc',  # Percentile file
        #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
        f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount_tmp.nc' # final output
    ]
    subprocess.run(cdo_command, check=True)


    cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
        '-setattribute,Hot_nights@long_name=Monthly hot nights,Hot_nights@units=days/month',
        f'-setattribute,Description=Number of days in a month when minimum temperature is exceeding the 90th percentile of the minimum temperature which is estimated using reference period {ipcc_period_nm_meta}.',
        '-chname,tmin,Hot_nights',  # Rename tmax to hot nights
        f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount_tmp.nc',                   # Input: intermediate output file
        f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount.nc'                   # Output: final file with renamed variable
    ]
    subprocess.run(cdo_command_2, check=True)


    os.remove(f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount_tmp.nc')

    input_file = f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Hot_nights_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/Hot_nights_ann_avg.nc'

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'Hot_nights', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal hot nights',
                            var_long_name_ann = f'Annual hot nights',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly hot nights. The number of hot nights in a month is when minimum temperature is exceeding the 90th percentile of the minimum temperature which is estimated using reference period {ipcc_period_nm_meta}.",
                            description_seas = f"Seasonal average of monthly hot nights. The number of hot nights in a month is when minimum temperature is exceeding the 90th percentile of the minimum temperature which is estimated using reference period {ipcc_period_nm_meta}.", 
                            description_mon =  None)
    
    ###### Cold nights ######
    percentile = 10
    cdo_command = [
        'cdo', '-O', 'monsum',       # Monthly sum operation
        '-gtc,0',                    # Greater than comparison with 0
        '-abs',                      # Absolute value
        '-lt',                          # # Tmin < Tmin_10th
        f'-selyear,{years[0]}/{end_base_year}',
        f"{fpath_CI}/Preliminary_vars/Tmin/Tmin_daily_{years[0]}_{end_base_year}.nc",           # Greater-than operation with percentile fil
        f'{fpath_CI}/Preliminary_vars/Tmin/Tmin_{percentile}thpctl_{ipcc_period_nm}.nc',  # Percentile file
        #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
        f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount_tmp.nc' # final output
    ]
    subprocess.run(cdo_command, check=True)


    cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
        '-setattribute,Cold_nights@long_name=Monthly cold nights,Cold_nights@units=days/month',
        f'-setattribute,Description=Number of days in a month when minimum temperature is lower than the 10th percentile of the minimum temperature which is estimated using reference period {ipcc_period_nm_meta}.',
        '-chname,tmin,Cold_nights',  # Rename tmax to Hot_days
        f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount_tmp.nc',                   # Input: intermediate output file
        f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount.nc'                  # Output: final file with renamed variable
    ]
    subprocess.run(cdo_command_2, check=True)

    os.remove(f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount_tmp.nc')

    input_file = f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Cold_nights_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/Cold_nights_ann_avg.nc'

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'Cold_nights', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal cold nights',
                            var_long_name_ann = f'Annual cold nights',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly cold nights. The number of cold nights in a month is when minimum temperature is lower than the 10th percentile of the minimum temperature which is estimated using reference period {ipcc_period_nm_meta}.",
                            description_seas = f"Seasonal average of monthly cold nights. The number of cold nights in a month is when minimum temperature is lower than the 10th percentile of the minimum temperature which is estimated using reference period {ipcc_period_nm_meta}.", 
                            description_mon =  None)

def process_tn(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    ###### Tropical nights ######
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +[  # Monthly sum operation
                f'-setattribute,TN@long_name=Monthly tropical nights,TN@units=days/month',
                f'-setattribute,Description=Days when minimum temperature does not fall below 20 C.',
                '-gtc,0',  # Greater than comparison
                '-abs',  # Absolute value
                f"-expr,TN=(tmin>20)", # Expression calculation
                f'-selyear,{years[0]}/{end_base_year}',
                f"{fpath_CI}/Preliminary_vars/Tmin/Tmin_daily_{years[0]}_{end_base_year}.nc",    # Input file|
                f'{fpath_CI}/Monthly_Vars/Tropical_Nights_monthlycount.nc' # Output file
    ]
    subprocess.run(cdo_command, check=True)

    input_file = f'{fpath_CI}/Monthly_Vars/Tropical_Nights_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Tropical_Nights_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/Tropical_Nights_ann_avg.nc' # if needed

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'TN', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal tropical nights',
                            var_long_name_ann = f'Annual tropical nights',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly tropical nights. The number of tropical nights in a month is when minimum temperature does not fall below 20C",
                            description_seas = f"Seasonal average of monthly tropical nights. The number of tropical nights in a month is when minimum temperature does not fall below 20C", 
                            description_mon =  None)

def process_cei(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    #### CEI #####
    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # extracting ppt variable name
    ds = xr.open_dataset(ppt_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()
    ### greater than 1mm CEI
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +[  # Monthly sum operation
                f'-setattribute,ppt_gt_1mm@long_name=Monthly climate extreme index,ppt_gt_1mm@units=days/month',
                f'-setattribute,Description=Number of days in a month when precipitation is greater than 1mm.',
                '-gtc,0',  # Greater than comparison
                '-abs',  # Absolute value
                f"-expr,ppt_gt_1mm=({ppt_varnm}>1)", # Expression calculation
                f'-selyear,{years[0]}/{end_base_year}',
                ppt_file,  # Input file
                f'{fpath_CI}/Monthly_Vars/CEI_PPT_gt1mm_monthlycount.nc' # Output file
            
        ]
    subprocess.run(cdo_command, check=True)

    input_file = f'{fpath_CI}/Monthly_Vars/CEI_PPT_gt1mm_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/CEI_PPT_gt1mm_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/CEI_PPT_gt1mm_ann_avg.nc' # if needed

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'ppt_gt_1mm', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal climate extreme index',
                            var_long_name_ann = f'Annual climate extreme index',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly climate extreme index (CEI).",# Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is greater than 1mm.",
                            description_seas = f"Seasonal average of monthly climate extreme index.", #Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is greater than 1mm.",
                            description_mon =  None)
    ### less than 1mm CEI
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +[  # Monthly sum operation
                f'-setattribute,ppt_lt_1mm@long_name=Monthly climate extreme index,ppt_lt_1mm@units=days/month',
                f'-setattribute,Description=Number of days in a month when precipitation is less than 1mm.',
                '-gtc,0',  # Greater than comparison
                '-abs',  # Absolute value
                f"-expr,ppt_lt_1mm=({ppt_varnm}<1)", # Expression calculation
                f'-selyear,{years[0]}/{end_base_year}',
                ppt_file, # Input file
                f'{fpath_CI}/Monthly_Vars/CEI_PPT_lt1mm_monthlycount.nc' # Output file

    ]
    subprocess.run(cdo_command, check=True)

    input_file = f'{fpath_CI}/Monthly_Vars/CEI_PPT_lt1mm_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/CEI_PPT_lt1mm_season_avg.nc' 
    out_ann_path = f'{fpath_CI}/Annual_Vars/CEI_PPT_lt1mm_ann_avg.nc' # if needed

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_path = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = 'ppt_lt_1mm', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal climate extreme index',
                            var_long_name_ann = f'Annual climate extreme index',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly climate extreme index (CEI).",#Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is less than 1mm.",
                            description_seas = f"Seasonal average of monthly climate extreme index.",# Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is less than 1mm.",
                            description_mon =  None)
    

def process_gdd(product, model_folder_path, fpath_CI,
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
   
    #### Growing degree days (GDD) ####
    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return

    
    base_temp = [15.6, 
                13.3, 
                10, 
                7.2, 
                4.4
                ]
    c = 0
    base_temp_nm = ['15pt6', 
                    '13pt3', 
                    '10', 
                '7pt2', 
                '4pt4'
                ]

    attr_description = ['specific for cotton',
                        'specific for peanuts',
                        'specific for corn-sweetcorn-sorghum-rice-soybeans-beans',
                        'specific for potato and sunflower',
                        'specific for wheat-barley-rye-oats-canola-lettuce']
    tmean_file = f"{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    
    # Create temp dir
    temp_dir = f"{fpath_CI}/tmp"
    os.makedirs(temp_dir, exist_ok=True)

    # remove chunk files
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'GDD*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
    # === 2. Identify tmax Variable Name ===
    with xr.open_dataset(tmean_file) as ds:
        tmean_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {tmean_varnm}")


    # unit_correction = "-273.15" if 'k' in units else ""

    # Split years into chunks
    chunk_size = 5
    years_chunks = []
    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)
    for i, bt in enumerate(base_temp):
        chunk_files = []
        varname = f"GDD_{base_temp_nm[i]}"
        for start_year, end_year in years_chunks:
            chunk_output = os.path.join(temp_dir, f"{varname}_monthlycount_{start_year}_{end_year}.nc")
            try:
                os.remove(chunk_output)
            except FileNotFoundError:
                print(f"Chunk output file {chunk_output} does not exist, continuing...")
            chunk_files.append(chunk_output)

            # expr = f"{varname}=max(0,{tmean_varnm}-{bt})"
            expr = f"{varname}=({tmean_varnm}-{bt})>0 ? ({tmean_varnm}-{bt}) : 0"

            cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [ # Monthly sum operation
                f'-setattribute,{varname}@long_name=Monthly growing degree days w/ base temperature {bt}C',
                f'-setattribute,{varname}@units=days/month',
                f'-setattribute,Description=GDD measures the extent of heat that has accumulated over a period of time. This GDD is {attr_description[i]}.',
                '-gtc,0',  # Greater than comparison
                '-abs',  # Absolute value
                f"-expr,{expr}",
                f'-selyear,{start_year}/{end_year}',
                tmean_file, # Input file
                chunk_output  # Output file for GDD
            ]
            print("Running CDO command:", " ".join(cdo_command))
            subprocess.run(cdo_command, check=True)

        # Merge chunks
        final_output = os.path.join(fpath_CI, f"Monthly_Vars/GDD_BT_{base_temp_nm[i]}C_monthlycount.nc")
        merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]

        print("Merging files:", " ".join(merge_command))
        subprocess.run(merge_command, check=True)
        print(f"✅ Final merged file saved at: {final_output}")

    base_temp = [15.6, 13.3, 10, 
             7.2, 4.4]
    c = 0
    base_temp_nm = ['15pt6', '13pt3', '10', 
                '7pt2', '4pt4']
    for bt in base_temp:
        input_file = f'{fpath_CI}/Monthly_Vars/GDD_BT_{base_temp_nm[c]}C_monthlycount.nc'
        out_seas_path = f'{fpath_CI}/Seasonal_Vars/GDD_BT_{base_temp_nm[c]}C_season_avg.nc'
        out_ann_path = f'{fpath_CI}/Annual_Vars/GDD_BT_{base_temp_nm[c]}C_ann_avg.nc' # if needed
        f_seasonal_annual_vars(in_file_path = input_file,
                                out_seas_path = out_seas_path, 
                                out_ann_path = out_ann_path, 
                                out_mon_path = None, # these are already monthly values
                                product = product, 
                                input_intermediate = None, 
                                ci_index = 'Yes',
                                var_name = f'GDD_{base_temp_nm[c]}', 
                                general_metadata_info = general_metainfo_NRP,
                                unit_seas = 'days/season', # units are none if it is a climate index
                                unit_ann = 'days/year',# units are none if it is a climate index
                                unit_mon = None,
                                var_long_name_seas = f'Seasonal growing degree days w/ base temperature {bt}C',
                                var_long_name_ann = f'Annual growing degree days w/ base temperature {bt}C',    
                                var_long_name_mon = None,
                                description_ann = f"Annual average of monthly growing degree days (GDD). GDD measures the extent of heat that has accumulated over a period of time. This GDD is {attr_description[c]}.",
                                description_seas = f"Seasonal average of monthly growing degree days (GDD). GDD measures the extent of heat that has accumulated over a period of time. This GDD is {attr_description[c]}.",
                                description_mon =  None)
        c+=1

    # remove chunk files
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'GDD*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir} (folder kept)")
    else:
        print(f"Directory {temp_dir} does not exist.")

def process_cdd_hdd(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    #### Cooling degree days (CDD) ####
    thr = 18.3
    tmean_file = f"{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # === 2. Identify tmax Variable Name ===
    with xr.open_dataset(tmean_file) as ds:
        tmean_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {tmean_varnm}")

    years_chunks = []
    chunk_size  = 5  # Define the chunk size

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)
   
    # Create temp dir for intermediate chunk outputs # remove previous files
    temp_dir = f"{fpath_CI}/tmp"
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'CDD*.nc'))
        for f in files:
            os.remove(f) 
    
    # Create temp directory for intermediate files

    try:
        os.makedirs(temp_dir, exist_ok=True)
        # ...existing code...
    except:
        print('folder exists')

    chunk_files = []
    for start_year, end_year in years_chunks:
        # Build output file for this chunk
        chunk_output = os.path.join(temp_dir, f"CDD_monthlycount_{start_year}_{end_year}.nc")
        try:
            os.remove(chunk_output)
        except FileNotFoundError:
            print(f"Chunk output file {chunk_output} does not exist, continuing...")
        chunk_files.append(chunk_output)
        
        expr_cdd = f"CDD=({tmean_varnm}-{thr})>0 ? ({tmean_varnm}-{thr}) : 0"

        cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [  # Monthly sum operation
            f'-setattribute,CDD@long_name=Monthly cooling degree days w/ threshold temperature {thr}C,CDD@units=days/month',
            f'-setattribute,Description=CDD quantifies the energy requirements for residential cooling. It is defined as the number of degrees (in degree Celsius C) to be cooled above a given threshold.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value 
            f"-expr,{expr_cdd}",  # Expression calculation           
            # f"-expr,CDD=max({tmean_varnm}-{thr},0)", # Expression calculation
            f'-selyear,{start_year}/{end_year}',
            tmean_file, # Input file
            chunk_output
            ]
        
        print("Running CDO command for chunk:", " ".join(cdo_command))
        subprocess.run(cdo_command, check=True)

    # Now merge chunk outputs into final output file
    final_output = os.path.join(fpath_CI, f"Monthly_Vars/CDD_monthlycount.nc")
    try:
        os.remove(final_output)
    except FileNotFoundError:
        print(f"Final output file {final_output} does not exist, continuing...")
    merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
    print("Merging chunk files into final output:", " ".join(merge_command))
    subprocess.run(merge_command, check=True)
    print(f"Final merged output for threshold {thr} saved to: {final_output}")
    
    

    input_file = f'{fpath_CI}/Monthly_Vars/CDD_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/CDD_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/CDD_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'CDD', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'days/season', # units are none if it is a climate index
                        unit_ann = 'days/year',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Seasonal cooling degree days w/ threshold temperature {thr}C',
                        var_long_name_ann = f'Annual cooling degree days w/ threshold temperature {thr}C',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly cooling degree days (CDD). CDD quantifies the energy requirements for residential cooling. It is defined as the number of degrees (in degree Celsius C) to be cooled above a given threshold.",
                        description_seas = f"Seasonal average of monthly cooling degree days (CDD). CDD quantifies the energy requirements for residential cooling. It is defined as the number of degrees (in degree Celsius C) to be cooled above a given threshold.",
                        description_mon =  None)
    
    # remove chunk files
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'CDD*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir}")
    else:
        print(f"Directory {temp_dir} does not exist.")

    #### heating degree days (HDD) ####
    # thr = 18.3
    # tmean_file = f"{fpath_CI}/Preliminary_vars/Tmean/Tmean_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder


    years_chunks = []
    chunk_size  = 5  # Define the chunk size

    current_start = years[0]
    while current_start <= end_base_year:
        current_end = min(current_start + chunk_size - 1, end_base_year)
        years_chunks.append((current_start, current_end))
        current_start = current_end + 1

    print(years_chunks)
   
    # Create temp dir for intermediate chunk outputs # remove previous files
    temp_dir = f"{fpath_CI}/tmp"
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'HDD*.nc'))
        for f in files:
            os.remove(f) 
    

    # Create temp directory for intermediate files

    try:
        os.makedirs(temp_dir, exist_ok=True)
        # ...existing code...
    except:
        print('folder exists')

    chunk_files = []
    for start_year, end_year in years_chunks:
        # Build output file for this chunk
        chunk_output = os.path.join(temp_dir, f"HDD_monthlycount_{start_year}_{end_year}.nc")
        try:
            os.remove(chunk_output)
        except FileNotFoundError:
            print(f"Chunk output file {chunk_output} does not exist, continuing...")
        chunk_files.append(chunk_output)
        expr = f"HDD=({thr}-{tmean_varnm})>0 ? ({thr}-{tmean_varnm}) : 0"


        cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [  # Monthly sum operation
            f'-setattribute,HDD@long_name=Monthly heating degree days w/ threshold temperature {thr}C,HDD@units=days/month',
            f'-setattribute,Description=HDD quantifies the energy requirements for residential heating. Defined as the number of degrees (in degree Celsius C) to be heated below a given threshold.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value
            f'-expr,{expr}',
            # f"-expr,HDD=max({thr}-{tmean_varnm},0)", # Expression calculation
            f'-selyear,{start_year}/{end_year}',
            tmean_file, # Input file
            chunk_output
            ]
        
        print("Running CDO command for chunk:", " ".join(cdo_command))
        subprocess.run(cdo_command, check=True)

    # Now merge chunk outputs into final output file
    final_output = os.path.join(fpath_CI, f"Monthly_Vars/HDD_monthlycount.nc")
    try:
        os.remove(final_output)
    except FileNotFoundError:
        print(f"Final output file {final_output} does not exist, continuing...")
    merge_command = ['cdo', 'mergetime'] + chunk_files + [final_output]
    print("Merging chunk files into final output:", " ".join(merge_command))
    subprocess.run(merge_command, check=True)
    print(f"Final merged output for threshold {thr} saved to: {final_output}")
    
    
    input_file = f'{fpath_CI}/Monthly_Vars/HDD_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/HDD_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/HDD_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'HDD', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'days/season', # units are none if it is a climate index
                        unit_ann = 'days/year',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Seasonal heating degree days w/ threshold temperature {thr}C',
                        var_long_name_ann = f'Annual heating degree days w/ threshold temperature {thr}C',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly heating degree days (HDD). HDD quantifies the energy requirements for residential heating. Defined as the number of degrees (in degree Celsius C) to be heated below a given threshold.",
                        description_seas = f"Seasonal average of monthly heating degree days (HDD). HDD quantifies the energy requirements for residential heating. Defined as the number of degrees (in degree Celsius C) to be heated below a given threshold.",
                        description_mon =  None)
    # remove chunk files
    if os.path.exists(temp_dir):
        files = glob.glob(os.path.join(temp_dir, f'HDD*.nc'))
        for f in files:
            os.remove(f)  # remove the first file
        # os.rmdir(temp_dir)
        print(f"Removed all contents of {temp_dir}")
    else:
        print(f"Directory {temp_dir} does not exist.")

def process_pet(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    ## potential evapotranspiration (PET) ####
    input_file = f"{fpath_CI}/Preliminary_vars/Tmean/Tmean_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc" 
    
    # using entire period otherwise PET will be calculated for reference period only
    output_file = f"{fpath_CI}/Preliminary_vars/pet_tmp"
    # this is used for SPEI and SPI
    ds = xr.open_dataset(input_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()
    print(os.path.exists(input_file))
    from pathlib import Path

    # cli_tool = str(Path("/ccs/home/sv_hpc/.conda/envs/index_env/bin/process_climate_indices").expanduser())
    # then use this
    # alternativey, this can be run on terminal:
    # process_climate_indices --index pet --periodicity monthly --netcdf_temp GCM/BCC-CSM2-MR_ssp585_r1i1p1f1/Preliminary_vars/Tmean/Tmean_monthlyavg_wUn
#itnDimreorder_1980_2023.nc --var_name_temp tmean_avg --output_file_base GCM/BCC-CSM2-MR_ssp585_r1i1p1f1/Preliminary_vars/pet_tmp --multiprocessing all_but_one
    # command = [
    #    cli_tool,
    #     "--index", "pet",
    #     "--periodicity", "monthly",
    #     "--netcdf_temp", input_file,
    #     "--var_name_temp", "tmean_avg",
    #     "--output_file_base", output_file,
    #     "--multiprocessing", "all_but_one"
    # ]
    # the above command is run at process_climate_indices.py
    # result = subprocess.run(command, capture_output=True, text=True)
    # print("Return code:", result.returncode)
    # print("STDOUT:", result.stdout)
    # print("STDERR:", result.stderr)
    # the above process needs PET in lat, lon, time -- but we need in time, lat lon
    final_file = f'{fpath_CI}/Preliminary_vars/pet_tmp_pet_thornthwaite.nc'
    pet_tmp_out = f'{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp.nc'
    try:
        os.remove(pet_tmp_out)
    except:
        print('file not found')

    # Get all files matching *.tmp
    tmp_files = glob.glob('*.tmp')

    if not tmp_files:
        print("No .tmp files found.")
    else:
        for file in tmp_files:
            try:
                os.remove(file)
                print(f"Deleted: {file}")
            except Exception as e:
                print(f"Failed to delete {file}: {e}")

    cmd = ['ncpdq', '-a', '-time,lat,lon',  final_file, pet_tmp_out]
    # Run the command
    try:
        subprocess.run(cmd, check=True)
        print("ncpdq command executed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Command failed with return code {e.returncode}")
    except FileNotFoundError:
        print("ncpdq not found. Make sure NCO is installed and in your PATH.")

    cdo_command = ['cdo', '-L',
                'setmissval,-9999',
                    '-setmissval,nan',
                    f'{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp.nc',
                    f'{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp1.nc']
    subprocess.run(cdo_command)

    # adding attributes
    cdo_command = ['cdo', '-O','--no_history'] + general_metainfo_NRP + [  # Monthly sum operation
            f'-setattribute,pet_thornthwaite@long_name=Monthly potential evapotranspiration,pet_thornthwaite@units=mm/month',
            f'-setattribute,Description=PET is the amount of water that would evaporate and transpire from a surface if there was enough water available. Estimated using Thornthwaite equation.',
            f"{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp1.nc", # Input file
            # f"{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp.nc", # Input file
            f'{fpath_CI}/Monthly_Vars/PET_thornthwaite_monthly_avg.nc'#Monthly_wUnitnDimreorder_pet_thornthwaite.nc' # Output file
        ]
    subprocess.run(cdo_command, capture_output=True, text=True)
    # removing temporary files
    try: 
        os.remove(f"{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp.nc")
    except:
        print('files do not exist')

    try: 
        os.remove(f"{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp1.nc")
    except:
        print('files do not exist')


    
    input_file = f'{fpath_CI}/Monthly_Vars/PET_thornthwaite_monthly_avg.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/PET_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/PET_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'pet_thornthwaite', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'mm/season', # units are none if it is a climate index
                        unit_ann = 'mm/year',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Seasonal potential evapotranspitation',
                        var_long_name_ann = f'Annual potential evapotranspitation',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly potential evapotranspitation (PET). PET is the amount of water that would evaporate and transpire from a surface if there was enough water available. Estimated using Thornthwaite equation.",
                        description_seas = f"Seasonal average of monthly potential evapotranspitation (PET). PET is the amount of water that would evaporate and transpire from a surface if there was enough water available. Estimated using Thornthwaite equation.",
                        description_mon =  None)
    
def process_cmi(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    #### Climate moisture index (CMI) ####
    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # extracting ppt variable name
    ds = xr.open_dataset(ppt_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()
    #cdo -expr,"CMI=((P<PET)*((P/PET)-1)) + ((P>=PET)*(1-(PET/P)))" -merge P_file.nc PET_file.nc output_CMI.nc
    input_P = f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_{years[0]}_{end_base_year}.nc'
    input_PET = f'{fpath_CI}/Monthly_Vars/PET_thornthwaite_monthly_avg.nc'
    output_file = f'{fpath_CI}/Monthly_Vars/CMI_monthlyavg.nc'
    try:
        os.remove(output_file)
    except FileNotFoundError:
        print(f"Output file {output_file} does not exist, continuing...")
    # Assume the variable of interest is 'precip'. You can change 'precip' to your actual variable name.
    cdo_command = ['cdo', '--no_history']+general_metainfo_NRP + [ #'monmean',  # Monthly sum operation
            f'-setattribute,CMI@long_name=Monthly climate moisture index,CMI@units=days/month',
            f'-setattribute,Description=The CMI illustrates the relationship between plant water demand and available precipitation. The CMI indicator ranges from -1 to +1 with wet climates showing positive CMI and dry climates negative CMI.',
        f"-expr,CMI=(({ppt_varnm}<pet_thornthwaite)*(({ppt_varnm}/pet_thornthwaite)-1)) + (({ppt_varnm}>=pet_thornthwaite)*(1-(pet_thornthwaite/{ppt_varnm})))", # Expression calculation
        '-merge', input_P, input_PET,  # Input file
            output_file # Output file
        ]

    # Calculate monthly average
    subprocess.run(cdo_command, check=True)


    input_file = f'{fpath_CI}/Monthly_Vars/CMI_monthlyavg.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/CMI_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/CMI_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'CMI', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'days/season', # units are none if it is a climate index
                        unit_ann = 'days/year',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Seasonal climate moisture index',
                        var_long_name_ann = f'Annual climate moisture index',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly climate moisture index (CMI). The CMI illustrates the relationship between plant water demand and available precipitation. The CMI indicator ranges from -1 to +1 with wet climates showing positive CMI and dry climates negative CMI.",
                        description_seas = f"Seasonal average of monthly climate moisture index (CMI). The CMI illustrates the relationship between plant water demand and available precipitation. The CMI indicator ranges from -1 to +1 with wet climates showing positive CMI and dry climates negative CMI.",
                        description_mon =  None)

def process_prcp_index(product, model_folder_path, fpath_CI,
                            end_base_year =2023,
                            years = range(1980, 2024), 
                            model_folder = 0,
                            ipcc_start_date = "1995-01-01",
                            ipcc_end_date = "2014-12-31",
                            ipcc_period_nm = '1995_2014',
                            ipcc_period_yr = slice('1995','2014'),
                            ipcc_period_nm_meta = '1995-2014'):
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

    #################### Precipitation indices ####################
    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # extracting ppt variable name
    ds = xr.open_dataset(ppt_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()
    ###### Wet days ######
    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder

    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [  # Monthly sum operation
            f'-setattribute,WD@long_name=Monthly wet days,WD@units=days/month',
            f'-setattribute,Description=Days in a month when precipitation is greater than 1 mm.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value
            f"-expr,WD=({ppt_varnm}>1)", # Expression calculation
            ppt_file,  # Input file
            f'{fpath_CI}/Monthly_Vars/Wet_days_monthlycount.nc' # Output file

    ]
    subprocess.run(cdo_command, check=True)


    input_file = f'{fpath_CI}/Monthly_Vars/Wet_days_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/Wet_days_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/Wet_days_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'WD', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'days/season', # units are none if it is a climate index
                        unit_ann = 'days/year',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Seasonal wet days',
                        var_long_name_ann = f'Annual wet days',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly wet days (WD). Days in a month when precipitation is greater than 1 mm.",
                        description_seas = f"Seasonal average of monthly wet days (WD). Days in a month when precipitation is greater than 1 mm.",
                        description_mon =  None)

    # precipitation from extremes
    percentile = 90
    cdo_command = [
        'cdo', '-O', 'monsum',       # Monthly sum operation
        '-gtc,0',                    # Greater than comparison with 0
        '-abs',                      # Absolute value
        '-gt', # ppt > ppt_90th_ref
        ppt_file,           # Greater-than operation with percentile file
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_{percentile}thpctl_{ipcc_period_nm}.nc',  # Percentile file
        f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount_tmp.nc'      # Final output file
    ]
    subprocess.run(cdo_command, check=True)

    cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [  # Monthly sum operation
            f'-setattribute,PPTE@long_name=Days in a month with extreme precipitation,PPTE@units=days/month',
            f'-setattribute,Description=Days in a month when precipitation is greater than 90th percentile of precipitation which is estimated using reference period {ipcc_period_nm_meta}.', 
            f'-chname,{ppt_varnm},PPTE',  # Rename tmax to Hot_days
        f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount_tmp.nc',                   # Input: intermediate output file
        f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount.nc'                   # Output: final file with renamed variable
    ]
    subprocess.run(cdo_command_2, check=True)

    os.remove(f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount_tmp.nc')

    input_file = f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/PPTextremes_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/PPTextremes_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'PPTE', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'days/season', # units are none if it is a climate index
                        unit_ann = 'days/year',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Days in a season with extreme precipitation',
                        var_long_name_ann = f'Days in a year with extreme precipitation',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly precipitation from extremes (PPTE). Here monthly PPTE is days in a month when precipitation is greater than 90th percentile of precipitation which is estimated using reference period {ipcc_period_nm_meta}.",
                        description_seas = f"Seasonal average of monthly precipitation from extremes (PPTE). Here monthly PPTE is days in a month when precipitation is greater than 90th percentile of precipitation which is estimated using reference period {ipcc_period_nm_meta}.",
                        description_mon =  None)

    ##### Precipitation from extremes amount 

    # Step 1: Perform the -gt operation (Create Binary Mask)
    cdo_command1 = [
        'cdo', '-O', '-gt',
        ppt_file,  # Input PPT file
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_{percentile}thpctl_{ipcc_period_nm}.nc',  # Threshold file
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold_mask.nc'  # Output binary mask file
    ]
    subprocess.run(cdo_command1, check=True)

    # Step 2: Multiply Mask by Original PPT Data
    cdo_command2 = [
        'cdo', '-O', '-mul',
        ppt_file,  # Original PPT values
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold_mask.nc',  # Binary Mask
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold.nc'  # Result with actual PPT values
    ]
    subprocess.run(cdo_command2, check=True)

    # Step 3: Perform the -monsum operation (Sum Actual PPT Values)
    cdo_command3 = [
        'cdo', '-O', '-monsum',
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold.nc',
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold_monsum.nc'
    ]
    subprocess.run(cdo_command3, check=True)

    # Step 4: Perform the final -div operation
    cdo_command4 = [
        'cdo', '-O', '-div',
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold_monsum.nc',
        f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlytotal.nc',
        f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio_tmp.nc'
    ]
    subprocess.run(cdo_command4, check=True)

    ## step 5: adding attributes
    cdo_command5 = ['cdo', '--no_history'] + general_metainfo_NRP + [
            f'-setattribute,PPTE_r@long_name=Monthly precipitation from extremes ratio,PPTE_r@units=None',
            f'-setattribute,Description=Ratio of precipitation on days in a month when daily precipitation exceeds the 90th percentile of precipitation to the total monthly precipitation. The percentile is based on the period of {ipcc_period_nm_meta}. Mathematically sum(daily precipitation [daily precipitation > 90th_percentile of ppt])/total monthly precipitation.', 
            f'-chname,{ppt_varnm},PPTE_r',  # Rename tmax to Hot_days
            f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio_tmp.nc',
            f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio.nc'
    ]
    subprocess.run(cdo_command5, check=True)

    # Define the file paths
    file1 = f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold.nc'
    file2 = f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold_monsum.nc'
    file3 = f'{fpath_CI}/Preliminary_vars/ppt/PPT_above_threshold_mask.nc'
    file4 = f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio_tmp.nc'

    # Remove the files
    for file in [file1, file2, file3, file4]:
        if os.path.exists(file):
            os.remove(file)
            print(f"Removed: {file}")
        else:
            print(f"File not found: {file}")

    
    input_file = f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/PPTfromextremes_season_avg.nc'
    out_ann_path = f'{fpath_CI}/Annual_Vars/PPTfromextremes_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'PPTE_r', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'None', # units are none if it is a climate index
                        unit_ann = 'None',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Seasonal precipitation from extremes ratio',
                        var_long_name_ann = f'Annual precipitation from extremes ratio',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly precipitation from extremes ratio (PPTE_r). At a monthly scale PPTE_r is equal to the raito of the sum of precipitation amount when daily precipitation exceeds the 90th percentile of precipitation to the total monthly precipitation. The percentile is based on the period of {ipcc_period_nm_meta}. Mathematically sum(daily precipitation [daily precipitation > 90th_percentile of ppt])/total monthly precipitation.",
                        description_seas = f"Seasonal average of monthly precipitation from extremes ratio (PPTE_r). At a monthly scale PPTE_r is equal to the raito of the sum of precipitation amount when daily precipitation exceeds the 90th percentile of precipitation to the total monthly precipitation. The percentile is based on the period of {ipcc_period_nm_meta}. Mathematically sum(daily precipitation [daily precipitation > 90th_percentile of ppt])/total monthly precipitation.",
                        description_mon =  None)
    ##### Consecutive dry days (CDD) ####
    #### Monthly
    folder_path = f'{fpath_CI}/Output/temp_files'

    try:
        os.mkdir(folder_path)
        print('Folder created successfully.')
    except FileExistsError:
        print('Folder already exists.')
    except Exception as e:
        print(f'Unexpected error: {e}')
    # Input and output file paths
    rrfile = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    ofile =  f'{fpath_CI}/Monthly_Vars/ConsecDD_monthlycount_tmp.nc' 

    try:
        os.makedirs(f'{fpath_CI}/Output/temp_files/', exist_ok=True)
        print('folder exist')
    except:
        print('error')
    # Split the input file into yearly files
    split_command = f"cdo splityearmon {rrfile} {fpath_CI}/Output/temp_files/temp_year"
    subprocess.call(split_command, shell=True)

    yearly_files = [f for f in os.listdir(f"{fpath_CI}/Output/temp_files") if f.startswith("temp_year")]

    # Apply eca_cdd to each month file
    for year_file in yearly_files:
        year_output = f'{fpath_CI}/Output/temp_files/temp_cdd_{year_file}'
        cdd_command = f"cdo eca_cdd {fpath_CI}/Output/temp_files/{year_file} {year_output}"
        subprocess.call(cdd_command, shell=True)

    # Merge the yearly CDD files
    merge_command = f"cdo mergetime {fpath_CI}/Output/temp_files/temp_cdd_* {ofile}"
    subprocess.call(merge_command, shell=True)

    # adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                f'-setattribute,Description=Largest number of consecutive days where precipitation is less than 1 mm is counted. Additional output variable includes the number of dry periods of more than 5 days.', 
                ofile,
                f'{fpath_CI}/Monthly_Vars/ConsecDD_monthlycount.nc' 
    ]
    subprocess.run(cdo_command)

    os.remove(ofile)

    folder = f"{fpath_CI}/Output/temp_files/"

    # Patterns matching your files:
    patterns = ["temp_year*", "temp_cdd_temp_*", "temp_cdd_*"]

    files_to_remove = []
    for pattern in patterns:
        files_to_remove.extend(glob.glob(os.path.join(folder, pattern)))

    for file_path in files_to_remove:
        try:
            os.remove(file_path)
            #print(f"Removed {file_path}")
        except Exception as e:
            print(f"Error removing {file_path}: {e}")


    #### annual CDD
    # Input and output file paths
    rrfile = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    ofile =  f'{fpath_CI}/Annual_Vars/ConsecDD_ann_avg_tmp.nc' 

    try:
        os.makedirs(f'{fpath_CI}/Output/temp_files/', exist_ok=True)
        print('folder exist')
    except:
        print('error')
    # Split the input file into yearly files
    split_command = f"cdo splityear {rrfile} {fpath_CI}/Output/temp_files/temp_year"
    subprocess.call(split_command, shell=True)

    yearly_files = [f for f in os.listdir(f"{fpath_CI}/Output/temp_files") if f.startswith("temp_year")]

    # Apply eca_cdd to each month file
    for year_file in yearly_files:
        year_output = f"{fpath_CI}/Output/temp_files/temp_cdd_{year_file}"
        cdd_command = f"cdo eca_cdd {fpath_CI}/Output/temp_files/{year_file} {year_output}"
        subprocess.call(cdd_command, shell=True)


    # Merge the yearly CDD files
    merge_command = f"cdo mergetime {fpath_CI}/Output/temp_files/temp_cdd_* {ofile}"
    subprocess.call(merge_command, shell=True)

    ## adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                f'-setattribute,Description=Largest number of consecutive days where precipitation is less than 1 mm is counted. Additional output variable includes the number of dry periods of more than 5 days.', 
                ofile,
                f'{fpath_CI}/Annual_Vars/ConsecDD_ann_avg.nc' 
    ]
    subprocess.run(cdo_command)

    # Clean up temporary files
    cleanup_command = f"rm {fpath_CI}/Output/temp_files/temp_year* {fpath_CI}/Output/temp_files/temp_cdd_*"
    subprocess.call(cleanup_command, shell=True)

    os.remove(ofile)

    ## Seasonal CDD
 

    # Input and output file paths
    rrfile = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    ofile = f'{fpath_CI}/Seasonal_Vars/ConsecDD_seasonalcount_tmp.nc'

    seasons = ['DJF', 'MAM', 'JJA', 'SON']
    season_months = {'DJF': [12, 1, 2], 'MAM': [3, 4, 5], 'JJA': [6, 7, 8], 'SON': [9, 10, 11]}

    try:
        cleanup_command = f"rm {fpath_CI}/Output/temp_files/*.nc"
        subprocess.call(cleanup_command, shell=True)
        os.makedirs(f'{fpath_CI}/Output/temp_files/', exist_ok=True)
        print('Temporary folder created or already exists')
    except Exception as e:
        print(f'Error creating temporary folder: {e}')

    # Generate new yearly files
    split_command = f"cdo splityear {rrfile} {fpath_CI}/Output/temp_files/temp_year"
    subprocess.call(split_command, shell=True)

    yearly_files = sorted([f for f in os.listdir(f"{fpath_CI}/Output/temp_files") if f.startswith("temp_year")])

    for year_file in yearly_files:
        year = year_file.split("_")[-1].split(".")[0]
        
        # Split each year file into monthly files
        split_month_command = f"cdo splitmon {fpath_CI}/Output/temp_files/{year_file} {fpath_CI}/Output/temp_files/temp_month_{year}"
        subprocess.call(split_month_command, shell=True)
        
        for season in seasons:
            # Select and merge months for each season
            season_files = [f"{fpath_CI}/Output/temp_files/temp_month_{year}{month:02d}.nc" for month in season_months[season]]
            season_merged = f"{fpath_CI}/Output/temp_files/temp_season_{season}_{year}.nc"
            merge_command = f"cdo mergetime {' '.join(season_files)} {season_merged}"
            subprocess.call(merge_command, shell=True)

            # Apply eca_cdd to the seasonal file
            season_output = f"{fpath_CI}/Output/temp_files/temp_cdd_{season}_{year}.nc"
            cdd_command = f"cdo eca_cdd {season_merged} {season_output}"
            subprocess.call(cdd_command, shell=True)

        #print(f"Processed year {year}")

        # Clean up temporary monthly and seasonal files for this year
        cleanup_command = f"rm {fpath_CI}/Output/temp_files/temp_month_{year}*.nc {fpath_CI}/Output/temp_files/temp_season_*_{year}.nc"
        subprocess.call(cleanup_command, shell=True)

        # Merge all seasonal CDD files
        merge_command = f"cdo mergetime {fpath_CI}/Output/temp_files/temp_cdd_* {ofile}"
        subprocess.call(merge_command, shell=True)


    ## adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                f'-setattribute,Description=Largest number of consecutive days where precipitation is less than 1 mm is counted. Additional output variable includes the number of dry periods of more than 5 days.', 
                ofile,
                f'{fpath_CI}/Seasonal_Vars/ConsecDD_seasonalcount.nc' 
    ]
    subprocess.run(cdo_command)

    # Clean up temporary files
    cleanup_command = f"rm {fpath_CI}/Output/temp_files/temp_year*.nc {fpath_CI}/Output/temp_files/temp_cdd_*.nc"
    subprocess.call(cleanup_command, shell=True)

    print("Seasonal CDD calculation completed and merged")

    # remove temporary file
    os.remove(ofile)

    ############## Consecutive wet days (CWD) ##############
    ### Monthly
    # Input and output file paths
    rrfile = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    ofile =  f'{fpath_CI}/Monthly_Vars/ConsecWD_monthlycount_tmp.nc' 

    cleanup_command = f"rm {fpath_CI}/Output/temp_files/*"# Output/temp_files/*"
    subprocess.call(cleanup_command, shell=True)



    cleanup_command = f"rm {ofile}"
    subprocess.call(cleanup_command, shell=True)
    # Split the input file into yearly files
    split_command = f"cdo splityearmon {rrfile} {fpath_CI}/Output/temp_files/temp_year"
    subprocess.call(split_command, shell=True)

    yearly_files = [f for f in os.listdir(f"{fpath_CI}/Output/temp_files") if f.startswith("temp_year")]

    # Apply eca_cdd to each month file
    for year_file in yearly_files:
        year_output = f"{fpath_CI}/Output/temp_files/temp_cwd_{year_file}"
        cdd_command = f"cdo eca_cwd {fpath_CI}/Output/temp_files/{year_file} {year_output}"
        subprocess.call(cdd_command, shell=True)

    # Merge the yearly CDD files
    merge_command = f"cdo mergetime {fpath_CI}/Output/temp_files/temp_cwd_* {ofile}"
    subprocess.call(merge_command, shell=True)

    ## adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                f'-setattribute,Description=Largest number of consecutive days where precipitation is greater than 1 mm is counted. Additional output variable includes the number of wet periods of more than 5 days.', 
                ofile,
                f'{fpath_CI}/Monthly_Vars/ConsecWD_monthlycount.nc' 
    ]
    subprocess.run(cdo_command)

    os.remove(ofile)

    # Clean up temporary files
    cleanup_command = f"rm {fpath_CI}/Output/temp_files/*.nc"
    subprocess.call(cleanup_command, shell=True)


    ###### Annual CWD
    # Input and output file paths
    rrfile = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    ofile =  f'{fpath_CI}/Annual_Vars/ConsecWD_ann_avg_tmp.nc' 

    cleanup_command = f"rm {fpath_CI}/Output/temp_files/temp_*.nc"# Output/temp_files/*"
    subprocess.call(cleanup_command, shell=True)
    # Split the input file into yearly files
    split_command = f"cdo splityear {rrfile} {fpath_CI}/Output/temp_files/temp_year"
    subprocess.call(split_command, shell=True)

    yearly_files = [f for f in os.listdir(f"{fpath_CI}/Output/temp_files") if f.startswith("temp_year")]

    # Apply eca_cdd to each month file
    for year_file in yearly_files:
        year_output = f"{fpath_CI}/Output/temp_files/temp_cwd_{year_file}"
        cdd_command = f"cdo eca_cwd {fpath_CI}/Output/temp_files/{year_file} {year_output}"
        subprocess.call(cdd_command, shell=True)

    # Merge the yearly CDD files
    merge_command = f"cdo mergetime {fpath_CI}/Output/temp_files/temp_cwd_* {ofile}"
    subprocess.call(merge_command, shell=True)

    ## adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                f'-setattribute,Description=Largest number of consecutive days where precipitation is greater than 1 mm is counted. Additional output variable includes the number of wet periods of more than 5 days.', 
                ofile,
                f'{fpath_CI}/Annual_Vars/ConsecWD_ann_avg.nc' 
    ]
    subprocess.run(cdo_command)
    # Clean up temporary files
    cleanup_command = "rm Output/temp_files/*.nc"
    subprocess.call(cleanup_command, shell=True)

    os.remove(ofile)

    ## Seasonal CWD
    # Input and output file paths
    rrfile = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc" 
    ofile = f'{fpath_CI}/Seasonal_Vars/ConsecWD_seasonalcount_tmp.nc'

    seasons = ['DJF', 'MAM', 'JJA', 'SON']
    season_months = {'DJF': [12, 1, 2], 'MAM': [3, 4, 5], 'JJA': [6, 7, 8], 'SON': [9, 10, 11]}

    try:
        cleanup_command = f"rm {fpath_CI}/Output/temp_files/temp_*.nc Output/temp_files/*"
        subprocess.call(cleanup_command, shell=True)
        # os.makedirs('Output/temp_files/', exist_ok=True)
        # print('Temporary folder created or already exists')
    except Exception as e:
        print(f'Error creating temporary folder: {e}')

    # Generate new yearly files
    split_command = f"cdo splityear {rrfile} {fpath_CI}/Output/temp_files/temp_year"
    subprocess.call(split_command, shell=True)

    yearly_files = sorted([f for f in os.listdir(f"{fpath_CI}/Output/temp_files") if f.startswith("temp_year")])

    for year_file in yearly_files:
        year = year_file.split("_")[-1].split(".")[0]
        
        # Split each year file into monthly files
        split_month_command = f"cdo splitmon {fpath_CI}/Output/temp_files/{year_file} {fpath_CI}/Output/temp_files/temp_month_{year}"
        subprocess.call(split_month_command, shell=True)
        
        for season in seasons:
            # Select and merge months for each season
            season_files = [f"{fpath_CI}/Output/temp_files/temp_month_{year}{month:02d}.nc" for month in season_months[season]]
            season_merged = f"{fpath_CI}/Output/temp_files/temp_season_{season}_{year}.nc"
            merge_command = f"cdo mergetime {' '.join(season_files)} {season_merged}"
            subprocess.call(merge_command, shell=True)

            # Apply eca_cdd to the seasonal file
            season_output = f"{fpath_CI}/Output/temp_files/temp_cwd_{season}_{year}.nc"
            cdd_command = f"cdo eca_cwd {season_merged} {season_output}"
            subprocess.call(cdd_command, shell=True)

        #print(f"Processed year {year}")

        # Clean up temporary monthly and seasonal files for this year
        cleanup_command = f"rm {fpath_CI}/Output/temp_files/temp_month_{year}*.nc {fpath_CI}/Output/temp_files/temp_season_*_{year}.nc"
        subprocess.call(cleanup_command, shell=True)

    # Merge all seasonal CDD files
    merge_command = f"cdo mergetime {fpath_CI}/Output/temp_files/temp_cwd_* {ofile}"
    subprocess.call(merge_command, shell=True)

    ## adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                f'-setattribute,Description=Largest number of consecutive days where precipitation is greater than 1 mm is counted. Additional output variable includes the number of wet periods of more than 5 days.', 
                ofile,
                f'{fpath_CI}/Seasonal_Vars/ConsecWD_seasonalcount.nc' 
    ]
    subprocess.run(cdo_command)

    # Clean up temporary files
    cleanup_command = f"rm {fpath_CI}/Output/temp_files/temp_*.nc Output/temp_files/temp_cwd_*.nc"
    subprocess.call(cleanup_command, shell=True)
    # Clean up temporary files
    cleanup_command1 = f"rm {ofile}"
    subprocess.call(cleanup_command, shell=True)

    print("Seasonal CWD calculation completed and merged")


    ##### Max precipitation #####
    ## Monthly
    input_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc" 
    output_file = f"{fpath_CI}/Monthly_Vars/Max_precipitation_monthly.nc"

    # cdo_command = f"cdo --no_history monmax {input_file} {output_file}"
    cdo_command = ['cdo', '--no_history', 'monmax'] + general_metainfo_NRP + [
                    f'-setattribute,max_ppt@long_name=Monthly maximum precipitation,max_ppt@units=mm/month,frequency=mon',
                    f'-setattribute,Description=Maximum daily precipitation in a month.',
                    f'-chname,{ppt_varnm},max_ppt',  # Rename variable from old_var_name to new_var_name
                    input_file,
                    output_file]
    subprocess.run(cdo_command)

    # ### annual max
    input_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc" 
    # Calculate maximum in a year
    output_file=f"{fpath_CI}/Annual_Vars/Max_precipitation_annual_tmp.nc"
    yearly_max = cdo.yearmax(input=input_file, output=output_file)
    # cdo_yearly_max = ['cdo', '--no_history', 'yearmax', #+ general_metainfo_NRP + [
    #                  input_file,
    #                  output_file]
    # subprocess.run(cdo_yearly_max)

    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                    f'-setattribute,max_ppt@long_name=Annual maximum precipitation,max_ppt@units=mm/year,frequency=year',
                    f'-setattribute,Description=Maximum daily precipitation in a year.',
                    f'-chname,{ppt_varnm},max_ppt',
                    output_file,
                    f"{fpath_CI}/Annual_Vars/Max_precipitation_annual.nc"
    ]
    subprocess.run(cdo_command)
    os.remove(output_file)
    # Calculate maximum in a season
    output_file = f"{fpath_CI}/Seasonal_Vars/Max_precipitation_seasonal_tmp.nc"
    seasonal_max = cdo.seasmax(input=input_file, output=output_file)

    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                    f'-setattribute,max_ppt@long_name=Season maximum precipitation,max_ppt@units=mm/season,frequency=season',
                    f'-setattribute,Description=Maximum daily precipitation in a season.',
                    f'-chname,{ppt_varnm},max_ppt',  # Rename variable from old_var_name to new_var_name
                    output_file,
                    f"{fpath_CI}/Seasonal_Vars/Max_precipitation_seasonal.nc"
    ]
    subprocess.run(cdo_command)
    os.remove(output_file)

    ### Days with at least 25 mm precipitation
    # Set the precipitation threshold (25 mm)
    threshold = 25

    # Create a mask for days with precipitation >= 25 mm
    mask = cdo.gec(f"{threshold}", input=input_file, output=f"{fpath_CI}/Monthly_Vars/precip_mask.nc")

    # Calculate monthly count
    output_file = f"{fpath_CI}/Monthly_Vars/PPT_gt25mm_monthlycount_tmp.nc"

    monthly_count = cdo.monsum(input=mask, output=output_file)

    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                    f'-setattribute,ppt_gt25mm@long_name=Precipitation greater than 25 mm,ppt_gt25mm@units=days/month,frequency=mon',
                    f'-setattribute,Description=Number of days in a month with daily precipitation greater than 25 mm.',
                    f'-chname,{ppt_varnm},ppt_gt25mm',  # Rename variable from old_var_name to new_var_name
                    output_file,
                    f"{fpath_CI}/Monthly_Vars/PPT_gt25mm_monthlycount.nc"
    ]
    subprocess.run(cdo_command)
    os.remove(output_file)


    # Calculate yearly count
    output_file = f"{fpath_CI}/Annual_Vars/PPT_gt25mm_annualcount_tmp.nc"
    yearly_count = cdo.yearsum(input=mask, output=output_file)

    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                    f'-setattribute,ppt_gt25mm@long_name=Precipitation greater than 25 mm,ppt_gt25mm@units=days/year,frequency=year',
                    f'-setattribute,Description=Number of days in a year with daily precipitation greater than 25 mm.',
                    f'-chname,{ppt_varnm},ppt_gt25mm',  # Rename variable from old_var_name to new_var_name
                    output_file,
                    f"{fpath_CI}/Annual_Vars/PPT_gt25mm_annualcount.nc"
    ]
    subprocess.run(cdo_command)
    os.remove(output_file)

    # Calculate seasonal count
    output_file = f"{fpath_CI}/Seasonal_Vars/PPT_gt25mm_seasonalcount_tmp.nc"
    seasonal_count = cdo.seassum(input=mask, output=output_file)
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                    f'-setattribute,ppt_gt25mm@long_name=Precipitation greater than 25 mm,ppt_gt25mm@units=days/season,frequency=season',
                    f'-setattribute,Description=Number of days in a season with daily precipitation greater than 25 mm.',
                    f'-chname,{ppt_varnm},ppt_gt25mm',  # Rename variable from old_var_name to new_var_name
                    output_file,
                    f"{fpath_CI}/Seasonal_Vars/PPT_gt25mm_seasonalcount.nc"
    ]
    subprocess.run(cdo_command)
    os.remove(output_file)
    os.remove(f"{fpath_CI}/Monthly_Vars/precip_mask.nc")

    ## Driest and wettest month

    # Input file path (monthly total precipitation)
    input_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_monthlytotal.nc"
    df_ms = xr.open_dataset(input_file)
    # Output directory
    output_dir = f"{fpath_CI}/Annual_Vars/"
    output_dir_tmp = f'{fpath_CI}/Output/temp_files/'

    try: 
        # Clean up temporary files
        cleanup_command = f"rm {output_dir_tmp}*  "
        subprocess.call(cleanup_command, shell=True)
    except:
        print('folder is clean')

    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)

    start_year = int(cdo.showyear(input=input_file)[0][:4])
    end_year = int(cdo.showyear(input=input_file)[0][-4:])

    # Loop through 40 years
    for year in range(start_year, end_year + 1):
        #year = start_year
        y1_tmp = df_ms.sel(time = str(year))

        # Rank precipitation values (ascending: 1 = driest month, 12 = wettest month)
        ppt_rank = y1_tmp[ppt_varnm].rank(dim="time")
            
        # Identify the driest month (where ppt_rank is minimum)
        dry_month = ppt_rank.idxmin(dim="time").dt.month
        wet_month = ppt_rank.idxmax(dim="time").dt.month    

        # Add a time dimension and assign time coordinate
        dry_month = dry_month.expand_dims(dim="time").assign_coords(time=[pd.Timestamp(f"{year}-01-01")])
        wet_month = wet_month.expand_dims(dim="time").assign_coords(time=[pd.Timestamp(f"{year}-01-01")])

        # Define output file path
        output_file_dry = f"{output_dir_tmp}/dry_month_{year}.nc"
        output_file_wet = f"{output_dir_tmp}/wet_month_{year}.nc"

        # Save to NetCDF
        dry_month.to_netcdf(output_file_dry)
        wet_month.to_netcdf(output_file_wet)



    # List all saved NetCDF files
    dry_files = sorted(glob.glob(f"{output_dir_tmp}dry_month_*.nc"))
    wet_files = sorted(glob.glob(f"{output_dir_tmp}wet_month_*.nc"))

    # Open and merge along time
    dry_ds = xr.concat([xr.open_dataset(f) for f in dry_files], dim="time")
    wet_ds = xr.concat([xr.open_dataset(f) for f in wet_files], dim="time")

    # Define merged file paths
    merged_dry_file = f"{fpath_CI}/Annual_Vars/Driest_Months_ann_tmp.nc"
    # final file name
    merged_dry_file_f = f"{fpath_CI}/Annual_Vars/Driest_Months_ann.nc"

    merged_wet_file = f"{fpath_CI}/Annual_Vars/Wettest_Months_ann_tmp.nc"
    # final file name
    merged_wet_file_f = f"{fpath_CI}/Annual_Vars/Wettest_Months_ann.nc"

    # Save merged datasets
    dry_ds.to_netcdf(merged_dry_file)
    wet_ds.to_netcdf(merged_wet_file)

    # os.remove(merged_dry_file)
    # Clean up temporary files
    cleanup_command = f"rm {output_dir_tmp}dry_month_*.nc {output_dir_tmp}wet_month_*.nc  "
    subprocess.call(cleanup_command, shell=True)

    # adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                        f'-setattribute,ppt_mon_dry@long_name=Driest month,ppt_mon_dry@units=rank/year,frequency=year',
                    f'-setattribute,Description=Driest month in a year based on ranking of total monthly precipitation.',
                    f'-chname,month,ppt_mon_dry',  # Rename variable from old_var_name to new_var_name
                    merged_dry_file,
                    merged_dry_file_f
    ]
    subprocess.run(cdo_command)
    os.remove(merged_dry_file)


    # adding attributes
    cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
                        f'-setattribute,ppt_mon_wet@long_name=Wettest month,ppt_mon_wet@units=rank/year,frequency=year',
                    f'-setattribute,Description=Wettest month in a year based on ranking of total monthly precipitation.',
                    f'-chname,month,ppt_mon_wet',  # Rename variable from old_var_name to new_var_name
                    merged_wet_file,
                    merged_wet_file_f
    ]
    subprocess.run(cdo_command)
    os.remove(merged_wet_file)


def process_spei(product, model_folder_path, fpath_CI,
                            end_base_year =2023,
                            years = range(1980, 2024), 
                            model_folder = 0,
                            ipcc_start_date = "1995-01-01",
                            ipcc_end_date = "2014-12-31",
                            ipcc_period_nm = '1995_2014',
                            ipcc_period_yr = slice('1995','2014'),
                            ipcc_period_nm_meta = '1995-2014'):
    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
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

    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # extracting ppt variable name
    ds = xr.open_dataset(ppt_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()
    ###### SPEI
    # Define the output directory
    # Define the output directory
    input_P = f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'
    input_PET = f'{fpath_CI}/Preliminary_vars/pet_tmp_pet_thornthwaite.nc'

    out_dir = f"{fpath_CI}/Monthly_Vars/SPEI"
    c_start_yr = int(ipcc_period_yr.start)
    c_end_yr = int(ipcc_period_yr.stop)
    print(f"Start year: {c_start_yr}, End year: {c_end_yr}")

    # Ensure the output directory exists
    os.makedirs(out_dir, exist_ok=True)
    # mn = ['4', '1','3']
    # for m in mn:
    #     # Define the command and its arguments as a list
    #     command = [
    #         "process_climate_indices",
    #         "--index", "spei",
    #         "--periodicity", "monthly",
    #         "--netcdf_precip", input_P,
    #         "--var_name_precip", ppt_varnm,
    #         "--netcdf_pet", input_PET,
    #         "--var_name_pet", "pet_thornthwaite",
    #         "--output_file_base", os.path.join(out_dir, product),
    #         "--scales", f"{m}",#"1", "3", # 4 months is for Agriculture
    #         "--calibration_start_year", f"{c_start_yr}",
    #         "--calibration_end_year", f"{c_end_yr}",
    #         "--multiprocessing", "single"
    #     ]

        # Run the command
        # try:
        #     print(f'start: {m} months')
        #     result = subprocess.run(command, check=True, capture_output=True, text=True)
        #     print("Command executed successfully")
        #     print("Output:", result.stdout)
        # except subprocess.CalledProcessError as e:
        #     print("An error occurred while executing the command")
        #     print("Error output:", e.stderr)
    # Reshape the SPEI files
    mn = [#'01', 
          '03',
          #'04'
          ]
    dist_m = ['gamma','pearson']
    out_dir = f"{fpath_CI}/Monthly_Vars/SPEI"
    ## checking if the reshaped_vars folder exists
    try:
        os.makedirs(f'{fpath_CI}/Monthly_Vars/SPEI/reshaped_vars', exist_ok=True)
        #print("Directory 'folder/' is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")


    for m in mn:
        for d in dist_m:
            # df_spei = xr.open_dataset(f'{out_dir}/{product}_spei_{d}_{m}.nc', chunks={'time': 12})
            # # this is the shape of file: (621, 1405, 468), I want it to be converted to (468, 621, 1405)
            # # Reorder dimensions
            # df_spei[f'spei_{d}_{m}'] = df_spei[f'spei_{d}_{m}'].transpose('time', 'lat', 'lon')

            # # Save the reordered dataset
            # encoding = {
            #         f'spei_{d}_{m}': {'zlib': False, 'chunksizes': (12, 100, 100)}  # try smaller chunks
            #     }
            out_tmp_path = f'{fpath_CI}/Monthly_Vars/SPEI/reshaped_vars/{product}_spei_{d}_{m}_rshp_tmp.nc'
            
            # Save the reshaped dataset to a temporary file
            # df_spei.to_netcdf(out_tmp_path, encoding = encoding)#, encoding=encoding, engine='netcdf4')
           
            spei_file = f'{out_dir}/{product}_spei_{d}_{m}.nc'
            
            cmd = ['ncpdq', '-a', '-time,lat,lon',  spei_file, out_tmp_path]
            # Run the command
            try:
                subprocess.run(cmd, check=True)
                print("ncpdq command executed successfully.")
            except subprocess.CalledProcessError as e:
                print(f"Command failed with return code {e.returncode}")
            except FileNotFoundError:
                print("ncpdq not found. Make sure NCO is installed and in your PATH.")

            
            # adjusting nans and saving final file
            out_tmp1_path = f'{fpath_CI}/Monthly_Vars/SPEI/reshaped_vars/{product}_spei_{d}_{m}_rshp_tmp1.nc'
            cdo_command = ['cdo', '-L',
                'setmissval,-9999',
                    '-setmissval,nan',
                    out_tmp_path,
                    out_tmp1_path]
            subprocess.run(cdo_command)
            # this step is to add attributes
            out_final_path = f'{fpath_CI}/Monthly_Vars/SPEI/reshaped_vars/{product}_spei_{d}_{m}_rshp.nc'
            cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP +[  
                    f'-setattribute,Description=Standardized Precipitation Evapotranspiration Index is estimated using {d} distribution and {m}-month scale.',             
                    out_tmp1_path,
                    out_final_path]
            subprocess.run(cdo_command)

            os.remove(out_tmp_path)
            os.remove(out_tmp1_path)


def process_spi(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc"  # change this to your folder
    # extracting ppt variable name
    ds = xr.open_dataset(ppt_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()
    #### SPI #####
    # Define the output directory
    input_P = f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_wUnitnDimreorder_{years[0]}_{end_base_year}.nc'
    # output_file = f"{fpath_CI}/Preliminary_vars/Monthly"

    out_dir = f"{fpath_CI}/Monthly_Vars/SPI"

    # Ensure the output directory exists
    os.makedirs(out_dir, exist_ok=True)

    # mn = ['4','1','3']
    # for m in mn:
    #     # Define the command and its arguments as a list
    #     command = [
    #         "process_climate_indices",
    #         "--index", "spi",
    #         "--periodicity", "monthly",
    #         "--netcdf_precip", input_P,
    #         "--var_name_precip", ppt_varnm,
    #         "--output_file_base", os.path.join(out_dir, product),
    #         "--scales", f"{m}",#"1", "3",
    #         "--calibration_start_year", "19",
    #         "--calibration_end_year", "2014",
    #         "--multiprocessing", "single"
    #     ]

    #     # Run the command
    #     try:
    #         print(f'start: {m} months')
    #         # Execute the command
    #         # subprocess.run(command, check=True)
    #         result = subprocess.run(command, check=True, capture_output=True, text=True)
    #         print(f"Command executed successfully for {m} months")
    #         print("Output:", result.stdout)
    #     except subprocess.CalledProcessError as e:
    #         print("An error occurred while executing the command")
    #         print("Error output:", e.stderr)
    ### reshape the SPI files
    mn = [#'01',
          '03',
          #'04'
          ]
    dist_m = ['gamma','pearson']
    out_dir = f"{fpath_CI}/Monthly_Vars/SPI"
    ## checking if the reshaped_vars folder exists
    try:
        os.makedirs(f'{fpath_CI}/Monthly_Vars/SPI/reshaped_vars', exist_ok=True)
        #print("Directory 'folder/' is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")
    for m in mn:
        for d in dist_m:
            # df_spei = xr.open_dataset(f'{out_dir}/{product}_spi_{d}_{m}.nc')
            # # this is the shape of file: (621, 1405, 468), I want it to be converted to (468, 621, 1405)
            # # Reorder dimensions
            # df_spei[f'spi_{d}_{m}'] = df_spei[f'spi_{d}_{m}'].transpose('time', 'lat', 'lon')
            # encoding = {
            #         f'spi_{d}_{m}': {'zlib': False, 'chunksizes': (12, 100, 100)}  # try smaller chunks
            #     }
            # # Save the reordered dataset
            # out_tmp_path = f'{fpath_CI}/Monthly_Vars/SPI/reshaped_vars/{product}_spi_{d}_{m}_rshp_tmp.nc'
            # df_spei.to_netcdf(out_tmp_path, encoding = encoding)#, encoding=encoding, engine='netcdf4')
            out_tmp_path = f'{fpath_CI}/Monthly_Vars/SPI/reshaped_vars/{product}_spi_{d}_{m}_rshp_tmp.nc'
            
            # Save the reshaped dataset to a temporary file
            # df_spei.to_netcdf(out_tmp_path, encoding = encoding)#, encoding=encoding, engine='netcdf4')
           
            spi_file = f'{out_dir}/{product}_spi_{d}_{m}.nc'
            
            cmd = ['ncpdq', '-a', '-time,lat,lon',  spi_file, out_tmp_path]
            # Run the command
            try:
                subprocess.run(cmd, check=True)
                print("ncpdq command executed successfully.")
            except subprocess.CalledProcessError as e:
                print(f"Command failed with return code {e.returncode}")
            except FileNotFoundError:
                print("ncpdq not found. Make sure NCO is installed and in your PATH.")            
            
            # adjusting nans and saving final file
            out_tmp1_path = f'{fpath_CI}/Monthly_Vars/SPI/reshaped_vars/{product}_spi_{d}_{m}_rshp_tmp1.nc'
            cdo_command = ['cdo', '-L',
                'setmissval,-9999',
                    '-setmissval,nan',
                    out_tmp_path,
                    out_tmp1_path]
            subprocess.run(cdo_command)
            # this step is to add attributes
            out_final_path = f'{fpath_CI}/Monthly_Vars/SPI/reshaped_vars/{product}_spi_{d}_{m}_rshp.nc'
            cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP +[  
                    f'-setattribute,Description=Standardized Precipitation Index is estimated using {d} distribution and {m}-month scale.',             
                    out_tmp1_path,
                    out_final_path]
            subprocess.run(cdo_command)

            os.remove(out_tmp_path)
            os.remove(out_tmp1_path)


def process_kbdi(product, model_folder_path, fpath_CI,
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

    # Create Preliminary_vars and tmax folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    #### KBDI to count
    try:
        os.makedirs(f"{fpath_CI}/Monthly_Vars/KBDI", exist_ok=True)
        print("Directory 'adjusted/' is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")
    directory = f'{fpath_CI}/Preliminary_vars/KBDI/adjusted'

    # 90th percentile

    input_nc = f'{directory}/kbdi_adj_{product}_{years[0]}_{end_base_year}_avg.nc'
    # temp files
    refperiod_nc = f'{directory}/kbdi_refperiod.nc'
    abs_nc = f'{directory}/kbdi_abs.nc'
    percentile = 90  # Adjust as needed
    # output file for the 90th percentile
    pctl_nc = f'{directory}/KBDI_ref{ipcc_period_nm}_{percentile}thpctl.nc'

    ipcc_period_yr.start
    # 1. Select years 1995-2014
    subprocess.run([
        "cdo", f"selyear,{int(ipcc_period_yr.start)}/{int(ipcc_period_yr.stop)}", input_nc, refperiod_nc
    ], check=True)

    # 2. Take absolute value
    subprocess.run([
        "cdo", "abs", refperiod_nc, abs_nc
    ], check=True)

    # 3. Calculate 90th percentile
    with xr.open_dataset(abs_nc) as ds:
        varname = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {varname}")
    ds.close()
    # ds = xr.open_dataset(abs_nc)
    # # varname = list(ds.data_vars)[0]  # or specify your variable
    # pctl = ds[varname].quantile(percentile/100, dim='time')
    # pctl.to_netcdf(pctl_nc)
    subprocess.run(['cdo', 'timmin', abs_nc, f'{directory}/timmin.nc'], check=True)
    subprocess.run(['cdo', 'timmax', abs_nc, f'{directory}/timmax.nc'], check=True)
    command_p = ['cdo',
             f'timpctl,{percentile}',
             abs_nc,
             f'{directory}/timmin.nc',
             f'{directory}/timmax.nc',
             pctl_nc]
    subprocess.run(command_p, check = True)
    # Optionally, remove intermediate files
    os.remove(refperiod_nc)
    os.remove(abs_nc)
    os.remove(f'{directory}/timmin.nc')
    os.remove(f'{directory}/timmax.nc')

    print(f"90th percentile file saved as: {pctl_nc}")

    # monthly count 
    out_dir = f'{fpath_CI}/Monthly_Vars/KBDI'
    out_tmp_fname = f'{out_dir}/kbdi_Monthlycount_tmp.nc'
    percentile = 90

    ds = xr.open_dataset(f'{directory}/kbdi_adj_{product}_{years[0]}_{end_base_year}_avg.nc')

    # Exclude 'time' and 'time_bnds'
    varnames = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')]
    print(varnames[0]) 
    ds.close()

    cdo_command = [
        'cdo', '-O', 'monsum',       # Monthly sum operation
        '-gtc,0',                    # Greater than comparison with 0
        '-abs',                      # Absolute value
        '-gt', 
        f"-chvar,{varnames[0]},kbdi",  # Rename variable from old_var_name to new_var_name
        f'{directory}/kbdi_adj_{product}_{years[0]}_{end_base_year}_avg.nc',           # Greater-than operation with percentile file with reference period
        f'{directory}/KBDI_ref{ipcc_period_nm}_{percentile}thpctl.nc',  # Percentile file   
        out_tmp_fname      # Final output file
    ]
    subprocess.run(cdo_command, check=True)

    out_dir = f'{fpath_CI}/Monthly_Vars/KBDI'
    out_tmp_fname = f'{out_dir}/kbdi_Monthlycount_tmp.nc'

    out_final_fname = f'{out_dir}/kbdi_Monthlycount.nc'

    try:
        os.remove(out_final_fname)
    except:
        print('file is not there')

    # adding attributes
    cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP + [
        f'-setattribute,kbdi@long_name=Keetch–Byram drought index,kbdi@units=days/month,frequency=mon',
        f'-setattribute,Description=KBDI is a drought index. It measure the amount of precipitation necessary to return the soil to full field capacity. Monthly KBDI is number of days in a month when abs(KBDI) is greater than 90th percentile of abs(KBDI) which is estimated using reference period {ipcc_period_nm_meta}.',
        out_tmp_fname,      # Final output file
        out_final_fname 
    ]
    subprocess.run(cdo_command, check=True)
    os.remove(out_tmp_fname)


    input_file = f'{fpath_CI}/Monthly_Vars/KBDI/kbdi_Monthlycount.nc'
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/KBDI_season_avg'
    out_ann_path = f'{fpath_CI}/Annual_Vars/KBDI_ann_avg.nc' # if needed
    f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_path = out_seas_path, 
                        out_ann_path = out_ann_path, 
                        out_mon_path = None, # these are already monthly values
                        product = product, 
                        input_intermediate = None, 
                        ci_index = 'Yes',
                        var_name = 'kbdi', 
                        general_metadata_info = general_metainfo_NRP,
                        unit_seas = 'days/season', # units are none if it is a climate index
                        unit_ann = 'days/year',# units are none if it is a climate index
                        unit_mon = None,
                        var_long_name_seas = f'Seasonal precipitation from extremes',
                        var_long_name_ann = f'Annual precipitation from extremes',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of monthly Keetch–Byram drought index (KBDI). Here monthly KBDI is number of days in a month when absolute value of KBDI is greater than 90th percentile of abs(KBDI) which is estimated using reference period {ipcc_period_nm_meta}.",
                        description_seas = f"Seasonal average of monthly Keetch–Byram drought index (KBDI). Here monthly KBDI is number of days in a month when absolute value of KBDI is greater than 90th percentile of abs(KBDI) which is estimated using reference period {ipcc_period_nm_meta}.",
                        description_mon =  None)

