# Weather Indices workflow
# Project Name

> **Note:** This repository contains the official code developed as part of the publication: *"Vishwakarma S, Ashfaq M, Efroymson R, Thornton P (2026) Spatiotemporal shifts in composite weather stress across US croplands. Environmental Research Letters"* (https://iopscience.iop.org/article/10.1088/1748-9326/aead01).

---

## Citation
If you use this code in your research, please cite our paper:

```bibtex
@article{Vishwakarma_2026_aead01,
  title     = {Spatiotemporal shifts in composite weather stress across US croplands},
  author    = {Vishwakarma, Srishti and Ashfaq, Moetasim and Efroymson, Rebecca A. and Thornton, Peter E.},
  journal   = {Environmental Research Letters},
  year      = {2026},
  doi       = {10.1088/1748-9326/aead01},
  url       = {https://doi.org/10.1088/1748-9326/aead01}
}

```
# Preliminary Vars preparation
## Step 1
These files needs to be processed first before developing weather indices:
1. Tmean (needs Tmin and Tmax files)
    Output files:
     - a) Tmean at daily, monthly, annual, and seasonal scale for entire period and for IPCC reference period 1995-2014.
     - b) 90th and 10th percentile of Tmean for reference period
   
   Code to use: ``preliminary_vars/f_tmean_vars_pv.py`` 
   
2. Tmin
   Output files:
    -  a) Tmin at daily, monthly, annual, and seasonal scale for entire period.
    -  b) 90th and 10th percentile of Tmin using IPCC reference period 1995-2014.

   Code to use: ``preliminary_vars/f_tmin_vars_pv.py`` 

3. Tmax
   Output files:
    - a) Tmax at daily, monthly, annual, and seasonal scale for entire period.
    - b) 90th and 10th percentile of Tmax using IPCC reference period 1995-2014.

   Code to use: ``preliminary_vars/f_tmax_vars_pv.py`` 

4. Precipitation
   input files: current version of code uses annual files 
   Output files:
     - a) ppt at daily, monthly, annual, and seasonal scale for entire period.
     - b) 90th percentile of ppt using IPCC reference period 1995-2014.
     - c) Monthly total ppt (required for total precipitation from extremes index)
     - d) Monthly average ppt (required for SPEI and SPI). This also needs dimension change to lat,lon,time from time,lat,lon. For reference period also it is calculated.
     - e) Annual average ppt for reference period (required for KBDI)

   Code to use: ``preliminary_vars/f_ppt_vars_pv.py`` 
   
5. Diurnal temperature range -- requires Tmin and Tmax

   - Output: DTR at daily scale and 90th percentile of DTR (based on IPCC reference period 1995-2014)
   - Code to use: ``preliminary_vars/f_DTR_vars.py`` 
    
7. KBDI
   - Key inputs required: PPT daily and Tmax daily
   - Code to use: ``preliminary_vars/f_kbdi_vars_pv.py`` 

8. PET (these outputs from are required for PET SPEI later)
   - Output: Monthly average tmean (in lat,lon,time and time,lat,lon dimesion), also this is estimated for reference period 
   - Code to use: ``preliminary_vars/f_pet_vars_pv.py`` 

Note: - 1) need to be careful to check the units of the temperature and precipitation terms. The functions above takes care of that.
      - 2) **The codes are mostly based on CDO and NCO commands, along with Xarray from python. See commands above subprocess to see what exactly code is executing.** 
      
The SPEI, PET amd SPI calculations use **process_climate_index** package https://climate-indices.readthedocs.io/en/latest/#spi-daily. This required monthly data and reshaped netcdf to lat, lon, time instead of time, lat, lon.  

## Step 2
Once indices at monthly scale are estimated using daily file, the monthly file is used to estimate annual and seasonal index.
All these indices are within indices_development/f_developing_CI.py. The functions withing this code are used to estimate indices.
Below is the nesting of functions 
| S.No. | Index   | Input file required | Temporal scale | function to use |
| ------------- | ------------- | ------------- | ------------- | ------------- |
| 1. | DGDH (day growing degree high) | Tmax | daily |  ``process_dgdh`` |
| 2. | NGDL (night growing degree low)  | Tmin | daily | ``process_ngdl_dgdl``|
| 3. | DGDL (night growing degree low)  | Tmax | daily |  ``process_ngdl_dgdl``|
| 4. | PREL (precipitation low)  | PPT | daily | ``process_prel_preh``|
| 5. | PREH (precipitation high)  | PPT | daily |  ``process_prel_preh``|
| 6. | DTR (precipitation high)  | DTR  | daily and 90th percentile | See Step 1 for the estimation of these variables. ``process_dtr``|
| 7. | FD (frost days)  | Tmin  | daily |  ``process_fd_sd``|
| 8. | SD (summer days)  | Tmax  | daily |  ``process_fd_sd``|
| 9. | Hot days | Tmax  | daily and 90th percentile | ``process_hd_hn_cd_cn``|
| 10. | Cold days | Tmax  | daily and 10th percentile | ``process_hd_hn_cd_cn``|
| 11. | Hot nights | Tmin  | daily and 90th percentile | ``process_hd_hn_cd_cn`` |
| 12. | Cold nights | Tmin  | daily and 10th percentile |  ``process_hd_hn_cd_cn``|
| 13. | Tropical nights | Tmin  | daily | ``process_hd_hn_cd_cn``|
| 14. | Climate extreme index| PPT   | daily | ``process_cei``|
| 15. | Growing degree days (GDD)| Tmean   | daily | ``process_cei``|
| 15. | Heating degree days (HDD)| Tmean   | daily | ``process_cei``|
| 16. | Cooling degree days (CDD)| Tmean   | daily | ``process_cei``|
| 17. | Potential evapotranspiration | pet_tmp_pet_thornthwaite var from process_climate_indices_pv.py    | monthly | first use ``process_climate_indices_pv.py`` for PET estimation and then use process_pet within ``indices_development/f_developing_CI.py`` |
| 18. | Climate moisture index | monthly average ppt and pet from S.No. 17  | monthly | |
| 19. | Precipitation related indices| PPT, 90th percentile of PPT  | daily | Wet days  |
| 20. | Precipitation related indices| PPT, 90th percentile of PPT  | daily | Dry days  |
| 21. | Precipitation related indices| PPT, 90th percentile of PPT, PPT monthly total | daily + monthly | PPT from extremes monthly ratio; ``process_prcp_index``|
| 22. | Precipitation related indices| PPT | daily | Concecutive dry days (monthly, annual, and seasonal values consider each time period separately); ``process_prcp_index``| 
| 23. | Precipitation related indices| PPT | daily | Concecutive wet days (monthly, annual, and seasonal values consider each time period separately); ``process_prcp_index``| 
| 24. | Precipitation related indices| PPT | daily | Max precipitation in a month, year, and season (each time period is considered separately); ``process_prcp_index``|
| 25. | Precipitation related indices| PPT | daily | PPT > 25 mm; ``process_prcp_index``|
| 26. | Precipitation related indices| PPT monthly total | monthly | wettest month; ``process_prcp_index``|
| 27. | Precipitation related indices| PPT monthly total | monthly | driest month; ``process_prcp_index``|
| 28. | SPEI| PPT (4d in step 1) and PET (step 8)| monthly | ``process_spei`` (this can also be executed on terminal without code)|
| 29. | SPI| PPT (4d in step 1) | monthly | ``process_spi``(this can also be executed on terminal without code)|
| 30. | KBDI | PPT monthly total | monthly | ``process_kbdi``|


If you need to run these codes, use environment.yml on your device ``conda env create -f environment.yml``



 

