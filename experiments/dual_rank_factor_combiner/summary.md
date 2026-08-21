# Двойное ранжирование лонгов и шортов

Постановка совпадает с экспериментом D по данным и внешнему walk-forward: train 100 / tune 30 / OOS 30, шаг 30. В Dual CatBoost два YetiRank-head: лонговый максимизирует top-10 будущей резидуальной доходности, шортовый — top-10 её отрицания. Гиперпараметры подбираются отдельно. Dual + 50% EQ смешивает percentile-rank каждого head с соответствующим ранжированием EqualRank.

## exp_22 — F2 IC

### B1 long-head, VAL 2023–2024

| метод | net_pnl | cagr | calmar | sharpe | sortino | max_drawdown |
|---|---|---|---|---|---|---|
| EqualRank | +124.8% | +49.2% | +2.29 | +2.50 | +3.52 | +21.5% |
| ICBlend | +124.8% | +49.2% | +2.32 | +2.50 | +3.53 | **+21.3%** |
| Single CatBoost | **+166.1%** | **+62.2%** | **+2.78** | **+2.87** | **+4.11** | +22.4% |
| Dual CatBoost | +117.1% | +46.7% | +2.03 | +2.23 | +3.13 | +23.0% |
| Dual + 50% EQ | +136.4% | +53.0% | +2.40 | +2.55 | +3.58 | +22.1% |

### B2 long–short, VAL 2023–2024

| метод | net_pnl | sharpe | max_drawdown | turnover_ann |
|---|---|---|---|---|
| EqualRank | +45.6% | +2.27 | **+5.3%** | 57.8 |
| ICBlend | +46.2% | +2.28 | +5.8% | **55.4** |
| Single CatBoost | +34.7% | +1.75 | +7.4% | 76.2 |
| Dual CatBoost | **+51.8%** | **+2.46** | +6.8% | 74.7 |
| Dual + 50% EQ | +44.6% | +2.14 | +5.7% | 69.5 |

### Разложение B2, VAL 2023–2024

| метод | long_excess_ann | short_excess_ann | realized_beta | raw_overlap_frac |
|---|---|---|---|---|
| EqualRank | +12.9% | +7.7% | -0.16 | — |
| ICBlend | **+13.6%** | +7.2% | -0.16 | — |
| Single CatBoost | +12.3% | +5.1% | -0.16 | — |
| Dual CatBoost | +11.8% | **+11.5%** | **-0.13** | **+3.0%** |
| Dual + 50% EQ | +13.4% | +7.3% | -0.15 | +0.0% |

### B1 long-head, TEST 2025+

| метод | net_pnl | cagr | calmar | sharpe | sortino | max_drawdown |
|---|---|---|---|---|---|---|
| EqualRank | +19.6% | +13.5% | +0.82 | +0.94 | +1.42 | +16.4% |
| ICBlend | +20.4% | +14.0% | **+0.91** | **+0.98** | **+1.50** | **+15.4%** |
| Single CatBoost | +10.6% | +7.3% | +0.40 | +0.51 | +0.77 | +18.2% |
| Dual CatBoost | **+20.7%** | **+14.2%** | +0.79 | +0.90 | +1.31 | +18.1% |
| Dual + 50% EQ | +14.9% | +10.3% | +0.61 | +0.72 | +1.09 | +17.0% |

### B2 long–short, TEST 2025+

| метод | net_pnl | sharpe | max_drawdown | turnover_ann |
|---|---|---|---|---|
| EqualRank | +19.2% | +1.36 | +6.8% | 60.4 |
| ICBlend | +20.6% | +1.44 | +6.1% | **60.1** |
| Single CatBoost | +6.3% | +0.56 | +6.9% | 79.7 |
| Dual CatBoost | **+24.1%** | **+1.70** | **+5.5%** | 83.6 |
| Dual + 50% EQ | +18.8% | +1.44 | +5.6% | 77.0 |

### Разложение B2, TEST 2025+

| метод | long_excess_ann | short_excess_ann | realized_beta | raw_overlap_frac |
|---|---|---|---|---|
| EqualRank | +5.3% | +9.2% | -0.02 | — |
| ICBlend | +6.3% | +9.2% | -0.03 | — |
| Single CatBoost | **+6.3%** | +0.7% | -0.03 | — |
| Dual CatBoost | +5.9% | **+12.3%** | -0.01 | **+3.0%** |
| Dual + 50% EQ | +5.5% | +9.3% | **-0.01** | +0.0% |

## exp_23 — F3 ICIR

### B1 long-head, VAL 2023–2024

| метод | net_pnl | cagr | calmar | sharpe | sortino | max_drawdown |
|---|---|---|---|---|---|---|
| EqualRank | +124.3% | +49.1% | +1.98 | +2.35 | +3.39 | +24.8% |
| ICBlend | +126.3% | +49.7% | +2.06 | +2.38 | +3.44 | +24.2% |
| Single CatBoost | +145.5% | +55.9% | +2.54 | +2.50 | +3.55 | +22.0% |
| Dual CatBoost | **+175.5%** | **+65.0%** | **+3.25** | +2.81 | **+4.26** | **+20.0%** |
| Dual + 50% EQ | +165.5% | +62.0% | +2.87 | **+2.82** | +4.20 | +21.6% |

### B2 long–short, VAL 2023–2024

| метод | net_pnl | sharpe | max_drawdown | turnover_ann |
|---|---|---|---|---|
| EqualRank | +52.2% | +2.49 | +5.5% | **62.8** |
| ICBlend | +47.0% | +2.29 | +5.7% | 63.0 |
| Single CatBoost | **+57.2%** | **+2.84** | +5.7% | 80.2 |
| Dual CatBoost | +53.7% | +2.59 | **+4.8%** | 76.8 |
| Dual + 50% EQ | +55.9% | +2.54 | +6.4% | 74.5 |

### Разложение B2, VAL 2023–2024

| метод | long_excess_ann | short_excess_ann | realized_beta | raw_overlap_frac |
|---|---|---|---|---|
| EqualRank | +11.1% | **+11.9%** | -0.16 | — |
| ICBlend | +11.7% | +9.6% | -0.16 | — |
| Single CatBoost | +14.7% | +10.4% | **-0.11** | — |
| Dual CatBoost | **+14.7%** | +9.1% | -0.13 | **+2.6%** |
| Dual + 50% EQ | +13.9% | +10.7% | -0.15 | +0.1% |

### B1 long-head, TEST 2025+

| метод | net_pnl | cagr | calmar | sharpe | sortino | max_drawdown |
|---|---|---|---|---|---|---|
| EqualRank | **+18.7%** | **+12.9%** | **+0.70** | **+0.78** | **+1.18** | +18.4% |
| ICBlend | +13.9% | +9.6% | +0.54 | +0.63 | +0.95 | +17.8% |
| Single CatBoost | +15.9% | +11.0% | +0.63 | +0.69 | +1.11 | **+17.5%** |
| Dual CatBoost | -12.5% | -9.0% | -0.36 | -0.43 | -0.63 | +24.6% |
| Dual + 50% EQ | -2.2% | -1.6% | -0.08 | -0.01 | -0.01 | +19.8% |

### B2 long–short, TEST 2025+

| метод | net_pnl | sharpe | max_drawdown | turnover_ann |
|---|---|---|---|---|
| EqualRank | **+30.8%** | **+1.96** | +6.2% | **65.8** |
| ICBlend | +23.9% | +1.62 | +6.2% | 68.4 |
| Single CatBoost | +7.0% | +0.60 | +8.8% | 85.4 |
| Dual CatBoost | +5.5% | +0.50 | +7.5% | 87.2 |
| Dual + 50% EQ | +21.2% | +1.50 | **+6.1%** | 82.2 |

### Разложение B2, TEST 2025+

| метод | long_excess_ann | short_excess_ann | realized_beta | raw_overlap_frac |
|---|---|---|---|---|
| EqualRank | +4.0% | **+17.5%** | **+0.02** | — |
| ICBlend | +4.2% | +13.4% | +0.01 | — |
| Single CatBoost | +2.3% | +5.4% | -0.01 | — |
| Dual CatBoost | +0.2% | +6.6% | +0.01 | **+2.6%** |
| Dual + 50% EQ | **+5.2%** | +11.3% | -0.01 | +0.1% |

## exp_24 — F4 recency-ICIR

### B1 long-head, VAL 2023–2024

| метод | net_pnl | cagr | calmar | sharpe | sortino | max_drawdown |
|---|---|---|---|---|---|---|
| EqualRank | +149.3% | +57.1% | +2.63 | +2.68 | +3.81 | +21.7% |
| ICBlend | +160.2% | +60.4% | **+3.24** | +2.81 | +4.02 | **+18.6%** |
| Single CatBoost | +141.3% | +54.5% | +2.36 | +2.56 | +3.72 | +23.1% |
| Dual CatBoost | +120.2% | +47.7% | +2.13 | +2.25 | +3.37 | +22.4% |
| Dual + 50% EQ | **+179.6%** | **+66.2%** | +3.05 | **+2.96** | **+4.28** | +21.7% |

### B2 long–short, VAL 2023–2024

| метод | net_pnl | sharpe | max_drawdown | turnover_ann |
|---|---|---|---|---|
| EqualRank | +56.5% | +2.73 | +5.9% | 63.8 |
| ICBlend | +60.9% | +2.88 | +6.3% | **60.5** |
| Single CatBoost | +51.4% | +2.49 | +4.6% | 76.6 |
| Dual CatBoost | +39.8% | +2.21 | +4.9% | 76.9 |
| Dual + 50% EQ | **+65.4%** | **+3.21** | **+3.5%** | 73.9 |

### Разложение B2, VAL 2023–2024

| метод | long_excess_ann | short_excess_ann | realized_beta | raw_overlap_frac |
|---|---|---|---|---|
| EqualRank | +15.4% | +8.9% | -0.13 | — |
| ICBlend | +15.0% | +10.6% | -0.13 | — |
| Single CatBoost | +15.5% | +7.7% | -0.12 | — |
| Dual CatBoost | +13.1% | +6.0% | **-0.10** | **+3.2%** |
| Dual + 50% EQ | **+15.5%** | **+11.9%** | -0.12 | +0.0% |

### B1 long-head, TEST 2025+

| метод | net_pnl | cagr | calmar | sharpe | sortino | max_drawdown |
|---|---|---|---|---|---|---|
| EqualRank | +8.0% | +5.6% | +0.31 | +0.41 | +0.60 | +18.1% |
| ICBlend | **+9.3%** | **+6.4%** | **+0.36** | **+0.45** | **+0.68** | **+17.9%** |
| Single CatBoost | -1.7% | -1.2% | -0.05 | +0.02 | +0.03 | +21.8% |
| Dual CatBoost | +5.9% | +4.1% | +0.20 | +0.31 | +0.48 | +20.4% |
| Dual + 50% EQ | -2.6% | -1.8% | -0.08 | -0.02 | -0.03 | +22.0% |

### B2 long–short, TEST 2025+

| метод | net_pnl | sharpe | max_drawdown | turnover_ann |
|---|---|---|---|---|
| EqualRank | +13.6% | +1.08 | +8.9% | 64.8 |
| ICBlend | +14.2% | +1.13 | +8.3% | **64.0** |
| Single CatBoost | +11.4% | +1.08 | +8.0% | 76.8 |
| Dual CatBoost | **+17.3%** | **+1.48** | +9.4% | 75.8 |
| Dual + 50% EQ | +9.9% | +0.83 | **+7.8%** | 75.9 |

### Разложение B2, TEST 2025+

| метод | long_excess_ann | short_excess_ann | realized_beta | raw_overlap_frac |
|---|---|---|---|---|
| EqualRank | +0.4% | **+10.9%** | +0.01 | — |
| ICBlend | +2.1% | +9.5% | +0.00 | — |
| Single CatBoost | +2.6% | +7.6% | -0.01 | — |
| Dual CatBoost | **+8.2%** | +5.6% | **+0.04** | **+3.2%** |
| Dual + 50% EQ | +1.0% | +8.3% | +0.03 | +0.0% |

## Короткий вывод

- exp_22 VAL, Dual CatBoost: PnL +51.8% против EqualRank +45.6% (Δ +6.2%); Sharpe +2.46 против +2.27.
- exp_22 VAL, Dual + 50% EQ: PnL +44.6% против EqualRank +45.6% (Δ -1.0%); Sharpe +2.14 против +2.27.
- exp_22 TEST, Dual CatBoost: PnL +24.1% против EqualRank +19.2% (Δ +4.9%); Sharpe +1.70 против +1.36.
- exp_22 TEST, Dual + 50% EQ: PnL +18.8% против EqualRank +19.2% (Δ -0.3%); Sharpe +1.44 против +1.36.
- exp_23 VAL, Dual CatBoost: PnL +53.7% против EqualRank +52.2% (Δ +1.4%); Sharpe +2.59 против +2.49.
- exp_23 VAL, Dual + 50% EQ: PnL +55.9% против EqualRank +52.2% (Δ +3.6%); Sharpe +2.54 против +2.49.
- exp_23 TEST, Dual CatBoost: PnL +5.5% против EqualRank +30.8% (Δ -25.3%); Sharpe +0.50 против +1.96.
- exp_23 TEST, Dual + 50% EQ: PnL +21.2% против EqualRank +30.8% (Δ -9.7%); Sharpe +1.50 против +1.96.
- exp_24 VAL, Dual CatBoost: PnL +39.8% против EqualRank +56.5% (Δ -16.7%); Sharpe +2.21 против +2.73.
- exp_24 VAL, Dual + 50% EQ: PnL +65.4% против EqualRank +56.5% (Δ +8.9%); Sharpe +3.21 против +2.73.
- exp_24 TEST, Dual CatBoost: PnL +17.3% против EqualRank +13.6% (Δ +3.7%); Sharpe +1.48 против +1.08.
- exp_24 TEST, Dual + 50% EQ: PnL +9.9% против EqualRank +13.6% (Δ -3.7%); Sharpe +0.83 против +1.08.

### Вердикт по гипотезе

Чистый Dual CatBoost обошёл EqualRank на TEST в 2/3 библиотек и ICBlend в 2/3. Однако средняя разница PnL против EqualRank равна -5.6%: большой провал exp_23 перевешивает два выигрыша. Поэтому текущая версия не может считаться устойчивой заменой EqualRank.

Фиксированный 50% EqualRank-якорь не обошёл EqualRank ни в одной TEST-библиотеке (0/3). У чистого dual средний прирост turnover составляет +18.5 оборота в год, а сырое пересечение кандидатов голов невелико — в среднем 2.9%. Значит, главный риск не в разрешении конфликтов, а в нестабильном переносе отдельно обученных хвостов.

TEST используется только для проверки переноса заранее зафиксированного dual-протокола. Победа на VAL сама по себе не считается подтверждением гипотезы.