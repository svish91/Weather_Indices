# %% [markdown]
# # Loading libraries

# %%
import xarray as xr
import pandas as pd
# import numpy as np
import matplotlib.pyplot as plt
from cdo import *
# create CDO object
cdo = Cdo()
# import time
import numpy as np
import subprocess
import warnings
import os
warnings.filterwarnings("ignore", category= RuntimeWarning)

from f_seas_ann_mon_vars import f_seasonal_annual_vars
from f_percentile_calc_reference import f_percentile_calc_reference

# %% [markdown]
# # File paths

# %%
base_path = '/Users/34v/Library/CloudStorage/OneDrive-OakRidgeNationalLaboratory'
product = 'PRISM' #DaymetV4
if product == 'PRISM':
    pfname_tmax = 'tmax_stable_4kmD2_1981_2023'
    pfname_tmin = 'tmin_stable_4kmD2_1981_2023'
    pfname_ppt = 'ppt_stable_4kmD2_1981_2023'
    ppt_varnm = 'ppt'
    years_nrp = range(1981,2024)
elif product == 'Livneh':
    pfname_tmax = 'VIC4_tmax_1981_2018'
    pfname_tmin = 'VIC4_tmin_1981_2018'
    pfname_ppt = 'VIC4_ppt_1981_2018'
    ppt_varnm = 'prcp'
    years_nrp = range(1981,2019)
else: # DaymetV4
    pfname_tmax = 'VIC4_tmax_1980_2023'
    pfname_tmin = 'VIC4_tmin_1980_2023'
    pfname_ppt = 'VIC4_ppt_1980_2023'
    ppt_varnm = 'prcp'
    years_nrp = range(1980,2024)

# non-reference period or full lenght of data
if product == 'PRISM':
    NRP = '1981_2023' # all years in the data without reference period
    NRP_meta = '1981-2023' # all years in the data without reference period
    start_date_nrp = "1981-01-01"
    end_date_nrp = "2023-12-31" 
elif product == 'Livneh':
    NRP = '1981_2018' # all years in the data without reference period
    NRP_meta = '1981-2018' # all years in the data without reference period
    start_date_nrp = "1981-01-01"
    end_date_nrp = "2018-12-31" 
else: # DaymetV4
    NRP = '1980_2023'
    NRP_meta = '1980-2023' # all years in the data without reference period
    start_date_nrp = "1980-01-01"
    end_date_nrp = "2023-12-31" 

    
fpath_tmax = f'/Users/34v/Documents/{product}/tmax/'
fpath_tmin = f'/Users/34v/Documents/{product}/tmin/'
fpath_ppt = f'/Users/34v/Documents/{product}/ppt/'

# saving climate index to a path
fpath_CI = f'/Users/34v/Documents/{product}/CI'
# for taking seasonal means we need december of Daymet
fpath_daymet = f'/Users/34v/Documents/DaymetV4/CI'
# if reference period has to be used:
## reference period
# start_date = "1995-01-01"
# end_date = "2014-12-31"
# ref_period_nm = '1995_2014'
# ref_period_yr = slice('1995','2014')
# the above reference period is changed 
start_date = "1981-01-01"
end_date = "2014-12-31"
ref_period_nm = '1981_2014'
ref_period_nm_meta = '1981-2014'

ref_period_yr = slice('1981','2014')
## checking if the CI folder exists
try:
    os.makedirs(f'{fpath_CI}', exist_ok=True)
    #print("Directory 'folder/' is ready.")
except Exception as e:
    print(f"An error occurred: {e}")

# %%
try:
    os.makedirs(f'{fpath_CI}/Monthly_Vars', exist_ok=True)
    #print("Directory 'folder/' is ready.")
except Exception as e:
    print(f"An error occurred: {e}")


try:
    os.makedirs(f'{fpath_CI}/Seasonal_Vars', exist_ok=True)
    #print("Directory 'folder/' is ready.")
except Exception as e:
    print(f"An error occurred: {e}")


try:
    os.makedirs(f'{fpath_CI}/Annual_Vars', exist_ok=True)
    #print("Directory 'folder/' is ready.")
except Exception as e:
    print(f"An error occurred: {e}")

# %% [markdown]
# # Metadata general information

# %%
# for non reference period
general_metainfo_NRP = [#'--no_history',
    '-setattribute,history=""',
    f'-setattribute,time-period={NRP_meta}',  # This removes the history
    f'-setattribute,source={product}',
    '-setattribute,project=Climate Atlas for the U.S. Southeast',
    '-setattribute,institution=Oak Ridge National Laboratory',
    '-setattribute,contact=Srishti Vishwakarma (vishwakarmas@ornl.gov) Moet Ashfaq (mashfaq@ornl.gov)']

# for reference period
general_metainfo_refP = [#'--no_history',
    '-setattribute,history=""',
    f'-setattribute,time-period={ref_period_nm_meta}',  # This removes the history
    f'-setattribute,source={product}',
    '-setattribute,project=Climate Atlas for the U.S. Southeast',
    '-setattribute,institution=Oak Ridge National Laboratory',
    '-setattribute,contact=Srishti Vishwakarma (vishwakarmas@ornl.gov) Moet Ashfaq (mashfaq@ornl.gov)']

# %% [markdown]
# # Climate Indices

# %% [markdown]
# ## DGDH

# %%
# for thr in range(26, 27):
# # Construct the CDO command
#     cdo_command = ['cdo', '-O', 'monsum',  # Monthly sum operation
#         '-gtc,0',  # Greater than comparison
#         '-abs',  # Absolute value
#         f"-expr,DGDH{thr}=max(tmax-{thr},0)",  # Expression calculation
#         fpath_tmax+f'{product}_{pfname_tmax}.nc',  # Input file
#         f'{fpath_CI}/Monthly_Vars/DGDH{thr}_monthlycount.nc'.format(thr)  # Output file
#     ]
    
#     subprocess.run(cdo_command, check=True)

# %%
for thr in range(26, 31):
# Construct the CDO command
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
        f'-setattribute,DGDH{thr}@long_name=Monthly days growing degree high (DGDH {thr}C),DGDH{thr}@units=days/month',
        f'-setattribute,Description=DGDH is the number of days in a month when maximum temperature is exceeding threshold temperature of {thr}C. It indicates extreme daytime heat stress for crop development.',
        '-gtc,0',  # Greater than comparison
        '-abs',  # Absolute value
        f"-expr,DGDH{thr}=max(tmax-{thr},0)",  # Expression calculation
        fpath_tmax+f'{product}_{pfname_tmax}.nc',  # Input file
        f'{fpath_CI}/Monthly_Vars/DGDH{thr}_monthlycount.nc'.format(thr)  # Output file
    ]
    
    subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# for thr in range(26, 31):
#     f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/DGDH{thr}_monthlycount.nc'.format(thr),
#                         out_seas_file = f'{fpath_CI}/Seasonal_Vars/DGDH{thr}_season_avg.nc'.format(thr), 
#                        out_ann_path = f'{fpath_CI}/Annual_Vars/DGDH{thr}_ann_avg.nc'.format(thr), 
#                        out_mon_path = None, # these are already monthly values
#                        product = product,
#                        ci_index = 'Yes')

# %%
for thr in range(26, 31): 
    input_file = f'{fpath_CI}/Monthly_Vars/DGDH{thr}_monthlycount.nc'.format(thr)
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/DGDH{thr}_season_avg.nc'.format(thr)
    out_ann_path = f'{fpath_CI}/Annual_Vars/DGDH{thr}_ann_avg.nc'.format(thr)
    out_mon_path = None

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_file = out_seas_path, 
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


# %% [markdown]
# ## NGDL

# %%
# for thr in range(0, 5):
# # Construct the CDO command
#     cdo_command = ['cdo', '-O', 'monsum',  # Monthly sum operation
#         '-gtc,0',  # Greater than comparison
#         '-abs',  # Absolute value
#         f"-expr,NGDL{thr} = min(tmin - {thr}, 0)", # Expression calculation
#         fpath_tmin+f'{product}_{pfname_tmin}.nc',  # Input file
#         f'{fpath_CI}/Monthly_Vars/NGDL{thr}_monthlycount.nc'.format(thr) # Output file
#     ]
#     subprocess.run(cdo_command, check=True)

# %%
for thr in range(0, 5):
# Construct the CDO command
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
        f'-setattribute,NGDL{thr}@long_name=Monthly nights growing degree high (NGDL {thr}C),NGDL{thr}@units=days/month',
        f'-setattribute,Description=NGDL is the number of nights in a month when minimum temperature is lower than threshold temperature of {thr}C. It indicates extreme nighttime cold stress for crop development.',
        '-gtc,0',  # Greater than comparison
        '-abs',  # Absolute value
        f"-expr,NGDL{thr} = min(tmin - {thr}, 0)", # Expression calculation
        fpath_tmin+f'{product}_{pfname_tmin}.nc',  # Input file
        f'{fpath_CI}/Monthly_Vars/NGDL{thr}_monthlycount.nc'.format(thr) # Output file
    ]
    
    subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# for thr in range(0, 5):
#     f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/NGDL{thr}_monthlycount.nc'.format(thr),
#                         out_seas_file = f'{fpath_CI}/Seasonal_Vars/NGDL{thr}_season_avg.nc'.format(thr), 
#                        out_ann_path = f'{fpath_CI}/Annual_Vars/NGDL{thr}_ann_avg.nc'.format(thr), 
#                        out_mon_path = None, # these are already monthly values
#                        product = product,
#                        ci_index = 'Yes')

# %%
for thr in range(0, 5): 
    input_file = f'{fpath_CI}/Monthly_Vars/NGDL{thr}_monthlycount.nc'.format(thr)
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/NGDL{thr}_season_avg.nc'.format(thr)
    out_ann_path = f'{fpath_CI}/Annual_Vars/NGDL{thr}_ann_avg.nc'.format(thr)
    out_mon_path = None

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_file = out_seas_path, 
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

# %% [markdown]
# ## DGDL

# %%
# for thr in range(6,11):
# # Construct the CDO command
#     cdo_command = ['cdo', '-O', 'monsum',  # Monthly sum operation
#         '-gtc,0',  # Greater than comparison
#         '-abs',  # Absolute value
#         f"-expr,DGDL{thr} = min(tmax - {thr}, 0)", # Expression calculation
#         fpath_tmax+f'{product}_{pfname_tmax}.nc',  # Input file
#         f'{fpath_CI}/Monthly_Vars/DGDL{thr}_monthlycount.nc'.format(thr) # Output file
#     ]
#     subprocess.run(cdo_command, check=True)

# %%
for thr in range(6, 11):
# Construct the CDO command
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
        f'-setattribute,DGDL{thr}@long_name=Monthly days growing degree high (DGDL {thr}C),DGDL{thr}@units=days/month',
        f'-setattribute,Description=DGDL is the number of days in a month when maximum temperature exceeds threshold temperature of theta={thr}C). It indicates extreme daytime cold stress for crop development.',
        '-gtc,0',  # Greater than comparison
        '-abs',  # Absolute value
        f"-expr,DGDL{thr} = min(tmax - {thr}, 0)", # Expression calculation
        fpath_tmax+f'{product}_{pfname_tmax}.nc',  # Input file
        f'{fpath_CI}/Monthly_Vars/DGDL{thr}_monthlycount.nc'.format(thr) # Output file
    ]
    
    subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# for thr in range(6, 11):
#     f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/DGDL{thr}_monthlycount.nc'.format(thr),
#                         out_seas_file = f'{fpath_CI}/Seasonal_Vars/DGDL{thr}_season_avg.nc'.format(thr), 
#                        out_ann_path = f'{fpath_CI}/Annual_Vars/DGDL{thr}_ann_avg.nc'.format(thr), 
#                        out_mon_path = None, # these are already monthly values
#                        product = product,
#                        ci_index = 'Yes')

# %%
for thr in range(6, 11): 
    input_file = f'{fpath_CI}/Monthly_Vars/DGDL{thr}_monthlycount.nc'.format(thr)
    out_seas_path = f'{fpath_CI}/Seasonal_Vars/DGDL{thr}_season_avg.nc'.format(thr)
    out_ann_path = f'{fpath_CI}/Annual_Vars/DGDL{thr}_ann_avg.nc'.format(thr)
    out_mon_path = None

    f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_file = out_seas_path, 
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

# %% [markdown]
# ## PREL

# %%
# thr = 2
# cdo_command = ['cdo', '-O', 'monsum',  # Monthly sum operation
#         '-gtc,0',  # Greater than comparison
#         '-abs',  # Absolute value
#         f"-expr,PREL = min({ppt_varnm} - {thr}, 0)", # Expression calculation
#         fpath_ppt+f'{product}_{pfname_ppt}.nc',  # Input file
#         f'{fpath_CI}/Monthly_Vars/PREL_monthlycount.nc' # Output file
#     ]
# subprocess.run(cdo_command, check=True)

# %%
thr = 2 #mm
# Construct the CDO command
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
    f'-setattribute,PREL@long_name=Monthly precipitation low,PREL@units=days/month',
    f'-setattribute,Description=PREL captures drought stress. Daily precipitation is lower than 2 mm indicates low precipitation that would affect crop growth.',
    '-gtc,0',  # Greater than comparison
    '-abs',  # Absolute value
    f"-expr,PREL = min({ppt_varnm} - {thr}, 0)", # Expression calculation
    fpath_ppt+f'{product}_{pfname_ppt}.nc',  # Input file
    f'{fpath_CI}/Monthly_Vars/PREL_monthlycount.nc' # Output file
]

subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/PREL_monthlycount.nc',
#                     out_seas_file = f'{fpath_CI}/Seasonal_Vars/PREL_season_avg.nc', 
#                     out_ann_path = f'{fpath_CI}/Annual_Vars/PREL_ann_avg.nc', 
#                     out_mon_path = None, # these are already monthly values
#                     product = product,
#                     ci_index = 'Yes')

# %%

input_file = f'{fpath_CI}/Monthly_Vars/PREL_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/PREL_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/PREL_ann_avg.nc'
out_mon_path = None

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        var_long_name_seas = f'Seasonal precipitation low',
                        var_long_name_ann = f'Annual precipitation low',    
                        var_long_name_mon = None,
                        description_ann = f"Annual average of PREL. PREL captures drought stress. Daily precipitation is lower than 2 mm indicates low precipitation that would affect crop growth.",
                        description_seas = f"Seasonal average of PREL. PREL captures drought stress. Daily precipitation is lower than 2 mm indicates low precipitation that would affect crop growth.", 
                        description_mon =  None)

# %% [markdown]
# ## PREH

# %%
# thr = 0.1
# cdo_command = ['cdo', '-O', 'monsum',  # Monthly sum operation
#         '-gtc,0',  # Greater than comparison
#         '-abs',  # Absolute value
#         f"-expr,PREH = max({ppt_varnm} - {thr}, 0)", # Expression calculation
#         fpath_ppt+f'{product}_{pfname_ppt}.nc',  # Input file
#         f'{fpath_CI}/Monthly_Vars/PREH_monthlycount.nc' # Output file
#     ]
# subprocess.run(cdo_command, check=True)

# %%
thr = 0.1 #mm
# Construct the CDO command
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
    f'-setattribute,PREH@long_name=Monthly precipitation low,PREH@units=days/month',
    f'-setattribute,Description=PREH captures wet stress. Daily precipitation is higher than 0.1 mm indicates high precipitation that would affect crop growth.',
    '-gtc,0',  # Greater than comparison
    '-abs',  # Absolute value
    f"-expr,PREH = max({ppt_varnm} - {thr}, 0)", # Expression calculation
    fpath_ppt+f'{product}_{pfname_ppt}.nc',  # Input file
    f'{fpath_CI}/Monthly_Vars/PREH_monthlycount.nc' # Output file
]

subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/PREH_monthlycount.nc',
#                     out_seas_file = f'{fpath_CI}/Seasonal_Vars/PREH_season_avg.nc', 
#                     out_ann_path = f'{fpath_CI}/Annual_Vars/PREH_ann_avg.nc', 
#                     out_mon_path = None, # these are already monthly values
#                     product = product,
#                     ci_index = 'Yes')

# %%

input_file = f'{fpath_CI}/Monthly_Vars/PREH_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/PREH_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/PREH_ann_avg.nc'
out_mon_path = None

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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

# %% [markdown]
# ## Diurnal temperature
# Difference between daily max and min temp

# %%
# cdo.sub(input= f"{fpath_tmax}{product}_{pfname_tmax}.nc {fpath_tmin}{product}_{pfname_tmin}.nc", 
#                output=f'{fpath_CI}/Preliminary_vars/DTR_Daily.nc')


# %% [markdown]
# ### Simple count
# This gives either 30 or 31 days for each month as all days have values

# %%
# CDO command to compute DTR and apply monthly sum
# cdo_command = ['cdo', '-O', 'monsum',         # Monthly sum operation
#     '-gtc,0',  # Greater than comparison
#     '-abs',  # Absolute value    
#     #'-exec', -- this somehow is not working which was working previously
#     #'sub',                         # Subtraction of tmax and tmin
#     #f"{fpath_tmax}{product}_{pfname_tmax}.nc", # Input files
#     f'{fpath_CI}/Monthly_Vars/DTR_Daily.nc',# Input files
#     f'{fpath_CI}/Monthly_Vars/DTR_monthlycountS.nc'  # output file
# ]
# subprocess.run(cdo_command, check=True)

#os.remove(f'{fpath_CI}/Monthly_Vars/DTR_tmp.nc')

# %% [markdown]
# ### Percentile count

# %% [markdown]
# Counting monthly values

# %%
# out_dir = f'{fpath_CI}/Monthly_Vars/'
# directory = f'{fpath_CI}/Preliminary_vars'

# percentile = 90
# cdo_command = [
#     'cdo', '-O', 'monsum',       # Monthly sum operation
#     '-gtc,0',                    # Greater than comparison with 0
#     '-abs',                      # Absolute value
#     '-gt', # DTR > DTR_90th
#     f'{directory}/DTR_Daily.nc',           # Greater-than operation with percentile file
#     f'{directory}/DTR_{percentile}thpctl_{ref_period_nm}.nc',  # Percentile file
#     #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
#     f'{out_dir}/DTR_Monthlycount.nc'      # Final output file
# ]
# subprocess.run(cdo_command, check=True)

# %%
out_dir = f'{fpath_CI}/Monthly_Vars/'
directory = f'{fpath_CI}/Preliminary_vars'
percentile = 90
#  Construct the CDO command
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
    f'-setattribute,DTR@long_name=Monthly diurnal temperature,DTR@units=days/month',
    f'-setattribute,Description=Monthly DTR is the number of days in a month when DTR exceeds 90th percentile of DTR between {ref_period_nm_meta}.',
    '-gtc,0',                    # Greater than comparison with 0
    '-abs',                      # Absolute value
    '-gt', # DTR > DTR_90th
    f'{directory}/DTR_Daily.nc',           # Greater-than operation with percentile file
    f'{directory}/DTR_{percentile}thpctl_{ref_period_nm}.nc',  # Percentile file
    #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
    f'{out_dir}/DTR_Monthlycount.nc'      # Final output file
]

subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/DTR_Monthlycount.nc',
#                     out_seas_file = f'{fpath_CI}/Seasonal_Vars/DTR_season_avg.nc', 
#                     out_ann_path = f'{fpath_CI}/Annual_Vars/DTR_ann_avg.nc', 
#                     out_mon_path = None, # these are already monthly values
#                     product = product,
#                     ci_index = 'Yes')

# %%

input_file = f'{fpath_CI}/Monthly_Vars/DTR_Monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/DTR_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/DTR_ann_avg.nc'

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        description_ann = f"Annual average of DTR monthly count. Monthly DTR is the number of days in a month when DTR exceeds 90th percentile of DTR between {ref_period_nm_meta}.",
                        description_seas = f"Seasonal average of DTR monthly count. Monthly DTR is the number of days in a month when DTR exceeds 90th percentile of DTR between {ref_period_nm_meta}.", 
                        description_mon =  None)

# %% [markdown]
# ## Frost days

# %%

#  Construct the CDO command
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
    '-setattribute,FD@long_name=Monthly frost days,FD@units=days/month',
    f'-setattribute,Description=Number of days in a month when the minimum temperature is below 0C.',
    '-gtc,0',  # Greater than comparison
    '-abs',  # Absolute value
    f"-expr,FD = (tmin<0)", 
    fpath_tmin+f'{product}_{pfname_tmin}.nc',
    f'{fpath_CI}/Monthly_Vars/FD_monthlycount.nc'
]

subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/FD_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/FD_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/FD_ann_avg.nc'

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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

# %% [markdown]
# ## Summer days

# %%
# cdo_command = ['cdo', '--no_history', 'monsum',  # Monthly sum operation
#         '-gtc,0',  # Greater than comparison
#         '-abs',  # Absolute value
#        f"-expr,SU = (tmax>25)", # Expression calculation
#         fpath_tmax+f'{product}_{pfname_tmax}.nc',  # Input file
#         f'{fpath_CI}/Monthly_Vars/SU_monthlycount.nc' # Output file
        
#     ]
# subprocess.run(cdo_command, check=True)

# %%

#  Construct the CDO command
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +  [ # Monthly sum operation
    '-setattribute,SD@long_name=Monthly summer says,SD@units=days/month',
    f'-setattribute,Description=Number of days in a month when the maximum temperature is above 25C.',
    '-gtc,0',  # Greater than comparison
    '-abs',  # Absolute value
    f"-expr,SD = (tmax>25)", # Expression calculation
    fpath_tmax+f'{product}_{pfname_tmax}.nc',  # Input file
    f'{fpath_CI}/Monthly_Vars/SD_monthlycount.nc' # Output file
]

subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/SD_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/SD_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/SD_ann_avg.nc'

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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

# %% [markdown]
# ## Hot days
# cdo equivalent: <br/>
# cdo yearpctl,90 -selyear,1980/2014 tmax/PRISM_{pfname_tmax}.nc -yearmin -selyear,1980/2014 tmax/PRISM_{pfname_tmax}.nc -yearmax -selyear,1980/2014 tmax/PRISM_{pfname_tmax}.nc CI/HotDays_90thPer.nc
# 

# %%
percentile = 90
cdo_command = ['cdo', '-O', 'monsum',       # Monthly sum operation
    '-gtc,0',                    # Greater than comparison with 0
    '-abs',                      # Absolute value
    '-gt', # Tmax > Tmax_90th
    fpath_tmax+f'{product}_{pfname_tmax}.nc',           # Greater-than operation with percentile file
    f'{fpath_CI}/Preliminary_vars/Tmax_{percentile}thpctl_{ref_period_nm}.nc',  # Percentile file
    #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
    f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount_tmp.nc'      # Final output file
]
subprocess.run(cdo_command, check=True)

cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
    '-setattribute,Hot_days@long_name=Monthly hot days, Hot_days@units=days/month',
    f'-setattribute,Description=Number of days in a month when maximum temperature remains above the 90th percentile of the maximum temperature which is estimated using reference period {ref_period_nm_meta}.',
    '-chname,tmax,Hot_days',  # Rename tmax to Hot_days
    f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount_tmp.nc',                   # Input: intermediate output file
    f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount.nc'                   # Output: final file with renamed variable
]
subprocess.run(cdo_command_2, check=True)

os.remove(f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount_tmp.nc')

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/Hot_days_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/Hot_days_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/Hot_days_ann_avg.nc'

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        description_ann = f"Annual average of monthly hot days. The number of hot days in a month is when maximum temperature remains above the 90th percentile of the maximum temperature which is measured using reference period {ref_period_nm_meta}.",
                        description_seas = f"Seasonal average of monthly hot days. The number of hot days in a month is when maximum temperature remains above the 90th percentile of the maximum temperature which is measured using reference period {ref_period_nm_meta}.", 
                        description_mon =  None)

# %% [markdown]
# ## Cold days

# %%
percentile = 10
cdo_command = [
    'cdo', '-O', 'monsum',       # Monthly sum operation
    '-gtc,0',                    # Greater than comparison with 0
    '-abs',                      # Absolute value
    '-lt', # # Tmax < Tmax_10th
    fpath_tmax+f'{product}_{pfname_tmax}.nc',           # Greater-than operation with percentile file
    f'{fpath_CI}/Preliminary_vars/Tmax_{percentile}thpctl_{ref_period_nm}.nc',  # Percentile file
    #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
    f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount_tmp.nc' # final output
]
subprocess.run(cdo_command, check=True)

cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
    '-setattribute,Cold_days@long_name=Monthly cold days,Cold_days@units=days/month',
    f'-setattribute,Description=Number of days in a month when maximum Temperature is less than the 10th percentile of the maximum temperature which is estimated using reference period {ref_period_nm_meta}.',
    '-chname,tmax,Cold_days',  # Rename tmax to Cold_days
    f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount_tmp.nc',                   # Input: intermediate output file
    f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount.nc'                   # Output: final file with renamed variable
]
subprocess.run(cdo_command_2, check=True)

os.remove(f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount_tmp.nc')

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
input_file = f'{fpath_CI}/Monthly_Vars/Cold_days_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/Cold_days_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/Cold_days_ann_avg.nc'

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        description_ann = f"Annual average of monthly cold days. The number of hot days in a month is when maximum temperature remains below the 10th percentile of the maximum temperature which is measured using reference period {ref_period_nm_meta}.",
                        description_seas = f"Seasonal average of monthly cold days. The number of hot days in a month is when maximum temperature remains below the 10th percentile of the maximum temperature which is measured using reference period {ref_period_nm_meta}.", 
                        description_mon =  None)

# %% [markdown]
# ## Hot nights

# %%
percentile = 90
cdo_command = [
    'cdo', '-O', 'monsum',       # Monthly sum operation
    '-gtc,0',                    # Greater than comparison with 0
    '-abs',                      # Absolute value
    '-gt',                          # Tmin > Tmin_90th
    fpath_tmin+f'{product}_{pfname_tmin}.nc',           # Greater-than operation with percentile file
    f'{fpath_CI}/Preliminary_vars/Tmin_{percentile}thpctl_{ref_period_nm}.nc',  # Percentile file
    #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
    f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount_tmp.nc' # final output
]
subprocess.run(cdo_command, check=True)


cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
    '-setattribute,Hot_nights@long_name=Monthly hot nights,Hot_nights@units=days/month',
    f'-setattribute,Description=Number of days in a month when minimum temperature is exceeding the 90th percentile of the minimum temperature which is estimated using reference period {ref_period_nm_meta}.',
    '-chname,tmin,Hot_nights',  # Rename tmax to hot nights
    f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount_tmp.nc',                   # Input: intermediate output file
    f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount.nc'                   # Output: final file with renamed variable
]
subprocess.run(cdo_command_2, check=True)


os.remove(f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount_tmp.nc')

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
input_file = f'{fpath_CI}/Monthly_Vars/Hot_nights_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/Hot_nights_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/Hot_nights_ann_avg.nc'

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        description_ann = f"Annual average of monthly hot nights. The number of hot nights in a month is when minimum temperature is exceeding the 90th percentile of the minimum temperature which is estimated using reference period {ref_period_nm_meta}.",
                        description_seas = f"Seasonal average of monthly hot nights. The number of hot nights in a month is when minimum temperature is exceeding the 90th percentile of the minimum temperature which is estimated using reference period {ref_period_nm_meta}.", 
                        description_mon =  None)

# %% [markdown]
# ## Cold nights

# %%
percentile = 10
cdo_command = [
    'cdo', '-O', 'monsum',       # Monthly sum operation
    '-gtc,0',                    # Greater than comparison with 0
    '-abs',                      # Absolute value
    '-lt',                          # # Tmin < Tmin_10th
    fpath_tmin+f'{product}_{pfname_tmin}.nc',           # Greater-than operation with percentile file
    f'{fpath_CI}/Preliminary_vars/Tmin_{percentile}thpctl_{ref_period_nm}.nc',  # Percentile file
    #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
    f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount_tmp.nc' # final output
]
subprocess.run(cdo_command, check=True)


cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [
    '-setattribute,Cold_nights@long_name=Monthly cold nights,Cold_nights@units=days/month',
    f'-setattribute,Description=Number of days in a month when minimum temperature is lower than the 10th percentile of the minimum temperature which is estimated using reference period {ref_period_nm_meta}.',
    '-chname,tmin,Cold_nights',  # Rename tmax to Hot_days
    f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount_tmp.nc',                   # Input: intermediate output file
    f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount.nc'                  # Output: final file with renamed variable
]
subprocess.run(cdo_command_2, check=True)

os.remove(f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount_tmp.nc')

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
input_file = f'{fpath_CI}/Monthly_Vars/Cold_nights_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/Cold_nights_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/Cold_nights_ann_avg.nc'

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        description_ann = f"Annual average of monthly cold nights. The number of cold nights in a month is when minimum temperature is lower than the 10th percentile of the minimum temperature which is estimated using reference period {ref_period_nm_meta}.",
                        description_seas = f"Seasonal average of monthly cold nights. The number of cold nights in a month is when minimum temperature is lower than the 10th percentile of the minimum temperature which is estimated using reference period {ref_period_nm_meta}.", 
                        description_mon =  None)

# %% [markdown]
# ## Tropical Nights

# %%
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +[  # Monthly sum operation
                f'-setattribute,TN@long_name=Monthly tropical nights,TN@units=days/month',
                f'-setattribute,Description=Days when minimum temperature does not fall below 20 C.',
                '-gtc,0',  # Greater than comparison
                '-abs',  # Absolute value
                f"-expr,TN = (tmin>20)", # Expression calculation
                fpath_tmin+f'{product}_{pfname_tmin}.nc',  # Input file|
                f'{fpath_CI}/Monthly_Vars/Tropical_Nights_monthlycount.nc' # Output file
    ]
subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
input_file = f'{fpath_CI}/Monthly_Vars/Tropical_Nights_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/Tropical_Nights_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/Tropical_Nights_ann_avg.nc' # if needed

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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

# %% [markdown]
# ## CEI

# %% [markdown]
# Greater than

# %%
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +[  # Monthly sum operation
            f'-setattribute,ppt_gt_1mm@long_name=Monthly climate extreme index,ppt_gt_1mm@units=days/month',
            f'-setattribute,Description=Number of days in a month when precipitation is greater than 1mm.',
            '-gtc,0',  # Greater than comparison
            '-abs',  # Absolute value
            f"-expr,ppt_gt_1mm = ({ppt_varnm}>1)", # Expression calculation
            fpath_ppt+f'{product}_{pfname_ppt}.nc',  # Input file
            f'{fpath_CI}/Monthly_Vars/CEI_PPT_gt1mm_monthlycount.nc' # Output file
        
    ]
subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
input_file = f'{fpath_CI}/Monthly_Vars/CEI_PPT_gt1mm_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/CEI_PPT_gt1mm_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/CEI_PPT_gt1mm_ann_avg.nc' # if needed

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        description_ann = f"Annual average of monthly climate extreme index (CEI). Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is greater than 1mm.",
                        description_seas = f"Seasonal average of monthly climate extreme index. Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is greater than 1mm.",
                        description_mon =  None)

# %% [markdown]
# Less than

# %%
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP +[  # Monthly sum operation
                f'-setattribute,ppt_lt_1mm@long_name=Monthly climate extreme index,ppt_lt_1mm@units=days/month',
                f'-setattribute,Description=Number of days in a month when precipitation is less than 1mm.',
                '-gtc,0',  # Greater than comparison
                '-abs',  # Absolute value
                f"-expr,ppt_lt_1mm = ({ppt_varnm}<1)", # Expression calculation
                fpath_ppt+f'{product}_{pfname_ppt}.nc', # Input file
                f'{fpath_CI}/Monthly_Vars/CEI_PPT_lt1mm_monthlycount.nc' # Output file

]
subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
input_file = f'{fpath_CI}/Monthly_Vars/CEI_PPT_lt1mm_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/CEI_PPT_lt1mm_season_avg.nc' 
out_ann_path = f'{fpath_CI}/Annual_Vars/CEI_PPT_lt1mm_ann_avg.nc' # if needed

f_seasonal_annual_vars(in_file_path = input_file,
                        out_seas_file = out_seas_path, 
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
                        description_ann = f"Annual average of monthly climate extreme index (CEI). Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is less than 1mm.",
                        description_seas = f"Seasonal average of monthly climate extreme index. Here, CEI at monhtly scale is measured as the number of days in a month when precipitation is less than 1mm.",
                        description_mon =  None)

# %% [markdown]
# ## GDD: Growing Degree Days

# %% [markdown]
# Base temperature  <br/>
# Cotton 60 F, 15.6 C  <br/>
# Peanut 56 F 13.3 C  <br/>
# Corn, sweet corn, sorghum, rice, soybeans, beans - 50 F, 10 C  <br/>
# Potato, sunflower 45 F, 7.2 C  <br/>
# Wheat, barley, rye, oats, canola, lettuce - 40 F, 4.4 C  <br/>

# %%
# this code is somehow not resulting in correct values
# base_temp = [15.6, 13.3, 10, 
#              7.2, 4.4]
# c = 0
# base_temp_nm = ['15pt6', '13pt3', '10', 
#              '7pt2', '4pt4']
# for bt in base_temp:
#     cdo_command = [
#         'cdo', '-O', 'monsum',  # Monthly sum operation
#         '-gtc,0',  # Greater than comparison
#         '-abs',  # Absolute value
#         f"-expr,GDD=max(0, ((tmax+tmin)/2) - {bt})",
#         '-merge',
#         f"{fpath_tmax}{product}_{pfname_tmax}.nc",  # Input Tmax file
#         f"{fpath_tmin}{product}_{pfname_tmin}.nc",  # Input Tmin file
#         f'{fpath_CI}/Monthly_Vars/GDD_monthlycount_BT_{base_temp_nm[c]}C.nc'  # Output file for GDD
#     ]
#     c += 1

#     # Execute the command
#     subprocess.run(cdo_command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


# %%
base_temp = [15.6, 13.3, 10, 
             7.2, 4.4]
c = 0
base_temp_nm = ['15pt6', '13pt3', '10', 
             '7pt2', '4pt4']

attr_description = ['specific for cotton',
                    'specific for peanuts',
                    'specific for corn-sweetcorn-sorghum-rice-soybeans-beans',
                    'specific for potato and sunflower',
                    'specific for wheat-barley-rye-oats-canola-lettuce']

for bt in base_temp:
    cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [ # Monthly sum operation
        f'-setattribute,GDD_{base_temp_nm[c]}@long_name=Monthly growing degree days w/ base temperature {bt}C,GDD_{base_temp_nm[c]}@units=days/month',
        f'-setattribute,Description=GDD measures the extent of heat that has accumulated over a period of time. This GDD is {attr_description[c]}.',
        '-gtc,0',  # Greater than comparison
        '-abs',  # Absolute value
        f"-expr,GDD_{base_temp_nm[c]}=max(0, tmean - {bt})",
        #'-merge',
        #f"{fpath_tmax}{product}_{pfname_tmax}.nc",  # Input Tmax file
        #f"{fpath_tmin}{product}_{pfname_tmin}.nc",  # Input Tmin file
        f'{fpath_CI}/Preliminary_vars/Tmean_daily_{NRP}.nc', # Input file
        f'{fpath_CI}/Monthly_Vars/GDD_BT_{base_temp_nm[c]}C_monthlycount.nc'  # Output file for GDD
    ]
    # Execute the command
    subprocess.run(cdo_command, check=True)#, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    c += 1

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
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
                            out_seas_file = out_seas_path, 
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


# %% [markdown]
# ## Heat/Cold wave -- RUN a separate parallel code

# %% [markdown]
# ## Cooling degree days

# %%
thr = 18.3
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [  # Monthly sum operation
        f'-setattribute,CDD@long_name=Monthly cooling degree days w/ threshold temperature {thr}C,CDD@units=days/month',
        f'-setattribute,Description=CDD quantifies the energy requirements for residential cooling. It is defined as the number of degrees (in degree Celsius C) to be cooled above a given threshold.',
        '-gtc,0',  # Greater than comparison
        '-abs',  # Absolute value
       f"-expr,CDD=max(tmean-{thr},0)", # Expression calculation
       f'{fpath_CI}/Preliminary_vars/Tmean_daily_{NRP}.nc', # Input file
        f'{fpath_CI}/Monthly_Vars/CDD_monthlycount.nc' # Output file
        
    ]
subprocess.run(cdo_command, check=True)


# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/CDD_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/CDD_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/CDD_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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


# %% [markdown]
# ## Heating degree days

# %%
thr = 18.3
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [  # Monthly sum operation
        f'-setattribute,HDD@long_name=Monthly heating degree days w/ threshold temperature {thr}C,HDD@units=days/month',
        f'-setattribute,Description=HDD quantifies the energy requirements for residential heating. Defined as the number of degrees (in degree Celsius C) to be heated below a given threshold.',
        '-gtc,0',  # Greater than comparison
        '-abs',  # Absolute value
       f"-expr,HDD=max({thr}-tmean,0)", # Expression calculation
       f'{fpath_CI}/Preliminary_vars/Tmean_daily_{NRP}.nc', # Input file
        f'{fpath_CI}/Monthly_Vars/HDD_monthlycount.nc' # Output file
        
    ]
subprocess.run(cdo_command, check=True)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/HDD_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/HDD_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/HDD_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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



# %% [markdown]
# ## Potential Evapotranspitation (PET)

# %%
input_file = f"{fpath_CI}/Preliminary_vars/Tmean_monthlyavg_wUnitnDimreorder_{NRP}.nc" 
# using entire period otherwise PET will be calculated for reference period only
output_file = f"{fpath_CI}/Preliminary_vars/pet_tmp"
# this is used for SPEI and SPI

command = [
    "process_climate_indices",
    "--index", "pet",
    "--periodicity", "monthly",
    "--netcdf_temp", input_file,
    "--var_name_temp", "tmean_avg",
    "--output_file_base", output_file,
    "--multiprocessing", "all_but_one"
]

result = subprocess.run(command, capture_output=True, text=True)


# %%
## the above process needs PET in lat, lon, time -- but we need in time, lat lon
final_file = f'{fpath_CI}/Preliminary_vars/pet_tmp_pet_thornthwaite.nc'
ds = xr.open_dataset(final_file)

# Reorder dimensions
ds['pet_thornthwaite'] = ds['pet_thornthwaite'].transpose('time', 'lat', 'lon')

# Save the reordered dataset
ds.to_netcdf(f'{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp.nc')

# %%

cdo_command = ['cdo', '-L',
               'setmissval,-9999',
                '-setmissval,nan',
                f'{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp.nc',
                f'{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp1.nc']
subprocess.run(cdo_command)

# %%
# adding attributes
cdo_command = ['cdo', '-O','--no_history'] + general_metainfo_NRP + [  # Monthly sum operation
        f'-setattribute,pet_thornthwaite@long_name=Monthly potential evapotranspiration,pet_thornthwaite@units=mm/month',
        f'-setattribute,Description=PET is the amount of water that would evaporate and transpire from a surface if there was enough water available. Estimated using Thornthwaite equation.',
        f"{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp1.nc", # Input file
        f'{fpath_CI}/Monthly_Vars/PET_thornthwaite_monthly_avg.nc',#Monthly_wUnitnDimreorder_pet_thornthwaite.nc' # Output file
    ]
subprocess.run(cdo_command, capture_output=True, text=True)


# %%
try: 
    os.remove(f"{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp.nc")
except:
    print('files do not exist')

try: 
    os.remove(f"{fpath_CI}/Monthly_Vars/Monthly_pet_thornthwaite_mm_tmp1.nc")
except:
    print('files do not exist')

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/PET_thornthwaite_monthly_avg.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/PET_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/PET_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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



# %%
#cdo -expr,"CMI=((P<PET)*((P/PET)-1)) + ((P>=PET)*(1-(PET/P)))" -merge P_file.nc PET_file.nc output_CMI.nc
input_P = f'{fpath_CI}/Preliminary_vars/PPT_monthlyavg_{NRP}.nc'
input_PET = f'{fpath_CI}/Monthly_Vars/PET_thornthwaite_monthly_avg.nc'
output_file = f'{fpath_CI}/Monthly_Vars/CMI_monthlyavg.nc'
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

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/CMI_monthlyavg.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/CMI_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/CMI_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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



# %% [markdown]
# ## Precipitation related Index

# %% [markdown]
# ###  Wet days
# ppt > 1 mm

# %%
cdo_command = ['cdo', '--no_history', 'monsum'] + general_metainfo_NRP + [  # Monthly sum operation
        f'-setattribute,WD@long_name=Monthly wet days,WD@units=days/month',
        f'-setattribute,Description=Days in a month when precipitation is greater than 1 mm.',
        '-gtc,0',  # Greater than comparison
        '-abs',  # Absolute value
        f"-expr,WD = ({ppt_varnm}>1)", # Expression calculation
        fpath_ppt+f'{product}_{pfname_ppt}.nc',  # Input file
        f'{fpath_CI}/Monthly_Vars/Wet_days_monthlycount.nc' # Output file

]
subprocess.run(cdo_command, check=True)


# %% [markdown]
# #### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/Wet_days_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/Wet_days_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/Wet_days_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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



# %% [markdown]
# ### Precipitation from extremes

# %%
percentile = 90
cdo_command = [
    'cdo', '-O', 'monsum',       # Monthly sum operation
    '-gtc,0',                    # Greater than comparison with 0
    '-abs',                      # Absolute value
    '-gt', # ppt > ppt_90th_ref
    fpath_ppt+f'{product}_{pfname_ppt}.nc',           # Greater-than operation with percentile file
    f'{fpath_CI}/Preliminary_vars/PPT_{percentile}thpctl_{ref_period_nm}.nc',  # Percentile file
    f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount_tmp.nc'      # Final output file
]
subprocess.run(cdo_command, check=True)

cdo_command_2 = ['cdo', '--no_history'] + general_metainfo_NRP + [  # Monthly sum operation
        f'-setattribute,PPTE@long_name=Days in a month with extreme precipitation,PPTE@units=days/month',
        f'-setattribute,Description=Days in a month when precipitation is greater than 90th percentile of precipitation which is estimated using reference period {ref_period_nm_meta}.', 
        f'-chname,{ppt_varnm},PPTE',  # Rename tmax to Hot_days
    f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount_tmp.nc',                   # Input: intermediate output file
    f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount.nc'                   # Output: final file with renamed variable
]
subprocess.run(cdo_command_2, check=True)

os.remove(f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount_tmp.nc')

# %% [markdown]
# #### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/PPTextremes_monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/PPTextremes_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/PPTextremes_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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
                    description_ann = f"Annual average of monthly precipitation from extremes (PPTE). Here monthly PPTE is days in a month when precipitation is greater than 90th percentile of precipitation which is estimated using reference period {ref_period_nm_meta}.",
                    description_seas = f"Seasonal average of monthly precipitation from extremes (PPTE). Here monthly PPTE is days in a month when precipitation is greater than 90th percentile of precipitation which is estimated using reference period {ref_period_nm_meta}.",
                    description_mon =  None)



# %% [markdown]
# ### Precipitation from extremes amount

# %%
# percentile = 90
# cdo_command = [
#     'cdo', '-O', 
#     '-div',
#     '-monsum',  # Conditional operation
#     '-gt',  # Subtraction to get values above threshold
#     f'{fpath_ppt}{product}_{pfname_ppt}.nc',  # Input precipitation file
#     f'{fpath_CI}/Preliminary_vars/PPT_{percentile}thpctl_{ref_period_nm}.nc',  # 90th percentile file
#      f'{fpath_CI}/Preliminary_vars/PPT_monthlytotal.nc',  # Input precipitation file (for total sum)
#     f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio.nc'  # Output file
# ]
# subprocess.run(cdo_command, check=True)



# %%

# Step 1: Perform the -gt operation (Create Binary Mask)
cdo_command1 = [
    'cdo', '-O', '-gt',
    f'{fpath_ppt}{product}_{pfname_ppt}.nc',  # Input PPT file
    f'{fpath_CI}/Preliminary_vars/PPT_{percentile}thpctl_{ref_period_nm}.nc',  # Threshold file
    f'{fpath_CI}/Preliminary_vars/PPT_above_threshold_mask.nc'  # Output binary mask file
]
subprocess.run(cdo_command1, check=True)

# Step 2: Multiply Mask by Original PPT Data
cdo_command2 = [
    'cdo', '-O', '-mul',
    f'{fpath_ppt}{product}_{pfname_ppt}.nc',  # Original PPT values
    f'{fpath_CI}/Preliminary_vars/PPT_above_threshold_mask.nc',  # Binary Mask
    f'{fpath_CI}/Preliminary_vars/PPT_above_threshold.nc'  # Result with actual PPT values
]
subprocess.run(cdo_command2, check=True)

# Step 3: Perform the -monsum operation (Sum Actual PPT Values)
cdo_command3 = [
    'cdo', '-O', '-monsum',
    f'{fpath_CI}/Preliminary_vars/PPT_above_threshold.nc',
    f'{fpath_CI}/Preliminary_vars/PPT_above_threshold_monsum.nc'
]
subprocess.run(cdo_command3, check=True)

# Step 4: Perform the final -div operation
cdo_command4 = [
    'cdo', '-O', '-div',
    f'{fpath_CI}/Preliminary_vars/PPT_above_threshold_monsum.nc',
    f'{fpath_CI}/Preliminary_vars/PPT_monthlytotal.nc',
    f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio_tmp.nc'
]
subprocess.run(cdo_command4, check=True)




# %%
## step 5: adding attributes
cdo_command5 = ['cdo', '--no_history'] + general_metainfo_NRP + [
        f'-setattribute,PPTE_r@long_name=Monthly precipitation from extremes ratio,PPTE_r@units=None',
        f'-setattribute,Description=Ratio of precipitation on days in a month when daily precipitation exceeds the 90th percentile of precipitation to the total monthly precipitation. The percentile is based on the period of {ref_period_nm_meta}. Mathematically sum(daily precipitation [daily precipitation > 90th_percentile of ppt])/total monthly precipitation.', 
        f'-chname,{ppt_varnm},PPTE_r',  # Rename tmax to Hot_days
        f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio_tmp.nc',
        f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio.nc'
]
subprocess.run(cdo_command5, check=True)


# %%

# Define the file paths
file1 = f'{fpath_CI}/Preliminary_vars/PPT_above_threshold.nc'
file2 = f'{fpath_CI}/Preliminary_vars/PPT_above_threshold_monsum.nc'
file3 = f'{fpath_CI}/Preliminary_vars/PPT_above_threshold_mask.nc'
file4 = f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio_tmp.nc'

# Remove the files
for file in [file1, file2, file3, file4]:
    if os.path.exists(file):
        os.remove(file)
        print(f"Removed: {file}")
    else:
        print(f"File not found: {file}")

# %% [markdown]
# #### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/PPTfrom_extremes_monthlyratio.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/PPTfromextremes_season_avg.nc'
out_ann_path = f'{fpath_CI}/Annual_Vars/PPTfromextremes_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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
                    description_ann = f"Annual average of monthly precipitation from extremes ratio (PPTE_r). At a monthly scale PPTE_r is equal to the raito of the sum of precipitation amount when daily precipitation exceeds the 90th percentile of precipitation to the total monthly precipitation. The percentile is based on the period of {ref_period_nm_meta}. Mathematically sum(daily precipitation [daily precipitation > 90th_percentile of ppt])/total monthly precipitation.",
                    description_seas = f"Seasonal average of monthly precipitation from extremes ratio (PPTE_r). At a monthly scale PPTE_r is equal to the raito of the sum of precipitation amount when daily precipitation exceeds the 90th percentile of precipitation to the total monthly precipitation. The percentile is based on the period of {ref_period_nm_meta}. Mathematically sum(daily precipitation [daily precipitation > 90th_percentile of ppt])/total monthly precipitation.",
                    description_mon =  None)



# %% [markdown]
# ### Consecutive dry days

# %%
# # Define the input and output file paths
# rrfile = fpath_ppt+f'{product}_{pfname_ppt}.nc'
# ofile = f'{fpath_CI}/Monthly_Vars/ConsecDD_monthlycount.nc' 

# # Construct the CDO command
# cdo_command = ["cdo", "eca_cdd", rrfile, ofile]

# # Run the CDO command using subprocess
# try:
#     subprocess.run(cdo_command, check=True)
#     print(f"Successfully calculated CDD. Output saved to {ofile}")
# except subprocess.CalledProcessError as e:
#     print(f"An error occurred while running CDO: {e}")

# %% [markdown]
# #### Monthly

# %%
# Input and output file paths
rrfile = fpath_ppt+f'{product}_{pfname_ppt}.nc'
ofile =  f'{fpath_CI}/Monthly_Vars/ConsecDD_monthlycount_tmp.nc' 

try:
    os.mkdir('Output/temp_files/')
    print('folder exist')
except:
    print('error')
# Split the input file into yearly files
split_command = f"cdo splityearmon {rrfile} Output/temp_files/temp_year"
subprocess.call(split_command, shell=True)

yearly_files = [f for f in os.listdir("Output/temp_files") if f.startswith("temp_year")]

# Apply eca_cdd to each month file
for year_file in yearly_files:
    year_output = f"Output/temp_files/temp_cdd_{year_file}"
    cdd_command = f"cdo eca_cdd Output/temp_files/{year_file} {year_output}"
    subprocess.call(cdd_command, shell=True)

# Merge the yearly CDD files
merge_command = f"cdo mergetime Output/temp_files/temp_cdd_* {ofile}"
subprocess.call(merge_command, shell=True)

# adding attributes
cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
            f'-setattribute,Description=Largest number of consecutive days where precipitation is less than 1 mm is counted. Additional output variable includes the number of dry periods of more than 5 days.', 
            ofile,
            f'{fpath_CI}/Monthly_Vars/ConsecDD_monthlycount.nc' 
]
subprocess.run(cdo_command)
# Clean up temporary files
cleanup_command = "rm Output/temp_files/temp_year* Output/temp_files/temp_cdd_*"
subprocess.call(cleanup_command, shell=True)

cleanup_command = "rm Output/temp_files/temp_year* Output/temp_files/temp_year*"
subprocess.call(cleanup_command, shell=True)

os.remove(ofile)

# %% [markdown]
# #### Annual

# %%
# Input and output file paths
rrfile = fpath_ppt+f'{product}_{pfname_ppt}.nc'
ofile =  f'{fpath_CI}/Annual_Vars/ConsecDD_ann_avg_tmp.nc' 

try:
    os.mkdir('Output/temp_files/')
    print('folder exist')
except:
    print('error')
# Split the input file into yearly files
split_command = f"cdo splityear {rrfile} Output/temp_files/temp_year"
subprocess.call(split_command, shell=True)

yearly_files = [f for f in os.listdir("Output/temp_files") if f.startswith("temp_year")]

# Apply eca_cdd to each month file
for year_file in yearly_files:
    year_output = f"Output/temp_files/temp_cdd_{year_file}"
    cdd_command = f"cdo eca_cdd Output/temp_files/{year_file} {year_output}"
    subprocess.call(cdd_command, shell=True)


# Merge the yearly CDD files
merge_command = f"cdo mergetime Output/temp_files/temp_cdd_* {ofile}"
subprocess.call(merge_command, shell=True)

## adding attributes
cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
            f'-setattribute,Description=Largest number of consecutive days where precipitation is less than 1 mm is counted. Additional output variable includes the number of dry periods of more than 5 days.', 
            ofile,
            f'{fpath_CI}/Annual_Vars/ConsecDD_ann_avg.nc' 
]
subprocess.run(cdo_command)

# Clean up temporary files
cleanup_command = "rm Output/temp_files/temp_year* Output/temp_files/temp_cdd_*"
subprocess.call(cleanup_command, shell=True)

os.remove(ofile)

# %% [markdown]
# #### Seasonal

# %%
import os
import subprocess

# Input and output file paths
rrfile = fpath_ppt + f'{product}_{pfname_ppt}.nc'
ofile = f'{fpath_CI}/Seasonal_Vars/ConsecDD_seasonalcount_tmp.nc'

seasons = ['DJF', 'MAM', 'JJA', 'SON']
season_months = {'DJF': [12, 1, 2], 'MAM': [3, 4, 5], 'JJA': [6, 7, 8], 'SON': [9, 10, 11]}

try:
    cleanup_command = "rm Output/temp_files/temp_year*.nc Output/temp_files/temp_*.nc"
    subprocess.call(cleanup_command, shell=True)
    os.makedirs('Output/temp_files/', exist_ok=True)
    print('Temporary folder created or already exists')
except Exception as e:
    print(f'Error creating temporary folder: {e}')

# Generate new yearly files
split_command = f"cdo splityear {rrfile} Output/temp_files/temp_year"
subprocess.call(split_command, shell=True)

yearly_files = sorted([f for f in os.listdir("Output/temp_files") if f.startswith("temp_year")])

for year_file in yearly_files:
    year = year_file.split("_")[-1].split(".")[0]
    
    # Split each year file into monthly files
    split_month_command = f"cdo splitmon Output/temp_files/{year_file} Output/temp_files/temp_month_{year}"
    subprocess.call(split_month_command, shell=True)
    
    for season in seasons:
        # Select and merge months for each season
        season_files = [f"Output/temp_files/temp_month_{year}{month:02d}.nc" for month in season_months[season]]
        season_merged = f"Output/temp_files/temp_season_{season}_{year}.nc"
        merge_command = f"cdo mergetime {' '.join(season_files)} {season_merged}"
        subprocess.call(merge_command, shell=True)

        # Apply eca_cdd to the seasonal file
        season_output = f"Output/temp_files/temp_cdd_{season}_{year}.nc"
        cdd_command = f"cdo eca_cdd {season_merged} {season_output}"
        subprocess.call(cdd_command, shell=True)

    #print(f"Processed year {year}")

    # Clean up temporary monthly and seasonal files for this year
    cleanup_command = f"rm Output/temp_files/temp_month_{year}*.nc Output/temp_files/temp_season_*_{year}.nc"
    subprocess.call(cleanup_command, shell=True)

# Merge all seasonal CDD files
merge_command = f"cdo mergetime Output/temp_files/temp_cdd_* {ofile}"
subprocess.call(merge_command, shell=True)


## adding attributes
cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
            f'-setattribute,Description=Largest number of consecutive days where precipitation is less than 1 mm is counted. Additional output variable includes the number of dry periods of more than 5 days.', 
            ofile,
            f'{fpath_CI}/Seasonal_Vars/ConsecDD_seasonalcount.nc' 
]
subprocess.run(cdo_command)

# Clean up temporary files
cleanup_command = "rm Output/temp_files/temp_year*.nc Output/temp_files/temp_cdd_*.nc"
subprocess.call(cleanup_command, shell=True)

print("Seasonal CDD calculation completed and merged")

# remove temporary file
os.remove(ofile)

# %% [markdown]
# ### Consecutive wet days

# %%
# # Define the input and output file paths
# rrfile = fpath_ppt+f'{product}_{pfname_ppt}.nc'
# ofile = f'{fpath_CI}/Monthly_Vars/ConsecWD_monthlycount.nc' 

# # Construct the CDO command
# cdo_command = ["cdo", "eca_cwd", rrfile, ofile]

# # Run the CDO command using subprocess
# try:
#     subprocess.run(cdo_command, check=True)
#     print(f"Successfully calculated CDD. Output saved to {ofile}")
# except subprocess.CalledProcessError as e:
#     print(f"An error occurred while running CDO: {e}")

# %% [markdown]
# #### Monthly

# %%
# Input and output file paths
rrfile = fpath_ppt+f'{product}_{pfname_ppt}.nc'
ofile =  f'{fpath_CI}/Monthly_Vars/ConsecWD_monthlycount_tmp.nc' 

cleanup_command = "rm Output/temp_files/temp_*.nc"# Output/temp_files/*"
subprocess.call(cleanup_command, shell=True)

cleanup_command = f"rm {ofile}"
subprocess.call(cleanup_command, shell=True)
# Split the input file into yearly files
split_command = f"cdo splityearmon {rrfile} Output/temp_files/temp_year"
subprocess.call(split_command, shell=True)

yearly_files = [f for f in os.listdir("Output/temp_files") if f.startswith("temp_year")]

# Apply eca_cdd to each month file
for year_file in yearly_files:
    year_output = f"Output/temp_files/temp_cwd_{year_file}"
    cdd_command = f"cdo eca_cwd Output/temp_files/{year_file} {year_output}"
    subprocess.call(cdd_command, shell=True)

# Merge the yearly CDD files
merge_command = f"cdo mergetime Output/temp_files/temp_cwd_* {ofile}"
subprocess.call(merge_command, shell=True)

## adding attributes
cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
            f'-setattribute,Description=Largest number of consecutive days where precipitation is greater than 1 mm is counted. Additional output variable includes the number of wet periods of more than 5 days.', 
            ofile,
            f'{fpath_CI}/Monthly_Vars/ConsecWD_monthlycount.nc' 
]
subprocess.run(cdo_command)
# Clean up temporary files
cleanup_command = "rm Output/temp_files/temp_year* Output/temp_files/*"
subprocess.call(cleanup_command, shell=True)

os.remove(ofile)

# %% [markdown]
# #### Annual

# %%
# Input and output file paths
rrfile = fpath_ppt+f'{product}_{pfname_ppt}.nc'
ofile =  f'{fpath_CI}/Annual_Vars/ConsecWD_ann_avg_tmp.nc' 

cleanup_command = "rm Output/temp_files/temp_*.nc"# Output/temp_files/*"
subprocess.call(cleanup_command, shell=True)
# Split the input file into yearly files
split_command = f"cdo splityear {rrfile} Output/temp_files/temp_year"
subprocess.call(split_command, shell=True)

yearly_files = [f for f in os.listdir("Output/temp_files") if f.startswith("temp_year")]

# Apply eca_cdd to each month file
for year_file in yearly_files:
    year_output = f"Output/temp_files/temp_cwd_{year_file}"
    cdd_command = f"cdo eca_cwd Output/temp_files/{year_file} {year_output}"
    subprocess.call(cdd_command, shell=True)

# Merge the yearly CDD files
merge_command = f"cdo mergetime Output/temp_files/temp_cwd_* {ofile}"
subprocess.call(merge_command, shell=True)

## adding attributes
cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
            f'-setattribute,Description=Largest number of consecutive days where precipitation is greater than 1 mm is counted. Additional output variable includes the number of wet periods of more than 5 days.', 
            ofile,
            f'{fpath_CI}/Annual_Vars/ConsecWD_ann_avg.nc' 
]
subprocess.run(cdo_command)
# Clean up temporary files
cleanup_command = "rm Output/temp_files/temp_year* Output/temp_files/temp_cwd_*"
subprocess.call(cleanup_command, shell=True)

os.remove(ofile)

# %% [markdown]
# #### Seasonal

# %%
import os
import subprocess

# Input and output file paths
rrfile = fpath_ppt + f'{product}_{pfname_ppt}.nc'
ofile = f'{fpath_CI}/Seasonal_Vars/ConsecWD_seasonalcount_tmp.nc'

seasons = ['DJF', 'MAM', 'JJA', 'SON']
season_months = {'DJF': [12, 1, 2], 'MAM': [3, 4, 5], 'JJA': [6, 7, 8], 'SON': [9, 10, 11]}

try:
    cleanup_command = "rm Output/temp_files/temp_*.nc Output/temp_files/*"
    subprocess.call(cleanup_command, shell=True)
    # os.makedirs('Output/temp_files/', exist_ok=True)
    # print('Temporary folder created or already exists')
except Exception as e:
    print(f'Error creating temporary folder: {e}')

# Generate new yearly files
split_command = f"cdo splityear {rrfile} Output/temp_files/temp_year"
subprocess.call(split_command, shell=True)

yearly_files = sorted([f for f in os.listdir("Output/temp_files") if f.startswith("temp_year")])

for year_file in yearly_files:
    year = year_file.split("_")[-1].split(".")[0]
    
    # Split each year file into monthly files
    split_month_command = f"cdo splitmon Output/temp_files/{year_file} Output/temp_files/temp_month_{year}"
    subprocess.call(split_month_command, shell=True)
    
    for season in seasons:
        # Select and merge months for each season
        season_files = [f"Output/temp_files/temp_month_{year}{month:02d}.nc" for month in season_months[season]]
        season_merged = f"Output/temp_files/temp_season_{season}_{year}.nc"
        merge_command = f"cdo mergetime {' '.join(season_files)} {season_merged}"
        subprocess.call(merge_command, shell=True)

        # Apply eca_cdd to the seasonal file
        season_output = f"Output/temp_files/temp_cwd_{season}_{year}.nc"
        cdd_command = f"cdo eca_cwd {season_merged} {season_output}"
        subprocess.call(cdd_command, shell=True)

    #print(f"Processed year {year}")

    # Clean up temporary monthly and seasonal files for this year
    cleanup_command = f"rm Output/temp_files/temp_month_{year}*.nc Output/temp_files/temp_season_*_{year}.nc"
    subprocess.call(cleanup_command, shell=True)

# Merge all seasonal CDD files
merge_command = f"cdo mergetime Output/temp_files/temp_cwd_* {ofile}"
subprocess.call(merge_command, shell=True)

## adding attributes
cdo_command = ['cdo','--no_history'] + general_metainfo_NRP + [
            f'-setattribute,Description=Largest number of consecutive days where precipitation is greater than 1 mm is counted. Additional output variable includes the number of wet periods of more than 5 days.', 
            ofile,
            f'{fpath_CI}/Seasonal_Vars/ConsecWD_seasonalcount.nc' 
]
subprocess.run(cdo_command)

# Clean up temporary files
cleanup_command = "rm Output/temp_files/temp_*.nc Output/temp_files/temp_cwd_*.nc"
subprocess.call(cleanup_command, shell=True)
# Clean up temporary files
cleanup_command1 = f"rm {ofile}"
subprocess.call(cleanup_command, shell=True)

print("Seasonal CWD calculation completed and merged")


# %% [markdown]
# ### Max Precipitation

# %% [markdown]
# #### Monthly

# %%
input_file = fpath_ppt+f'{product}_{pfname_ppt}.nc'
output_file = f"{fpath_CI}/Monthly_Vars/Max_precipitation_monthly.nc"

# cdo_command = f"cdo --no_history monmax {input_file} {output_file}"
cdo_command = ['cdo', '--no_history', 'monmax'] + general_metainfo_NRP + [
                f'-setattribute,max_ppt@long_name=Monthly maximum precipitation,max_ppt@units=mm/month,frequency=mon',
                f'-setattribute,Description=Maximum daily precipitation in a month.',
                f'-chname,{ppt_varnm},max_ppt',  # Rename variable from old_var_name to new_var_name
                 input_file,
                 output_file]
subprocess.run(cdo_command)
# try:
#     result = subprocess.run(cdo_command, shell=True, check=True, capture_output=True, text=True)
#     print("Command executed successfully.")
#     print("Output:", result.stdout)
# except subprocess.CalledProcessError as e:
#     print(f"Command failed with return code {e.returncode}")
#     print("Error output:", e.stderr)

# %%
input_file = fpath_ppt+f'{product}_{pfname_ppt}.nc'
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
              # Rename variable from old_var_name to new_var_name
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
# output=f"{fpath_CI}/Seasonal_Vars/Max_precipitation_seasonal.nc"
# cdo_seas_max = ['cdo', '--no_history', 'seasmax'] + general_metainfo_NRP + [
#                 f'-setattribute,max_ppt@long_name=Season maximum precipitation,max_ppt@units=mm/season,frequency=year',
#                 f'-setattribute,Description=Maximum daily precipitation in a season.',
#                 f'-chname,{ppt_varnm},max_ppt',  # Rename variable from old_var_name to new_var_name
#                  input_file,
#                  output_file]
# subprocess.run(cdo_seas_max)

# %% [markdown]
# ### Days with at least 25 mm precipitation

# %%
# Define input and output files
# input_file = fpath_ppt+f'{product}_{pfname_ppt}.nc'
# temp_file = f"{fpath_CI}/Monthly_Vars/temp_daily_count.nc"
# output_file = f"{fpath_CI}/Monthly_Vars/PPT_gt25mm_monthlycount.nc"

# # CDO commands
# cmd1 = f"cdo eca_pd,25 {input_file} {temp_file}"
# cmd2 = f"cdo monsum {temp_file} {output_file}"

# try:
#     # Step 1: Count days with >= 25mm precipitation
#     result1 = subprocess.run(cmd1, shell=True, check=True, capture_output=True, text=True)
#     print("Step 1 executed successfully.")
    
#     # Step 2: Sum the counts for each month
#     result2 = subprocess.run(cmd2, shell=True, check=True, capture_output=True, text=True)
#     print("Step 2 executed successfully.")
    
#     print("Processing complete. Output file:", output_file)

# except subprocess.CalledProcessError as e:
#     print(f"Command failed with return code {e.returncode}")
#     print("Error output:", e.stderr)

# finally:
#     # Clean up temporary file
#     if os.path.exists(temp_file):
#         os.remove(temp_file)
#         print("Temporary file removed.")

# %%
# Set the precipitation threshold (25 mm)
threshold = 25

# Create a mask for days with precipitation >= 25 mm
mask = cdo.gec(f"{threshold}", input=input_file, output="precip_mask.nc")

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
os.remove("precip_mask.nc")

# %% [markdown]
# ### Driest and wettest month [rank the month based on ppt]

# %%
import glob

# Input file path (monthly total precipitation)
input_file = f"{fpath_CI}/Preliminary_vars/PPT_monthlytotal.nc"
df_ms = xr.open_dataset(input_file)
# Output directory
output_dir = f"{fpath_CI}/Annual_Vars/"
output_dir_tmp = 'Output/temp_files/'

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


# %%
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


# %% [markdown]
# ## SPEI
# https://climate-indices.readthedocs.io/en/latest/ <br/>
# https://pypi.org/project/spei/

# %%
# Define the output directory
# Define the output directory
input_P = f'{fpath_CI}/Preliminary_vars/PPT_monthlyavg_wUnitnDimreorder_{NRP}.nc'
input_PET = f'{fpath_CI}/Preliminary_vars/pet_tmp_pet_thornthwaite.nc'

out_dir = f"{fpath_CI}/Monthly_Vars/SPEI"

# Ensure the output directory exists
os.makedirs(out_dir, exist_ok=True)
mn = ['4','1','3']
for m in mn:
    # Define the command and its arguments as a list
    command = [
        "process_climate_indices",
        "--index", "spei",
        "--periodicity", "monthly",
        "--netcdf_precip", input_P,
        "--var_name_precip", ppt_varnm,
        "--netcdf_pet", input_PET,
        "--var_name_pet", "pet_thornthwaite",
        "--output_file_base", os.path.join(out_dir, product),
        "--scales", f"{m}",#"1", "3", # 4 months is for Agriculture
        "--calibration_start_year", "1981",
        "--calibration_end_year", "2014",
        "--multiprocessing", "all"
    ]

    # Run the command
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        print("Command executed successfully")
        print("Output:", result.stdout)
    except subprocess.CalledProcessError as e:
        print("An error occurred while executing the command")
        print("Error output:", e.stderr)

# %% [markdown]
# ### Reshaping the SPEI

# %%
mn = ['01','03','04']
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
        df_spei = xr.open_dataset(f'{out_dir}/{product}_spei_{d}_{m}.nc')
        # this is the shape of file: (621, 1405, 468), I want it to be converted to (468, 621, 1405)
        # Reorder dimensions
        df_spei[f'spei_{d}_{m}'] = df_spei[f'spei_{d}_{m}'].transpose('time', 'lat', 'lon')

        # Save the reordered dataset
        out_tmp_path = f'{fpath_CI}/Monthly_Vars/SPEI/reshaped_vars/{product}_spei_{d}_{m}_rshp_tmp.nc'
        df_spei.to_netcdf(out_tmp_path)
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


# %% [markdown]
# ### SPEI to count

# %% [markdown]
# Percentile will be used to linearize the values where low value and convert them into count by using percentiles 90 and 10.
# 

# %%
mn = ['01','03', '04']
dist_m = ['gamma','pearson']
out_dir = f"{fpath_CI}/Monthly_Vars/SPEI"

try:
    # Find all files that start with 's_' in the directory
    files_to_remove = glob.glob(os.path.join(out_dir, 'SPEI_*'))
    # Loop through the files and remove them
    for file in files_to_remove:
        os.remove(file)
        print(f"Removed: {file}")
except:
    print('all clear')

for m in mn:
    for d in dist_m:
        df_spei_p = xr.open_dataset(f'{out_dir}/reshaped_vars/{product}_spei_{d}_{m}_rshp.nc')
        # estimate 90th percentile of absolute values
        # reference period is 1995-2014 as per IPCC 
        data_subset = df_spei_p.sel(time=ref_period_yr)
        data_subset_abs = np.abs(df_spei_p)
        percentile = 90  # Adjust as needed
        threshold = data_subset_abs.quantile(percentile/100, dim='time')

        # count the number of days when the values are above this threshold; this will give a binary matrix for each year like 1 when SPEI > SPEI_90th, otherwise 0 for that month
        # Create a binary mask: 1 for values above threshold, 0 otherwise
        binary_mask = xr.where(np.isnan(data_subset_abs), np.nan,(data_subset_abs > threshold).astype(float))
        binary_mask = binary_mask.drop_vars('quantile')

        # Save data_subset_abs as NetCDF
        out_tmp_path = f'{out_dir}/SPEI_abs_{d}_{m}_tmp.nc'
        data_subset_abs.to_netcdf(out_tmp_path)

        
        # # removing nans
        out_tmp1_path = f'{out_dir}/SPEI_abs_{d}_{m}_tmp1.nc'
        cdo_command = ['cdo', '-L',
               'setmissval,-9999',
                '-setmissval,nan',
                out_tmp_path,
                out_tmp1_path]
        subprocess.run(cdo_command)

        # # adding attributes
        out_final_path = f'{out_dir}/SPEI_abs_{d}_{m}.nc'
        cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP + [
                f'-setattribute,spei_{d}_{m}@units=days/month,frequency=mon',
                out_tmp1_path,      
                out_final_path, 
            ]
        subprocess.run(cdo_command, check=True)
        
        os.remove(out_tmp_path)
        os.remove(out_tmp1_path)

        ## to find which months have been extreme use binary file
        # Save binary_mask as NetCDF
        # binary_mask.to_netcdf(f'{out_dir}/SPEI_binary_mask_{d}_{m}_tmp.nc')
        out_tmp_b_path = f'{out_dir}/SPEI_binary_mask_{d}_{m}_tmp.nc'
        binary_mask.to_netcdf(out_tmp_b_path)
        
        # # removing nans
        out_tmp1_b_path = f'{out_dir}/SPEI_binary_mask_{d}_{m}_tmp1.nc'
        cdo_command = ['cdo', '-L',
               'setmissval,-9999',
                '-setmissval,nan',
                out_tmp_b_path,
                out_tmp1_b_path]
        subprocess.run(cdo_command)

        # # adding attributess
        out_final_b_path = f'{out_dir}/SPEI_monthlybinary_{d}_{m}.nc'
        cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP + [
                f'-setattribute,spei_{d}_{m}@units=None,frequency=mon',
                f'-setattribute,Description=Monthly binary (0 or 1) values. 1: abs(SPEI)>90th percentile of abs(SPEI) and 0: otherwise.',
                out_tmp1_b_path,      
                out_final_b_path, 
            ]
        subprocess.run(cdo_command, check=True)
        
        os.remove(out_tmp_b_path)
        os.remove(out_tmp1_b_path)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# mn = ['01','03', '04']
# dist_m = ['gamma','pearson']

# for m in mn:
#     for d in dist_m:
#         f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/SPEI/SPEI_abs_{d}_{m}.nc',
#                             out_seas_file = f'{fpath_CI}/Seasonal_Vars/SPEI_{d}_{m}_season_avg.nc', 
#                             out_ann_path = f'{fpath_CI}/Annual_Vars/SPEI_{d}_{m}_ann_avg.nc', 
#                             out_mon_path = None, # these are already monthly values
#                             product = product,
#                             ci_index = 'Yes')


# %%

mn = ['01','03', '04']
dist_m = ['gamma','pearson']

for m in mn:
    for d in dist_m:
        input_file = f'{fpath_CI}/Monthly_Vars/SPEI/SPEI_monthlybinary_{d}_{m}.nc'
        out_seas_path = f'{fpath_CI}/Seasonal_Vars/SPEI_{d}_{m}_season_avg.nc'
        out_ann_path = f'{fpath_CI}/Annual_Vars/SPEI_{d}_{m}_ann_avg.nc' # if needed
        f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_file = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = f'spei_{d}_{m}', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal SPEI',
                            var_long_name_ann = f'Annual SPEI',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly Standardized Precipitation Evapotranspiration Index (SPEI). The SPEI is estimated using {d} distribution and {m}-month scale.",
                            description_seas = f"Seasonal average of monthly Standardized Precipitation Evapotranspiration Index (SPEI). The SPEI is estimated using {d} distribution and {m}-month scale.",
                            description_mon =  None)



# %% [markdown]
# ## SPI
# https://climate-indices.readthedocs.io/en/latest/ <br/>
# https://pypi.org/project/spei/

# %%
# Define the output directory
input_P = f'{fpath_CI}/Preliminary_vars/PPT_monthlyavg_wUnitnDimreorder_{NRP}.nc'
output_file = f"{fpath_CI}/Preliminary_vars/Monthly"

out_dir = f"{fpath_CI}/Monthly_Vars/SPI"

# Ensure the output directory exists
os.makedirs(out_dir, exist_ok=True)

mn = ['4','1','3']
for m in mn:
    # Define the command and its arguments as a list
    command = [
        "process_climate_indices",
        "--index", "spi",
        "--periodicity", "monthly",
        "--netcdf_precip", input_P,
        "--var_name_precip", ppt_varnm,
        "--output_file_base", os.path.join(out_dir, product),
        "--scales", f"{m}",#"1", "3",
        "--calibration_start_year", "1981",
        "--calibration_end_year", "2014",
        "--multiprocessing", "all"
    ]

    # Run the command
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        print("Command executed successfully")
        print("Output:", result.stdout)
    except subprocess.CalledProcessError as e:
        print("An error occurred while executing the command")
        print("Error output:", e.stderr)

# %% [markdown]
# ### Reshaping the SPI

# %%
mn = ['01','03','04']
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
        df_spei = xr.open_dataset(f'{out_dir}/{product}_spi_{d}_{m}.nc')
        # this is the shape of file: (621, 1405, 468), I want it to be converted to (468, 621, 1405)
        # Reorder dimensions
        df_spei[f'spi_{d}_{m}'] = df_spei[f'spi_{d}_{m}'].transpose('time', 'lat', 'lon')

        # Save the reordered dataset
        out_tmp_path = f'{fpath_CI}/Monthly_Vars/SPI/reshaped_vars/{product}_spi_{d}_{m}_rshp_tmp.nc'
        df_spei.to_netcdf(out_tmp_path)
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

# %% [markdown]
# ### SPI to count

# %%
mn = ['01','03', '04']
dist_m = ['gamma','pearson']
out_dir = f"{fpath_CI}/Monthly_Vars/SPI"
try:
    os.remove(f'{out_dir}/SPI_*')
except:
    print('all clear')

for m in mn:
    for d in dist_m:
        df_spi_p = xr.open_dataset(f'{out_dir}/reshaped_vars/{product}_spi_{d}_{m}_rshp.nc')
        # estimate 90th percentile of absolute values
        # reference period is 1995-2014 as per IPCC 
        data_subset = df_spi_p.sel(time=ref_period_yr)
        data_subset_abs = np.abs(df_spi_p)
        percentile = 90  # Adjust as needed
        threshold = data_subset_abs.quantile(percentile/100, dim='time')

        # count the number of days when the values are above this threshold; this will give a binary matrix for each year like 1 when SPEI > SPEI_90th, otherwise 0 for that month
        # Create a binary mask: 1 for values above threshold, 0 otherwise
        binary_mask = xr.where(np.isnan(data_subset_abs), np.nan,(data_subset_abs > threshold).astype(float))
        binary_mask = binary_mask.drop_vars('quantile')

        # Save data_subset_abs as NetCDF
        out_tmp_path = f'{out_dir}/SPI_abs_{d}_{m}_tmp.nc'
        data_subset_abs.to_netcdf(out_tmp_path)

        
        # # removing nans
        out_tmp1_path = f'{out_dir}/SPI_abs_{d}_{m}_tmp1.nc'
        cdo_command = ['cdo', '-L',
               'setmissval,-9999',
                '-setmissval,nan',
                out_tmp_path,
                out_tmp1_path]
        subprocess.run(cdo_command)

        # # adding attributes
        out_final_path = f'{out_dir}/SPI_abs_{d}_{m}.nc'
        cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP + [
                f'-setattribute,spi_{d}_{m}@units=days/month,frequency=mon',
                out_tmp1_path,      
                out_final_path, 
            ]
        subprocess.run(cdo_command, check=True)
        
        os.remove(out_tmp_path)
        os.remove(out_tmp1_path)

        ## to find which months have been extreme use binary file
        # Save binary_mask as NetCDF
        # binary_mask.to_netcdf(f'{out_dir}/SPEI_binary_mask_{d}_{m}_tmp.nc')
        out_tmp_b_path = f'{out_dir}/SPI_binary_mask_{d}_{m}_tmp.nc'
        binary_mask.to_netcdf(out_tmp_b_path)
        
        # # removing nans
        out_tmp1_b_path = f'{out_dir}/SPI_binary_mask_{d}_{m}_tmp1.nc'
        cdo_command = ['cdo', '-L',
               'setmissval,-9999',
                '-setmissval,nan',
                out_tmp_b_path,
                out_tmp1_b_path]
        subprocess.run(cdo_command)

        # # adding attributess
        out_final_b_path = f'{out_dir}/SPI_monthlybinary_{d}_{m}.nc'
        cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP + [
                f'-setattribute,spi_{d}_{m}@units=None,frequency=mon',
                f'-setattribute,Description=Monthly binary (0 or 1) values. 1: abs(SPI)>90th percentile of abs(SPI) and 0: otherwise.',
                out_tmp1_b_path,      
                out_final_b_path, 
            ]
        subprocess.run(cdo_command, check=True)
        
        os.remove(out_tmp_b_path)
        os.remove(out_tmp1_b_path)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%
# mn = ['01','03', '04']
# dist_m = ['gamma','pearson']

# for m in mn:
#     for d in dist_m:
#         f_seasonal_annual_vars(in_file_path = f'{fpath_CI}/Monthly_Vars/SPI/SPI_abs_{d}_{m}.nc',
#                             out_seas_file = f'{fpath_CI}/Seasonal_Vars/SPI_{d}_{m}_season_avg.nc', 
#                             out_ann_path = f'{fpath_CI}/Annual_Vars/SPI_{d}_{m}_ann_avg.nc', 
#                             out_mon_path = None, # these are already monthly values
#                             product = product,
#                             ci_index = 'Yes')


# %%

mn = ['01','03', '04']
dist_m = ['gamma','pearson']

for m in mn:
    for d in dist_m:
        input_file = f'{fpath_CI}/Monthly_Vars/SPI/SPI_monthlybinary_{d}_{m}.nc'
        out_seas_path = f'{fpath_CI}/Seasonal_Vars/SPI_{d}_{m}_season_avg.nc'
        out_ann_path = f'{fpath_CI}/Annual_Vars/SPI_{d}_{m}_ann_avg.nc' # if needed
        f_seasonal_annual_vars(in_file_path = input_file,
                            out_seas_file = out_seas_path, 
                            out_ann_path = out_ann_path, 
                            out_mon_path = None, # these are already monthly values
                            product = product, 
                            input_intermediate = None, 
                            ci_index = 'Yes',
                            var_name = f'spi_{d}_{m}', 
                            general_metadata_info = general_metainfo_NRP,
                            unit_seas = 'days/season', # units are none if it is a climate index
                            unit_ann = 'days/year',# units are none if it is a climate index
                            unit_mon = None,
                            var_long_name_seas = f'Seasonal SPI',
                            var_long_name_ann = f'Annual SPI',    
                            var_long_name_mon = None,
                            description_ann = f"Annual average of monthly Standardized Precipitation Index (SPI). The SPI is estimated using {d} distribution and {m}-month scale.",
                            description_seas = f"Seasonal average of monthly Standardized Precipitation Index (SPI). The SPI is estimated using {d} distribution and {m}-month scale.",
                            description_mon =  None)



# %% [markdown]
# ## KBDI
# https://wikifire.wsl.ch/tiki-index908f.html?page=Keetch-Byram+drought+index

# %% [markdown]
# ### KBDI to count

# %%
try:
    os.makedirs(f"{fpath_CI}/Monthly_Vars/KBDI", exist_ok=True)
    print("Directory 'adjusted/' is ready.")
except Exception as e:
    print(f"An error occurred: {e}")

folder_to_use = 'Using_allyears'

# %% [markdown]
# ##### calculating 90th percentile

# %%
directory = f'Output/KBDI/{product}/{folder_to_use}/adjusted'

df_kbdi_p = xr.open_dataset(f'{directory}/kbdi_adj_{product}_{NRP}_avg.nc')
# estimate 90th percentile of absolute values
# reference period is 1995-2014 as per IPCC 
data_subset_k = df_kbdi_p.sel(time=ref_period_yr)
data_subset_absk = np.abs(data_subset_k)
percentile = 90  # Adjust as needed
threshold = data_subset_absk.quantile(percentile/100, dim='time')
threshold = xr.where(np.isnan(data_subset_absk), np.nan,threshold)
threshold = threshold.drop_vars('quantile')

# 

# %%
threshold

# %%
threshold.to_netcdf(f'{directory}/KBDI_ref{ref_period_nm}_{percentile}thpctl.nc')

# %%
# out_tmp1_path = f'{directory}/KBDI_ref{ref_period_nm}_{percentile}thpctl_tmp1.nc'
# out_final_path = f'{directory}/KBDI_ref{ref_period_nm}_{percentile}thpctl.nc'

# threshold.to_netcdf(out_tmp1_path)
# # adjusing nans
# cdo_command = ['cdo', '-L',
#                'setmissval,-9999',
#                 '-setmissval,nan',
#                 out_tmp1_path,
#                 out_final_path]
# subprocess.run(cdo_command)

# os.remove(out_tmp1_path)

# %% [markdown]
# ##### Monthly count

# %%
out_dir = f'{fpath_CI}/Monthly_Vars/KBDI'
out_tmp_fname = f'{out_dir}/kbdi_Monthlycount_tmp.nc'
percentile = 90
cdo_command = [
    'cdo', '-O', 'monsum',       # Monthly sum operation
    '-gtc,0',                    # Greater than comparison with 0
    '-abs',                      # Absolute value
    '-gt', 
    f'{directory}/kbdi_adj_{product}_{NRP}_avg.nc',           # Greater-than operation with percentile file with reference period
    f'{directory}/KBDI_ref{ref_period_nm}_{percentile}thpctl.nc',  # Percentile file
    #'-chname,tmax,Hot_days',  # Rename variable from old_var_name to new_var_name
    out_tmp_fname      # Final output file
]
subprocess.run(cdo_command, check=True)


# %%
out_dir = f'{fpath_CI}/Monthly_Vars/KBDI'
out_tmp_fname = f'{out_dir}/kbdi_Monthlycount_tmp.nc'
out_final_fname = f'{out_dir}/kbdi_Monthlycount.nc'
# adding attributes
cdo_command = ['cdo', '--no_history'] + general_metainfo_NRP + [
    f'-setattribute,kbdi@long_name=Keetch–Byram drought index,kbdi@units=days/month,frequency=mon',
    f'-setattribute,Description=KBDI is a drought index. It measure the amount of precipitation necessary to return the soil to full field capacity. Monthly KBDI is number of days in a month when abs(KBDI) is greater than 90th percentile of abs(KBDI) which is estimated using reference period {ref_period_nm_meta}.',
    out_tmp_fname,      # Final output file
    out_final_fname 
]
subprocess.run(cdo_command, check=True)
os.remove(out_tmp_fname)

# %% [markdown]
# ### Monthly/Seasonal/Annual average

# %%

input_file = f'{fpath_CI}/Monthly_Vars/KBDI/kbdi_Monthlycount.nc'
out_seas_path = f'{fpath_CI}/Seasonal_Vars/KBDI_season_avg'
out_ann_path = f'{fpath_CI}/Annual_Vars/KBDI_ann_avg.nc' # if needed
f_seasonal_annual_vars(in_file_path = input_file,
                    out_seas_file = out_seas_path, 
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
                    description_ann = f"Annual average of monthly Keetch–Byram drought index (KBDI). Here monthly KBDI is number of days in a month when absolute value of KBDI is greater than 90th percentile of abs(KBDI) which is estimated using reference period {ref_period_nm_meta}.",
                    description_seas = f"Seasonal average of monthly Keetch–Byram drought index (KBDI). Here monthly KBDI is number of days in a month when absolute value of KBDI is greater than 90th percentile of abs(KBDI) which is estimated using reference period {ref_period_nm_meta}.",
                    description_mon =  None)



# %% [markdown]
# ## PDSI --- FULDEN

# %% [markdown]
# https://climate-indices.readthedocs.io/en/latest/ </br>
# process_climate_indices --index palmers --periodicity monthly --netcdf_precip /data/nclimgrid_lowres_prcp.nc --var_name_precip prcp --netcdf_pet /data/nclimgrid_lowres_pet.nc --var_name_pet pet --netcdf_awc /data/nclimgrid_lowres_soil.nc  --var_name_awc awc --output_file_base <out_dir>/nclimgrid_lowres --calibration_start_year 1951 --calibration_end_year 2010 --multiprocessing all

# %%
# # import climate_indices
# # Define the input and output directory
# input_P = f'{fpath_CI}/Preliminary_vars/PPT_monthlyavg_wUnitnDimreorder_{NRP}.nc'
# input_PET = f'{fpath_CI}/Preliminary_vars/Monthly_wUnitnDimreorder_pet_thornthwaite.nc'
# input_awc = f'/Users/34v/Documents/AWC/WebbRosenzweig_548/data/AWC_CONUS_wUnitnDimreorder_{product}.nc'
# #f'/Users/34v/Documents/AWC/WebbRosenzweig_548/data/AWC_clipped_CONUS_{product}.nc'
# out_dir = f"{fpath_CI}/Monthly_Vars/PDSI"

# # Ensure the output directory exists
# os.makedirs(out_dir, exist_ok=True)

# # Define the command and its arguments as a list
# command = [
#     "process_climate_indices",
#     "--index", 'palmers',
#     "--periodicity", "monthly",
#     "--netcdf_precip", input_P,
#     "--var_name_precip", ppt_varnm,
#     "--netcdf_pet", input_PET,
#     "--var_name_pet", "pet_thornthwaite",
#     "--netcdf_awc", input_awc,
#     "--var_name_awc", "awc",
#     "--output_file_base", f"{out_dir}/nclimgrid_lowres",
#     "--calibration_start_year", "1981",
#     "--calibration_end_year", "2014",
#     "--multiprocessing", "all"
# ]
# # this code does not work for palmers as there is no function defined for parallel processing and that is impacting its calculation
# #
# # Run the command
# try:
#     result = subprocess.run(command, check=True, capture_output=True, text=True)
#     print("Command executed successfully")
#     print("Output:", result.stdout)
# except subprocess.CalledProcessError as e:
#     print("An error occurred while executing the command")
#     print("Error output:", e.stderr)

# %% [markdown]
# ## Entropy, seasonality
# [also check how seasonality impact agriculture] -check CORTEX paper Feng et al 2013
# 

# %% [markdown]
# 


