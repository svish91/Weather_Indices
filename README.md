# Climate_Indices

# Preliminary Vars preparation
These files needs to be processed first before developing weather indices:
1. Tmean 
2. Tmin
3. Tmax
4. Precipitation
5. Diurnal temperature range
6. KBDI

The SPEI, PET amd SPI calculations use process_climate_index package https://climate-indices.readthedocs.io/en/latest/#spi-daily. This required monthly data and reshaped netcdf to lat, lon, time instead of time, lat, lon. 
Below is the nesting of functions 
| S.No. | Index   | Input file required | Temporal scale
| ------------- | ------------- | ------------- | ------------- |
| 1. | DGDH (day growing degree high) | Tmax | daily |
| 2. | NGDL (night growing degree low)  | Tmin | daily |


