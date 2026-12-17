from cdo import *
# create CDO object
cdo = Cdo()
import subprocess

def f_percentile_calc_reference(percentile, start_date, end_date, input_file, output_file):
    
    # Calculate the percentile for the specified time range
    cdo_prctl_command = ["cdo", f"timpctl,{percentile}",
        f"-seldate,{start_date},{end_date}", input_file,
        "-timmin",  f"-seldate,{start_date},{end_date}", input_file,
        "-timmax",  f"-seldate,{start_date},{end_date}", input_file,
        output_file]

    subprocess.run(cdo_prctl_command, check=True)