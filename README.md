# Climate_Indices

# Preliminary Vars preparation
## Step 1
These files needs to be processed first before developing weather indices:
1. Tmean (needs Tmin and Tmax files)
3. Tmin
4. Tmax
5. Precipitation
6. Diurnal temperature range -- required Tmin and Tmax
7. KBDI

The SPEI, PET amd SPI calculations use process_climate_index package https://climate-indices.readthedocs.io/en/latest/#spi-daily. This required monthly data and reshaped netcdf to lat, lon, time instead of time, lat, lon. 

## Step 2
Below is the nesting of functions 
| S.No. | Index   | Input file required | Temporal scale | Note
| ------------- | ------------- | ------------- | ------------- |
| 1. | DGDH (day growing degree high) | Tmax | daily |
| 2. | NGDL (night growing degree low)  | Tmin | daily |
| 3. | DGDL (night growing degree low)  | Tmax | daily |
| 4. | PREL (precipitation low)  | PPT | daily |
| 5. | PREH (precipitation high)  | PPT | daily |
| 6. | DTR (precipitation high)  | DTR  | daily |

```mermaid
flowchart TD
    A[Raw Data] --> B[load_data.py]
    B --> C[preprocess.py]
    C --> D[Processed Data]
    D --> E[train_model.py]
    E --> F[Trained Model]
    D --> G[evaluate_model.py]
    G --> H[Report]

