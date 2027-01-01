# Flood risk model

Gradient boosting (scikit-learn `HistGradientBoostingClassifier`), chosen over a random forest by
cross-validated log loss on the training years. Code: `model/train.py`, `model/features.py`.

## Inputs
Rain now, 24 h, 48 h, 72 h and 7 days, peak hourly rain, soil moisture, and flood zone.
The model is constrained so that more rain or wetter soil can never lower the risk.
Temperature, humidity, month and elevation are not used: in the first model they caused High risk on dry days.

## Training data
**Simulated, not recorded floods.** Three full years of daily weather for 31 districts, labelled by a rainfall
rule: on wet ground, risk turns Medium near IMD "heavy" rain (64.5 mm/day) and High by "very heavy" (115.6 mm/day).
The first two years train the model; the third tests it.

## Results on the simulated test year
Precision 0.753, recall 0.366, F1 0.493, PR-AUC 0.516, ROC-AUC 0.833, Brier 0.026.
The labels are partly random, so even the exact rule behind them scores recall 0.366 and Brier 0.026.
Logistic regression does about as well. These numbers say nothing about real floods.

## Check against real weather (Open-Meteo archive, 1 January 2027)
| Flood | Highest level | Most rain in 24 h in the data |
|---|---|---|
| Kodagu, August 2018 | Medium (69%) | 93 mm |
| Dakshina Kannada, May 2018 | Medium (48%) | 64 mm |
| Belagavi, August 2019 | Medium (48%) | 66 mm |
| Uttara Kannada, August 2019 | High (85%) | 101 mm |
| Uttara Kannada, July 2024 | Medium (65%) | 71 mm |
| Bengaluru, September 2022 | **Low (missed)** | 15 mm |

Across those six district-years there were 2 warning days between December and mid-May. Six events is a
sanity check, not a validation. Bengaluru was missed because the weather data shows far less rain than fell.

## Next step
Train on recorded floods (KSNDMC/KSDMA, Dartmouth Flood Observatory, EM-DAT) and add river and dam data.
