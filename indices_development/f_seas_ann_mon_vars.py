import xarray as xr
import numpy as np
import subprocess
from cdo import *
# create CDO object
cdo = Cdo()

def f_seasonal_annual_vars(in_file_path,
                           out_seas_path, out_ann_path, out_mon_path,
                           product, 
                           input_intermediate = None,
                           ci_index = 'Yes', var_name = None, 
                           general_metadata_info = None,
                           unit_seas = None, # units are none if it is a climate index
                           unit_ann = None,# units are none if it is a climate index
                           unit_mon = None,# units are none if it is a climate index
                           var_long_name_seas = None,
                           var_long_name_ann = None,    
                           var_long_name_mon = None,
                           description_ann = None,
                           description_seas = None, 
                           description_mon = None):
        # annual average
        if ci_index == 'No' and out_ann_path:
                cdo_command_y = ['cdo', '--no_history','yearmean'] + general_metadata_info + [
                        f'-setattribute,{var_name}@long_name={var_long_name_ann}',
                        f'-setattribute,frequency=year',
                        f'-setattribute,Description={description_ann}',
                        #'yearmean',
                        in_file_path,
                        out_ann_path]
                subprocess.run(cdo_command_y)
                # cdo.yearmean(input=in_file_path, output=out_ann_path,
                #         options=f'-O --no_history -setattribute,"history="",{var_name}@long_name={var_long_name_ann},frequency=year,Description={description_ann}"')
        elif out_ann_path: #if it is a climate index
                cdo_command_y = ['cdo', '--no_history','yearmean'] + general_metadata_info + [
                        f'-setattribute,{var_name}@long_name={var_long_name_ann}',
                        f'-setattribute,{var_name}@units={unit_ann}',
                        f'-setattribute,frequency=year',
                        f'-setattribute,Description={description_ann}',
                        in_file_path,
                        out_ann_path]
                # cdo.yearmean(input=in_file_path, output=out_ann_path,
                # options=f'-O --no_history -setattribute,"history="",{var_name}@units=days/year,frequency=year,Description={description_ann}"')
                subprocess.run(cdo_command_y)
        # seasonal average
        if ci_index == 'No' and out_seas_path:
                # for PRISM and Livneh 1980 december data is from Daymet -- this only applies to Tmax, Tmin, PPT, and Tmean
                cdo_command_s = ['cdo', '--no_history','seasmean'] + general_metadata_info + [
                        f'-setattribute,{var_name}@long_name={var_long_name_seas}',
                        '-setattribute,frequency=season',
                        f'-setattribute,Description={description_seas}']+[
                        #'seasmean',
                        '-selseason,DJF,MAM,JJA,SON',
                        in_file_path, 
                        out_seas_path]
                subprocess.run(cdo_command_s)
        # if the variable of interest is a climate index, we are simply not including the Dec 1980 and last year's Jan-Feb as it falls out of time scale. 
        elif out_seas_path: # if it is a climate index
                cdo_command_s = ['cdo', '--no_history','seasmean'] + general_metadata_info + [
                               f'-setattribute,{var_name}@units={unit_seas}',
                               '-setattribute,frequency=season',
                                f'-setattribute,Description={description_seas}'] + [
                                '-selseason,DJF,MAM,JJA,SON',
                                in_file_path, 
                                out_seas_path]
                subprocess.run(cdo_command_s)

    # Calculate monthly mean; this will only be for non-climate index
        if out_mon_path:
                cdo_command_m = ['cdo', '--no_history','monmean'] + general_metadata_info + [
                        f'-setattribute,{var_name}@long_name={var_long_name_mon}',
                        f'-setattribute,frequency=mon',
                        f'-setattribute,Description={description_mon}'] + [
                        in_file_path,
                        out_mon_path]
                subprocess.run(cdo_command_m)
                