
from pathlib import Path
from pathlib import Path
from collections import defaultdict
import re

def collect_nc_recursive(model_path = "/lustre/orion/proj-shared/cli138/dr6/ATLAS/Data/LOCA2/NAmer/NAmer",
                         realization_priority=None,
                         scenarios=None,
                         variables=None, year_cutoff = 2023):  
    # save model names          
    models = [p.name for p in model_path.iterdir() if p.is_dir()]
    models.sort()
    data = {}

    model_path = Path(model_path)
    realization_priority = realization_priority or ["r1i1p1f1", "r1i1p1f2", "r1i1p1f3"]
    scenarios = scenarios or ['historical', 'ssp370', 'ssp585']
    variables = variables or ['pr', 'tmax', 'tmin', 'tasmax', 'tasmin']
    exclude_keywords = ['monthly.', 'p-t_bins.', 'ptiles.','monthly_max',
                        'p_t_bins_mo.']
    #year_pattern = re.compile(r'(\d{4})(?:-(\d{4}))?')  # matches either 'YYYY' or 'YYYY-YYYY'
    year_pattern = re.compile(r'(\d{4})(?:-(\d{4}))?')
    # year_pattern = re.compile(r'(\d{4})(?:-(\d{4}))?')

    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))

    if not model_path.is_dir():
        print(f"Provided path is not a directory: {model_path}")
        return data

    # Find all realization folders inside model_path (recursively)
    realization_dirs = {}
    for real_name in realization_priority:
        found = list(model_path.rglob(real_name))
        if found:
            # We take the first occurrence of this realization name
            realization_dirs[real_name] = found[0]

    for real_name in realization_priority:
        real_path = realization_dirs.get(real_name)
        if real_path is None:
            continue

        # Now search for scenario folders inside this realization folder
        for scen in scenarios:
            # Find scenario folders anywhere inside real_path
            scen_dirs = list(real_path.rglob(scen))
            if not scen_dirs:
                continue
            # For each scenario folder found
            for scen_path in scen_dirs:
                # Look for variable folders inside scenario folder
                for var in variables:
                    var_path = scen_path / var
                    if var_path.is_dir():
                        # Collect all .nc files inside variable folder
                        nc_files = list(var_path.glob('*.nc'))
                        filtered_files = [f for f in nc_files if not any(kw in f.name.lower() for kw in exclude_keywords)]
                        # print(filtered_files)
                        # if filtered_files:
                        #     data[scen][real_name][var].extend(str(f.resolve()) for f in filtered_files)
                        
                        # Now filter by year 
                        final_files = []
                        for f in filtered_files:
                            match = year_pattern.search(f.name)
                            # print(match)
                            if match:
                                
                                start_yr = int(match.group(1))
                                end_yr = int(match.group(2))
                                
                                if start_yr < year_cutoff:
                                    print(start_yr, end_yr)
                                    final_files.append(f)
                                    # print(f)
                            else:
                                # Optionally: handle files with a single year or exclude them
                                continue
                        if final_files:
                            data[scen][real_name][var].extend(str(f.resolve()) for f in final_files)
                        # if nc_files:
                        #     data[scen][real_name][var].extend(str(f.resolve()) for f in nc_files)

    return data, models
