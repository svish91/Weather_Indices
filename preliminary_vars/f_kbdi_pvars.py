import os
import numpy as np
import xarray as xr
import matplotlib.pyplot as plt
from cdo import Cdo
import glob 
import subprocess
def calculate_kbdi(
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
    """
    Calculate KBDI (Keetch-Byram Drought Index) initial and adjusted values yearly.

    Parameters:
    - years: list of years (ints)
    - fpath_CI: base path for input/output files
    - product: product name string for filenames
    - end_base_year: end year string or int for filename range
    - ppt_threshold: minimum daily precipitation (mm/day) to consider in calculation
    - temp_threshold: minimum daily temperature (°C) to consider in calculation
    - chunk_sizes: tuple for NetCDF chunk sizes
    
    Saves:
    - Initial annual KBDI in 'Preliminary_vars/KBDI/ini_annual/'
    - Adjusted KBDI with spin-up correction in 'Preliminary_vars/KBDI/adjusted/'
    """
    # create CDO object
    cdo = Cdo()
    # Create Preliminary_vars and Tmean folders
    if 'ssp245' in fpath_CI.lower():
        print(f"⏩ Skipping ssp245 inside process_model_folder: {fpath_CI}")
        return
    try:
        # Create directories
        ini_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'KBDI', 'ini_annual')
        adj_dir = os.path.join(fpath_CI, 'Preliminary_vars', 'KBDI', 'adjusted')
        os.makedirs(ini_dir, exist_ok=True)
        os.makedirs(adj_dir, exist_ok=True)
        print("Directory 'tif_files/' is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")


    # Prepare year list sorted and filtered
    years1 = [y for y in years if y is not None]
    years1.sort()
    idx_2023 = years1.index(2023)

    # File paths
    print('load files')
    #path_tmax = "/gpfs/alpine/cli138/proj-shared/moet/kbdi/ERA5/AFR/"
    #path_ppt = "/gpfs/alpine/cli138/proj-shared/moet/kbdi/ERA5/AFR/"
    path_pmean = f"{fpath_CI}/Preliminary_vars/ppt"
    fname_ppt = f'{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc'#f"{product}_ppt_"#"tmax_era5_aus_"
    fname_tmax = f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc' # f"{product}_tmax_"#"pr_era5_aus_"
    fname_mean_ppt = f"PPT_monthlyavg_{years[0]}_{end_base_year}.nc"#"PPT_annavg_ref1995_2014.nc"

    fmean_ppt = xr.open_dataset(os.path.join(path_pmean, fname_mean_ppt))
    ppt_varnm = [v for v in fmean_ppt.data_vars if v not in ('lat', 'lon', 'time','time_bnds')][0]

    tmp1 = xr.open_dataset(fname_tmax) 
    tmp = tmp1.sel(time=str(years[0]))

    # artifically generating a kbdi file
    fkbdi_mean = xr.Dataset({
        'Q': (('time', 'lat', 'lon'), np.zeros(tmp['tmax'].shape))
    }, coords=tmp.coords)
    ##fkbdi_mean = fkbdi_mean.rename({'ppt': 'Q'})
    # set all values to zero
    #fkbdi_mean['Q'][:] = 0 

    Qo = fkbdi_mean.Q.isel(time=-1)  # initialize using a spin up run
    temp_Qo = Qo.copy()
    years1 = slice(years[0], end_base_year)
    years1 = [y for y in years if y is not None]
    years1.sort()

    ftmax_tmp = xr.open_dataset(f"{fname_tmax}") # read daily temperature file
    fppt_tmp = xr.open_dataset(f"{fname_ppt}") # read daily precipitation file
    idx_2023 = years1.index(2023)

    directory_i = f'{fpath_CI}/Preliminary_vars/KBDI/ini_annual'
    pre_kbdi_files_created = sorted(glob.glob(os.path.join(directory_i, 'kbdi_ini_*.nc')))
    for f in pre_kbdi_files_created:
        if os.path.exists(f):
            try:
                os.remove(f)
                # print(f"Removed: {f}")
            except Exception as e:
                print(f"Could not remove {f}: {e}")
        else:
            print(f"File not found (probably already removed): {f}")

    
    for nyr, year in enumerate(years1[:idx_2023+1]):
        print(year)
        ftmax = ftmax_tmp.sel(time=str(year))
        fppt = fppt_tmp.sel(time=str(year))
        tmax = ftmax.tmax.sortby('lat', ascending=False)# flipping lats in ppt as those are upside down
        ppt1 = fppt[ppt_varnm].sortby('lat', ascending=False)# flipping lats in ppt as those are upside down

        ppt_mean = fmean_ppt[ppt_varnm].sum(dim='time').sortby('lat', ascending=False)
        #plt.imshow(ppt_mean)
        # Replace NaNs in ppt_mean with NaNs from fmean_ppt
        ppt = xr.where(ppt1 > 0, ppt1, 0)
        # adjuting nans
        # ppt = np.flipud(ppt1.where(~np.isnan(ppt1[0, :, :]), np.nan))

        # adjusting mean
        ppt_mean = xr.where(ppt_mean > 0, ppt_mean, 0)
        
        Q = ppt.copy()
        dQ = ppt.isel(time=slice(0, -1)).copy()
        dQ[:] = 0
        # print('here 3')
        if nyr == 0:
            Q.loc[dict(time=Q.time[0])] = 0   # Use spun up value for first year
        else:
            Q.loc[dict(time=Q.time[0])] = temp_Qo  # Use previous year value for year 2 and onwards
        
        ppt = xr.where(ppt < 5.1, 0, ppt)  # ignore if precipitation is less than 5.1 mmd
        print(ppt.time.size)
        #print(len(ppt.time.size))
        for ndy in range(1, ppt.time.size-1):
            print(ndy)
            print('here 1')
            # KBDI calculation
            dQ.loc[dict(time=Q.time[ndy])] = 0.001 * (203 - Q.loc[dict(time=Q.time[ndy-1])]) * \
                    (0.968 * np.exp(0.0875 * tmax.loc[dict(time=tmax.time[ndy])] + 1.552) - 8.3) / \
                    (1 + 10.88 * np.exp(-0.001736 * ppt_mean))
            # Ignore if tmax is less than 10°C
            print('here 2')
            dQ.loc[dict(time=Q.time[ndy])] = xr.where(
                    tmax.loc[dict(time=tmax.time[ndy])] <= 10, 
                    0, 
                    dQ.loc[dict(time=Q.time[ndy])]
                )  # ignore if tmax is less than 10C
            print('here 3')
            # Update Q
            Q.loc[dict(time=Q.time[ndy])] = Q.loc[dict(time=Q.time[ndy-1])] + \
                    dQ.loc[dict(time=Q.time[ndy])] - ppt.loc[dict(time=ppt.time[ndy])]

        
        Q = xr.where(Q < 0, 0, Q)  # ignore if Q is less than zero
        # Store last day's Q for next year's initialization
        temp_Qo = Q.loc[dict(time=Q.time[-1])]
        #print(Q)
        print("writing data for domain ---> ")
        # encoding = {
        #         ppt_varnm: {'zlib': False, 'chunksizes': (100, 100, 365)}  # try smaller chunks
        #         }
        Q.to_netcdf(f"{fpath_CI}/Preliminary_vars/KBDI/ini_annual/kbdi_ini_{product}_{year}.nc")#, ecoding= encoding)

    print("Done initital calc")

    path_pmean = f"{fpath_CI}/Preliminary_vars/ppt"
    fname_ppt = f'{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc'#f"{product}_ppt_"#"tmax_era5_aus_"
    fname_mean_ppt = f"PPT_monthlyavg_{years[0]}_{end_base_year}.nc"#"PPT_annavg_ref1995_2014.nc"

    fmean_ppt = xr.open_dataset(os.path.join(path_pmean, fname_mean_ppt))

    ppt_varnm = [v for v in fmean_ppt.data_vars if v not in ('lat', 'lon', 'time','time_bnds')][0]

    directory = f'{fpath_CI}/Preliminary_vars/KBDI/ini_annual'

    # Use xarray's open_mfdataset to merge all .nc files automatically
    # merged_dataset = xr.open_mfdataset(os.path.join(directory, '*.nc'), combine='by_coords')
    # and 'new_var_name' with the desired new name.
    # merged_dataset = merged_dataset.rename_vars({ppt_varnm: 'Q'})
    # Save the merged dataset to a new NetCDF file
    output_file = f'{directory}/kbdi_ini_{product}_{years[0]}_{years1[idx_2023]}_avg_m.nc'
    f_output_file = f'{directory}/kbdi_ini_{product}_{years[0]}_{years1[idx_2023]}_avg.nc'

    # merged_dataset.to_netcdf(output_file)
    
    ##############
    try:
        os.remove(output_file)
        print(f"Removed existing merged file: {output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {output_file}")
    try:
        os.remove(f_output_file)
        print(f"Removed existing merged file: {output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {output_file}")
    
    
    kbdi_files_created = sorted(glob.glob(os.path.join(directory, 'kbdi_ini_*.nc')))
    kbdi_files_created.sort()
    print(kbdi_files_created)
    
    cdo.mergetime(input=' '.join(kbdi_files_created), output=output_file)

    cdo_command_chnm = ['cdo','--no_history',
                                'setmissval,-9999',
                                f'-chname,{ppt_varnm},Q',  #  Rename 
                       # Output: final file with renamed variable
                                output_file, f_output_file]
    subprocess.run(cdo_command_chnm, check=True)

    # 🧹 Remove individual Tmin files after merging
    for f in kbdi_files_created:
        if os.path.exists(f):
            try:
                os.remove(f)
                # print(f"Removed: {f}")
            except Exception as e:
                print(f"Could not remove {f}: {e}")
        else:
            print(f"File not found (probably already removed): {f}")

    try:
        os.remove(output_file)
        print(f"Removed existing merged file: {output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {output_file}")
    
    ### Adjusted KBDI calculation (spin-up correction)
    try:
        os.makedirs(f"{fpath_CI}/Preliminary_vars/KBDI/adjusted", exist_ok=True)
        print("Directory 'adjusted/' is ready.")
    except Exception as e:
        print(f"An error occurred: {e}")


    #path_tmax = "/gpfs/alpine/cli138/proj-shared/moet/kbdi/ERA5/AFR/"
    #path_ppt = "/gpfs/alpine/cli138/proj-shared/moet/kbdi/ERA5/AFR/"
    path_pmean = f"{fpath_CI}/Preliminary_vars/ppt"
    fname_ppt = f'{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc'#f"{product}_ppt_"#"tmax_era5_aus_"
    fname_tmax = f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc' # f"{product}_tmax_"#"pr_era5_aus_"
    #directory = f'Output/KBDI/{product}/ini_annual'
    # mean precip
    fname_mean_ppt = f"PPT_monthlyavg_{years[0]}_{end_base_year}.nc" # "PPT_annavg_ref1995_2014.nc"
    fmean_ppt = xr.open_dataset(os.path.join(path_pmean, fname_mean_ppt))
    ppt_varnm = [v for v in fmean_ppt.data_vars if v not in ('lat', 'lon', 'time','time_bnds')][0]


    # initial values of kbdi
    path_kbdi = f'{fpath_CI}/Preliminary_vars/KBDI/ini_annual/kbdi_ini_{product}_{years[0]}_{years1[idx_2023]}_avg.nc'
    fkbdi_mean = xr.open_dataset(path_kbdi) 

    Qo = fkbdi_mean.Q.isel(time=-1)  # initialize using a spin up run
    temp_Qo = Qo.copy()
    years1 = slice(years[0], end_base_year)
    years1 = [y for y in years if y is not None]
    years1.sort()
    ftmax_tmp = xr.open_dataset(f"{fname_tmax}") # read daily temperature file
    fppt_tmp = xr.open_dataset(f"{fname_ppt}") # read daily precipitation file
    idx_2023 = years1.index(2023)

    directory_a = f'{fpath_CI}/Preliminary_vars/KBDI/adjusted'
    pre_kbdi_files_created = sorted(glob.glob(os.path.join(directory_a, 'kbdi_adj_*.nc')))
    for f in pre_kbdi_files_created:
        if os.path.exists(f):
            try:
                os.remove(f)
                # print(f"Removed: {f}")
            except Exception as e:
                print(f"Could not remove {f}: {e}")
        else:
            print(f"File not found (probably already removed): {f}")


    for nyr, year in enumerate(years1[:idx_2023+1]):
        print(year)
        # ftmax_tmp = xr.open_dataset(os.path.join(fpath_tmax, f"{fname_tmax}.nc")) # read daily temperature file
        ftmax = ftmax_tmp.sel(time=str(year))
        # fppt_tmp = xr.open_dataset(os.path.join(fpath_ppt, f"{fname_ppt}.nc")) # read daily precipitation file
        fppt = fppt_tmp.sel(time=str(year))

        tmax = ftmax.tmax.sortby('lat', ascending=False)# flipping lats in ppt as those are upside down
        ppt = fppt[ppt_varnm].sortby('lat', ascending=False)# flipping lats in ppt as those are upside down

        ppt_mean = fmean_ppt[ppt_varnm].sum(dim='time').sortby('lat', ascending=False)
        plt.imshow(ppt_mean)

        ppt = xr.where(ppt > 0, ppt, 0)
        ppt_mean = xr.where(ppt_mean > 0, ppt_mean, 0)
        #tmax = tmax - 273.15 (time is already in C)
        
        #print(f"{tmax.max().values}       {ppt_mean.max().values}       {ppt.max().values}")
        #print(f"read files for year = {year}")
        
        Q = ppt.copy()
        dQ = ppt.isel(time=slice(0, -1)).copy()
        dQ[:] = 0
        
        if nyr == 0:
            Q.loc[dict(time=Q.time[0])] = 0   # Use spun up value for first year
        else:
            Q.loc[dict(time=Q.time[0])] = temp_Qo  # Use previous year value for year 2 and onwards
        
        ppt = xr.where(ppt < 5.1, 0, ppt)  # ignore if precipitation is less than 5.1 mmd
        
        for ndy in range(1, ppt.time.size-1):
            # KBDI calculation
            dQ.loc[dict(time=Q.time[ndy])] = 0.001 * (203 - Q.loc[dict(time=Q.time[ndy-1])]) * \
                    (0.968 * np.exp(0.0875 * tmax.loc[dict(time=tmax.time[ndy])] + 1.552) - 8.3) / \
                    (1 + 10.88 * np.exp(-0.001736 * ppt_mean))
            # Ignore if tmax is less than 10°C
            dQ.loc[dict(time=Q.time[ndy])] = xr.where(
                    tmax.loc[dict(time=tmax.time[ndy])] <= 10, 
                    0, 
                    dQ.loc[dict(time=Q.time[ndy])]
                )  # ignore if tmax is less than 10C
            # Update Q
            Q.loc[dict(time=Q.time[ndy])] = Q.loc[dict(time=Q.time[ndy-1])] + \
                    dQ.loc[dict(time=Q.time[ndy])] - ppt.loc[dict(time=ppt.time[ndy])]


        Q = xr.where(Q < 0, 0, Q)  # ignore if Q is less than zero
        # Store last day's Q for next year's initialization
        temp_Qo = Q.loc[dict(time=Q.time[-1])]
        print("writing data for domain ---> ")
        # encoding = {
        # ppt_varnm: {'zlib': False, 'chunksizes': (100, 100, 365)}  # try smaller chunks
        # }
        Q.to_netcdf(f"{fpath_CI}/Preliminary_vars/KBDI/adjusted/kbdi_adj_{product}_{year}.nc")#, encoding=encoding)

    print("Done adjusted calc")

    # Specify the directory containing the NetCDF files
    directory = f'{fpath_CI}/Preliminary_vars/KBDI/adjusted'

    # Use xarray's open_mfdataset to merge all .nc files automatically
    # merged_dataset = xr.open_mfdataset(os.path.join(directory, '*.nc'), combine='by_coords')
    # and 'new_var_name' with the desired new name.
    # merged_dataset = merged_dataset.rename_vars({ppt_varnm: 'kbdi'})
    # Save the merged dataset to a new NetCDF file
    # output_file = f'{directory}/kbdi_adj_{product}_{years[0]}_{end_base_year}_avg.nc'
    # merged_dataset.to_netcdf(output_file)


    # Save the merged dataset to a new NetCDF file
    output_file = f'{directory}/kbdi_adj_{product}_{years[0]}_{years1[idx_2023]}_avg_m.nc'
    f_output_file = f'{directory}/kbdi_adj_{product}_{years[0]}_{years1[idx_2023]}_avg.nc'

    # merged_dataset.to_netcdf(output_file)
    
    ##############
    try:
        os.remove(output_file)
        print(f"Removed existing merged file: {output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {output_file}")
    try:
        os.remove(f_output_file)
        print(f"Removed existing merged file: {output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {output_file}")
    
    
    kbdi_files_created = sorted(glob.glob(os.path.join(directory, 'kbdi_adj_*.nc')))
    cdo.mergetime(input=' '.join(kbdi_files_created), output=output_file)

    cdo_command_chnm = ['cdo','--no_history',
                                    'setmissval,-9999',
                                f'-chname,{ppt_varnm},kbdi',  #  Rename 
                       # Output: final file with renamed variable
                                output_file, f_output_file]
    subprocess.run(cdo_command_chnm, check=True)

    # 🧹 Remove individual Tmin files after merging
    for f in kbdi_files_created:
        if os.path.exists(f):
            try:
                os.remove(f)
                # print(f"Removed: {f}")
            except Exception as e:
                print(f"Could not remove {f}: {e}")
        else:
            print(f"File not found (probably already removed): {f}")

    try:
        os.remove(output_file)
        print(f"Removed existing merged file: {output_file}")
    except FileNotFoundError:
        print(f"No existing merged file to remove: {output_file}")
    # fname_ppt = f'{fpath_CI}/Preliminary_vars/ppt/PPT_daily_{years[0]}_{end_base_year}.nc'

    # fname_tmax = f'{fpath_CI}/Preliminary_vars/Tmax/Tmax_daily_{years[0]}_{end_base_year}.nc'
    # fname_mean_ppt = f'PPT_monthlyavg_{years[0]}_{end_base_year}.nc'
    # path_pmean = os.path.join(fpath_CI, 'Preliminary_vars', 'ppt')

    # # Load monthly mean precipitation dataset to get variable name and mean ppt
    # fmean_ppt = xr.open_dataset(os.path.join(path_pmean, fname_mean_ppt))
    # ppt_varnm = [v for v in fmean_ppt.data_vars if v not in ('lat', 'lon', 'time', 'time_bnds')][0]
    # ppt_mean = fmean_ppt[ppt_varnm].sum(dim='time').sortby('lat', ascending=False)

    # # Open full daily datasets once
    # ftmax_tmp = xr.open_dataset(fname_tmax)
    # fppt_tmp = xr.open_dataset(fname_ppt)

    # # Initialize Q dataset for spin-up (all zeros)
    # tmp = ftmax_tmp.isel(time=0)
    # fkbdi_mean = xr.Dataset({'Q': (('time', 'lat', 'lon'), np.zeros(tmp['tmax'].shape))}, coords=tmp.coords)
    # Qo = fkbdi_mean.Q.isel(time=-1)
    # temp_Qo = Qo.copy()

    # # === INITIAL KBDI CALCULATION ===
    # print("Starting initial KBDI calculation...")
    # for nyr, year in enumerate(years1[:idx_2023 + 1]):
    #     print(f"Calculating initial KBDI for year: {year}")

    #     ftmax = ftmax_tmp.sel(time=str(year)).sortby('lat', ascending=False)
    #     fppt = fppt_tmp.sel(time=str(year)).sortby('lat', ascending=False)

    #     tmax = ftmax.tmax
    #     ppt1 = fppt[ppt_varnm]

    #     # Replace NaNs with zeros where ppt1 > 0 (handle nans)
    #     ppt = xr.where(ppt1 > 0, ppt1, 0)
    #     ppt_mean_adj = xr.where(ppt_mean > 0, ppt_mean, 0)

    #     Q = ppt.copy()
    #     dQ = ppt.isel(time=slice(0, -1)).copy()
    #     dQ[:] = 0

    #     # Set initial value of Q at first day of year
    #     if nyr == 0:
    #         Q.loc[dict(time=Q.time[0])] = 0
    #     else:
    #         Q.loc[dict(time=Q.time[0])] = temp_Qo

    #     # Apply precipitation threshold
    #     ppt = xr.where(ppt < 5.1, 0, ppt)

    #     for ndy in range(1, ppt.time.size - 1):
    #         dQ_val = 0.001 * (203 - Q.loc[dict(time=Q.time[ndy - 1])]) * \
    #                  (0.968 * np.exp(0.0875 * tmax.loc[dict(time=tmax.time[ndy])] + 1.552) - 8.3) / \
    #                  (1 + 10.88 * np.exp(-0.001736 * ppt_mean_adj))

    #         # Ignore if tmax <= temp_threshold
    #         dQ_val = xr.where(tmax.loc[dict(time=tmax.time[ndy])] <= 10, 0, dQ_val)
    #         dQ.loc[dict(time=Q.time[ndy])] = dQ_val

    #         # Update Q value
    #         Q.loc[dict(time=Q.time[ndy])] = Q.loc[dict(time=Q.time[ndy - 1])] + dQ.loc[dict(time=Q.time[ndy])] - ppt.loc[dict(time=ppt.time[ndy])]

    #     # Set negative Q to zero
    #     Q = xr.where(Q < 0, 0, Q)

    #     # Save last day Q for next year spin-up
    #     temp_Qo = Q.loc[dict(time=Q.time[-1])]

    #     # Save initial annual KBDI
    #     out_path = os.path.join(ini_dir, f'kbdi_ini_{product}_{year}.nc')
    #     Q.to_netcdf(out_path)
    #     print(f"Saved initial KBDI for {year} to {out_path}")

    # # Merge initial KBDI files into one dataset
    # merged_ini = xr.open_mfdataset(os.path.join(ini_dir, '*.nc'), combine='by_coords')
    # merged_ini = merged_ini.rename_vars({ppt_varnm: 'Q'})
    # merged_out_path = os.path.join(ini_dir, f'kbdi_ini_{product}_{years[0]}_{years1[idx_2023]}_avg.nc')
    # merged_ini.to_netcdf(merged_out_path)
    # print(f"Merged initial KBDI saved at {merged_out_path}")

    # # === ADJUSTED KBDI CALCULATION (SPIN-UP CORRECTION) ===
    # print("Starting adjusted KBDI calculation...")

    # # Reload initial kbdi for spin-up
    # fkbdi_mean = xr.open_dataset(merged_out_path)
    # Qo = fkbdi_mean.Q.isel(time=-1)
    # temp_Qo = Qo.copy()

    # for nyr, year in enumerate(years1[:idx_2023 + 1]):
    #     print(f"Calculating adjusted KBDI for year: {year}")

    #     ftmax = ftmax_tmp.sel(time=str(year)).sortby('lat', ascending=False)
    #     fppt = fppt_tmp.sel(time=str(year)).sortby('lat', ascending=False)

    #     tmax = ftmax.tmax
    #     ppt = fppt[ppt_varnm]

    #     ppt_mean_adj = xr.where(ppt_mean > 0, ppt_mean, 0)
    #     ppt = xr.where(ppt > 0, ppt, 0)

    #     Q = ppt.copy()
    #     dQ = ppt.isel(time=slice(0, -1)).copy()
    #     dQ[:] = 0

    #     if nyr == 0:
    #         Q.loc[dict(time=Q.time[0])] = 0
    #     else:
    #         Q.loc[dict(time=Q.time[0])] = temp_Qo

    #     ppt = xr.where(ppt < 5.1, 0, ppt)

    #     for ndy in range(1, ppt.time.size - 1):
    #         dQ_val = 0.001 * (203 - Q.loc[dict(time=Q.time[ndy - 1])]) * \
    #                  (0.968 * np.exp(0.0875 * tmax.loc[dict(time=tmax.time[ndy])] + 1.552) - 8.3) / \
    #                  (1 + 10.88 * np.exp(-0.001736 * ppt_mean_adj))

    #         dQ_val = xr.where(tmax.loc[dict(time=tmax.time[ndy])] <= 10, 0, dQ_val)
    #         dQ.loc[dict(time=Q.time[ndy])] = dQ_val

    #         Q.loc[dict(time=Q.time[ndy])] = Q.loc[dict(time=Q.time[ndy - 1])] + dQ.loc[dict(time=Q.time[ndy])] - ppt.loc[dict(time=ppt.time[ndy])]

    #     Q = xr.where(Q < 0, 0, Q)
    #     temp_Qo = Q.loc[dict(time=Q.time[-1])]

    #     out_path = os.path.join(adj_dir, f'kbdi_adj_{product}_{year}.nc')
    #     encoding = {ppt_varnm: {'zlib': False, 'chunksizes': (100, 100, 365)}}
    #     Q.to_netcdf(out_path, encoding=encoding)
    #     print(f"Saved adjusted KBDI for {year} to {out_path}")

    # print("KBDI calculation completed.")
