from pathlib import Path
import subprocess
import os
import xarray as xr

def list_folder_names(path):
  """Lists the names of subfolders within the given path."""
  folder_names = []
  for item in os.listdir(path):
    item_path = os.path.join(path, item)
    if os.path.isdir(item_path):
      folder_names.append(item)

  folder_names.sort()  # Sort the folder names alphabetically
  return folder_names
# Set PATH_TO_SOURCE_DIRECTORY to the directory containing product/model folders.
DATA_ROOT = Path(os.environ.get('PATH_TO_SOURCE_DIRECTORY', 'PATH_TO_SOURCE_DIRECTORY'))
CLI_TOOL = os.environ.get('PROCESS_CLIMATE_INDICES', 'process_climate_indices')
mdl_nm = ['PATH_TO_PRODUCT']  # Replace with the product folder name(s) to process.
for mdl in mdl_nm:
  folder_nm = list_folder_names(str(DATA_ROOT / mdl))
  for f in folder_nm:
    print(mdl, f)
    cli_tool = CLI_TOOL
    input_file = str(DATA_ROOT / mdl / f / 'Preliminary_vars/Tmean/Tmean_monthlyavg_wUnitnDimreorder_PATH_TO_YEAR_RANGE.nc')
    output_file = str(DATA_ROOT / mdl / f / 'Preliminary_vars/pet_tmp')
    if not os.path.exists(f'{output_file}_pet_thornthwaite.nc'):
      print('PET not found, calculating...')
      # then use this
      # alternativey, this can be run on terminal:
      # process_climate_indices --index pet --periodicity monthly --netcdf_temp GCM/BCC-CSM2-MR_ssp585_r1i1p1f1/Preliminary_vars/Tmean/Tmean_monthlyavg_wUn
      #itnDimreorder_PATH_TO_YEAR_RANGE.nc --var_name_temp tmean_avg --output_file_base GCM/BCC-CSM2-MR_ssp585_r1i1p1f1/Preliminary_vars/pet_tmp --multiprocessing all_but_one
      command = [
          cli_tool,
          "--index", "pet",
          "--periodicity", "monthly",
          "--netcdf_temp", input_file,
          "--var_name_temp", "tmean_avg",
          "--output_file_base", output_file,
          "--multiprocessing", "all_but_one"
      ]
      result = subprocess.run(command, capture_output=True, text=True)

    # SPEI
for mdl in mdl_nm:
  folder_nm = list_folder_names(str(DATA_ROOT / mdl))
  for f in folder_nm:
    cli_tool = CLI_TOOL
    fpath_CI = str(DATA_ROOT / mdl / f)
    ppt_file = f"{fpath_CI}/Preliminary_vars/ppt/PPT_daily_PATH_TO_YEAR_RANGE.nc"  # change this to your folder

    ds = xr.open_dataset(ppt_file)
    all_vars = list(ds.data_vars)
    # exclude coordinate vars
    ppt_varnm = [v for v in all_vars if v not in ('lat', 'lon', 'time', 'time_bnds','height')][0]
    print("Variables excluding lat, lon, time:", ppt_varnm)
    ds.close()

    input_P = f'{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_wUnitnDimreorder_PATH_TO_YEAR_RANGE.nc'
    input_PET = f'{fpath_CI}/Preliminary_vars/pet_tmp_pet_thornthwaite.nc'

    monthly_mean_out = f"{fpath_CI}/Preliminary_vars/ppt/PPT_monthlyavg_PATH_TO_YEAR_RANGE.nc"
    if not os.path.exists(input_P):
      print('PPT not found, calculating...')

      cmd = ['ncpdq', '-a', '-lat,lon,time',  monthly_mean_out, input_P]
      # Run the command
      try:
          subprocess.run(cmd, check=True)
          print("ncpdq command executed successfully.")
      except subprocess.CalledProcessError as e:
          print(f"Command failed with return code {e.returncode}")
      except FileNotFoundError:
          print("ncpdq not found. Make sure NCO is installed and in your PATH.")


    product = mdl
    out_dir = f"{fpath_CI}/Monthly_Vars/SPEI"
    c_start_yr = 1995#int(ipcc_period_yr.start)
    c_end_yr = 2024#int(ipcc_period_yr.stop)
    print(f"Start year: {c_start_yr}, End year: {c_end_yr}")

    # Ensure the output directory exists
    os.makedirs(out_dir, exist_ok=True)
    mn = ['4', '1','3']
    for m in mn:
        # Define the command and its arguments as a list
        command = [
            # "process_climate_indices",
            cli_tool,
            "--index", "spei",
            "--periodicity", "monthly",
            "--netcdf_precip", input_P,
            "--var_name_precip", ppt_varnm,
            "--netcdf_pet", input_PET,
            "--var_name_pet", "pet_thornthwaite",
            "--output_file_base", os.path.join(out_dir, product),
            "--scales", f"{m}",#"1", "3", # 4 months is for Agriculture
            "--calibration_start_year", f"{c_start_yr}",
            "--calibration_end_year", f"{c_end_yr}",
            "--multiprocessing", "all_but_one"
        ]

        # Run the command
        try:
            print(f'start: {m} months')
            result = subprocess.run(command, check=True, capture_output=True, text=True)
            print("Command executed successfully")
            print("Output:", result.stdout)
        except subprocess.CalledProcessError as e:
            print("An error occurred while executing the command")
            print("Error output:", e.stderr)

    # Calculating SPI
  for mdl in mdl_nm:
    folder_nm = list_folder_names(str(DATA_ROOT / mdl))
    for f in folder_nm:
      mn = ['4','1','3']
      out_dir = f"{fpath_CI}/Monthly_Vars/SPI"
      # Ensure the output directory exists
      os.makedirs(out_dir, exist_ok=True)

      for m in mn:
          # Define the command and its arguments as a list
          command = [
              # "process_climate_indices",
              cli_tool,
              "--index", "spi",
              "--periodicity", "monthly",
              "--netcdf_precip", input_P,
              "--var_name_precip", ppt_varnm,
              "--output_file_base", os.path.join(out_dir, product),
              "--scales", f"{m}",#"1", "3",
              "--calibration_start_year", "19",
              "--calibration_end_year", "2014",
              "--multiprocessing", "all_but_one"
          ]

          # Run the command
          try:
              print(f'start: {m} months')
              # Execute the command
              # subprocess.run(command, check=True)
              result = subprocess.run(command, check=True, capture_output=True, text=True)
              print(f"Command executed successfully for {m} months")
              print("Output:", result.stdout)
          except subprocess.CalledProcessError as e:
              print("An error occurred while executing the command")
              print("Error output:", e.stderr)