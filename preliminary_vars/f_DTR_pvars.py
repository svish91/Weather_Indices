import os
import subprocess
import xarray as xr
from cdo import Cdo
cdo = Cdo()
from f_percentile_calc_reference import f_percentile_calc_reference
from f_seas_ann_mon_vars import f_seasonal_annual_vars

def f_calculate_dtr_and_percentile(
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

    # File paths
    input_tmax = f"{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc"
    input_tmin = f"{fpath_CI}/Preliminary_vars/Tmin/Tmin_daily_{years[0]}_{end_base_year}.nc"
    dtr_tmp_file = f"{fpath_CI}/Preliminary_vars/DTR_Daily_tmp.nc"
    dtr_final_file = f"{fpath_CI}/Preliminary_vars/DTR_Daily.nc"
    # remove temp file if it exists
    try: 
        os.remove(dtr_tmp_file)
    except FileNotFoundError:
        pass
    # Step 1: Compute DTR = Tmax - Tmin
    cdo.sub(input=f"{input_tmax} {input_tmin}", output=dtr_tmp_file)

    with xr.open_dataset(dtr_tmp_file) as ds:
        dtr_varnm = [v for v in ds.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print(f"📌Detected tmax variable: {dtr_varnm}")

    # Step 2: Rename variable and set metadata
    cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP + [
        '-setattribute,DTR@long_name=Diurnal temperature range',
        '-setattribute,Description=Diurnal temperature is the difference between maximum and minimum temperature.',
        f'-chname,{dtr_varnm},DTR',
        dtr_tmp_file,
        dtr_final_file
    ]
    subprocess.run(cdo_command, check=True)

    # Remove temp file
    os.remove(dtr_tmp_file)

    # Step 3: Compute percentile over reference period
    percentile = 90
    dtr_percentile_tmp = f'{fpath_CI}/Preliminary_vars/DTR_{percentile}thpctl_{ipcc_period_nm}_tmp.nc'
    dtr_percentile_final = f'{fpath_CI}/Preliminary_vars/DTR_{percentile}thpctl_{ipcc_period_nm}.nc'

    f_percentile_calc_reference(
        percentile=percentile,
        start_date=ipcc_start_date,
        end_date=ipcc_end_date,
        input_file=dtr_final_file,
        output_file=dtr_percentile_tmp
    )

    cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_ref_ipcc + [
        f'-setattribute,DTR_{percentile}thp@long_name=DTR {percentile}th percentile: {ipcc_period_nm_meta}',
        f'-setattribute,Description={percentile}th percentile of DTR within reference period',
        f'-chname,DTR,DTR_{percentile}thp',
        dtr_percentile_tmp,
        dtr_percentile_final
    ]
    subprocess.run(cdo_command_2, check=True)
    os.remove(dtr_percentile_tmp)

    print(f"[✓] DTR calculation and {percentile}th percentile complete: {dtr_final_file} / {dtr_percentile_final}")
