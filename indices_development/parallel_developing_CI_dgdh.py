import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from f_developing_CI import *
# from f_find_ncfiles import find_ncfiles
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
                model_folder_path = os.path.join(product_path, model_folder)
                fpath_CI = f'/lustre/orion/cli138/scratch/sv_hpc/GCM_CI/{product}/{model_folder}'
                if model_folder.startswith(('ACCESS')):
                    # Submit the task to thread pool
                    task = executor.submit(process_dgdh, 
                                            product, model_folder_path, fpath_CI,
                                            end_base_year = 2023,
                                            years = range(1980, 2024), 
                                            model_folder = model_folder,
                                            ipcc_start_date = "1995-01-01",
                                            ipcc_end_date = "2014-12-31",
                                            ipcc_period_nm = '1995_2014',
                                            ipcc_period_yr = slice('1995','2014'),
                                            ipcc_period_nm_meta = '1995-2014'
                                        )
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
        'RegCM', 
                #'SRGAN', 
                #'SRCNN',
                #'LOCA2'
                ]  # add your actual products here
    index_ranges = {#'GCM': range(0, 100),  # models index 0 to 9
                        'RegCM': range(0, 100),  # models index 0 to 9
           # 'SRGAN': range(0, 100),  # models index 6 to 27
           # 'SRCNN': range(0, 100),  # example
        # 'LOCA2': range(0, 27)  # models index 0 to 9
        # add your others...
    }
    run_all_models_parallel(products, base_path, index_ranges, max_workers=10)


