import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from f_tmean_pvars import *
# === Your existing file finder function ===




# === Parallel runner ===
def run_all_models_parallel(products, base_path, index_ranges, max_workers=5,
                            end_base_year = 2023):
    tasks = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for product in products:
            product_path = os.path.join(base_path, product)
            if not os.path.isdir(product_path):
                print(f"Skipping missing product folder: {product_path}")
                continue
            
            subfolders = [f for f in os.listdir(product_path) if os.path.isdir(os.path.join(product_path, f))]
            subfolders.sort()
            valid_range = index_ranges.get(product, range(len(subfolders)))
            
            for idx in valid_range:
                if idx >= len(subfolders):
                    continue
                model_folder = subfolders[idx]
                if model_folder.startswith(('BCC')):
                    #continue
                    print(f"Processing model folder: {model_folder}")
                    model_folder_path = os.path.join(product_path, model_folder)
                    fpath_CI = f'/lustre/orion/cli138/scratch/sv_hpc/GCM_CI/{product}/{model_folder}'
                    # Submit the task to thread pool
                    task = executor.submit(process_tmean_folder, product, model_folder_path, fpath_CI,
                                        end_base_year=end_base_year)
                    tasks.append(task)

        for future in as_completed(tasks):
            try:
                future.result()
            except Exception as exc:
                print(f"Model processing generated an exception: {exc}")

    print("All parallel model processing finished.")

# === Main script ===
if __name__ == "__main__":
    ######## this path has GCM, RegCM, SRGAN, and SRCNN
    base_path = '/lustre/orion/proj-shared/cli138/dr6/CMIP6-Downscaled-VIC'
    ######### base path for LOCA2
    # base_path = '/lustre/orion/proj-shared/cli138/dr6/ATLAS/Data/LOCA2/NAmer/NAmer'
    ######### base path for NEX-GDDP
    # base_path = "/lustre/orion/proj-shared/cli138/dr6/ATLAS/Data/NEX-GDDP"
    ######## base path for ESDM - ESGF
    # base_path = '/lustre/orion/proj-shared/cli138/srishtiv/Data_GCM/ESGF/DRCDP/CMIP6/NAM/TTU/STAR-ESDM-V1'
    products = [#'GCM',
                #'RegCM', 
                # 'SRGAN', 
               'SRCNN',
                #'LOCA2'
                ]  # add your actual products here
    index_ranges = {#'GCM': range(0, 100),  # models index 0 to 9
                   #'RegCM': range(0, 100),  # models index 0 to 9
       #'SRGAN': range(0, 100),  # models index 6 to 27
       'SRCNN': range(0, 100),  # example
        # add your others...
    }
    run_all_models_parallel(products, base_path, index_ranges, max_workers=20, 
                            end_base_year= 2023)



# def find_nc_files_varnames_filtered_generic(folder_path, 
#                                             recursive=True):
#     varname_map = {
#         'tmax': ['tmax', 'tasmax'],
#         'tmin': ['tmin', 'tasmin'],
#         'prcp': ['prcp', 'pr']
#     }
    
#     nc_files = {var: [] for var in varname_map}
#     year_regex = re.compile(r'(?<!\d)(\d{4})(?!\d)')

#     if not os.path.isdir(folder_path):
#         print(f"Folder does not exist: {folder_path}")
#         return nc_files
    
#     if recursive:
#         file_iter = (os.path.join(dp, f) for dp, dn, filenames in os.walk(folder_path) for f in filenames)
#     else:
#         file_iter = (os.path.join(folder_path, f) for f in os.listdir(folder_path))

#     for full_path in file_iter:
#         fname = os.path.basename(full_path)
#         if not fname.endswith('.nc'):
#             continue

#         fname_lower = fname.lower()

#         if 'vic4' not in fname_lower or '1deg' in fname_lower:
#             continue

#         years = year_regex.findall(fname)
#         if len(years) != 1:
#             continue

#         matched_var = None
#         for var, aliases in varname_map.items():
#             if any(alias in fname_lower for alias in aliases):
#                 matched_var = var
#                 break

#         if matched_var is None:
#             continue

#         nc_files[matched_var].append(full_path)

#     return nc_files

# def find_nc_files_varnames_filtered_generic(folder_path, 
#                                             scenario_filter = ('historical', 'ssp585', 'ssp370'),  # only include these
#                                             recursive=True):
#     import os
#     import re

#     varname_map = {
#         'tmax': ['tmax', 'tasmax'],
#         'tmin': ['tmin', 'tasmin'],
#         'prcp': ['prcp', 'pr']
#     }

    
#     nc_files = {var: [] for var in varname_map}
#     year_regex = re.compile(r'(?<!\d)(\d{4})(?!\d)')  # exactly one 4-digit year

#     if not os.path.isdir(folder_path):
#         print(f"Folder does not exist: {folder_path}")
#         return nc_files

#     # Create file iterator
#     if recursive:
#         file_iter = (os.path.join(dp, f) for dp, dn, filenames in os.walk(folder_path) for f in filenames)
#     else:
#         file_iter = (os.path.join(folder_path, f) for f in os.listdir(folder_path))

#     for full_path in file_iter:
#         fname = os.path.basename(full_path)
#         fname_lower = fname.lower()
#         full_path_lower = full_path.lower()

#         # Skip non-NetCDF
#         if not fname_lower.endswith('.nc'):
#             continue

#         # Skip if not from one of the desired scenarios
#         if not any(scen in full_path_lower for scen in scenario_filter):
#             continue

#         # Must contain 'vic4' but not '1deg'
#         if 'vic4' not in fname_lower or '1deg' in fname_lower:
#             continue

#         # Must have exactly one 4-digit year
#         years = year_regex.findall(fname)
#         if len(years) != 1:
#             continue

#         # Check variable name
#         matched_var = None
#         for var, aliases in varname_map.items():
#             if any(alias in fname_lower for alias in aliases):
#                 matched_var = var
#                 break

#         if matched_var:
#             nc_files[matched_var].append(full_path)

#     return nc_files


