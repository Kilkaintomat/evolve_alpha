# Происхождение фактора de88e313 (exp_14)

## Шаг 0: e89d55c4 (seed_59_attention_slow)
- поколение: 1; fitness: 4.534518869649798
- стартовый сид (initial_program)

## Шаг 1: d3bbe38d
- поколение: 2; fitness: 7.886975995030427
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: e89d55c4, 7b8dcb47
- обоснование LLM: We combine the high-performance but saturated momentum-trend approach of Parent 2 with the volume-attention mechanism of Parent 1. By scaling a smoothed, decay-weighted medium-term trend with turnover-based attention, we break away from the canonical momentum style (reducing style_max_corr) while preserving a robust, slow-turnover structure.
  - изменение: Replaced raw volume with standardized turnover to capture size-neutral liquidity shocks, and conditioned this liquidity shock with a decay-weighted trend signal to separate panic selling from positive attention.
  - изменение: Slowed down the parameter windows and applied DECAYLINEAR to both the return-trend and the turnover-ratio components to lower signal turnover and retain stability.

## Шаг 2: fdf8831b
- поколение: 3; fitness: 5.1300110824234535
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: d3bbe38d, 07fb4786
- обоснование LLM: This mutation preserves the highly beneficial interaction between volume-surge and price-trend direction from both parents, but robustifies the components as suggested in the program insights. Specifically, we replace raw turnover/value calculations with cross-sectionally normalized Z-scores, use a smoother trend indicator based on normalized price location relative to its trailing moving average instead of a discrete SIGN, and extend the linear decay window to further optimize signal stability.
  - изменение: Apply cross-sectional normalization (ZSCORE) to the raw volume/turnover surge metric prior to trend interaction.
  - изменение: Replace the brittle, discrete trend SIGN with a smooth continuous metric based on normalized position relative to a trailing moving average.
  - изменение: Extend the final linear decay smoothing window from 30/42 days to 50 days.

## Шаг 3: 5e91bb8e
- поколение: 4; fitness: 6.448780038613146
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: fdf8831b, f0b7e1cd
- обоснование LLM: We combine the structural edge of overnight vs intraday decomposition (offering lower style correlation) with the robust rank-based interaction design of cross-sectional normalization. By multiplying bounded ranks of the overnight liquidity demand and a volume-adjusted intraday price movement, and smoothing the final factor with a conservative decay window, we capture high-quality, low-turnover alpha.
  - изменение: Utilized overnight gap ratio as a signaling filter. Specifically, computed the overnight gap as the percentage change from yesterday's close to today's open.
  - изменение: Bounded raw values into cross-sectional rank space before multiplication. Specifically, interactive terms are converted to RANK(overnight_gap) and RANK(intraday_trend) prior to multiplication.
  - изменение: Smoothed the final interactive factor with a moderate 40-day exponential moving average.

## Шаг 4: de88e313
- поколение: 6; fitness: 4.123207870413142
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 5e91bb8e, 5b0d76e9
- обоснование LLM: I will synthesize the robust composite signal approach from Parent 2 with the critical 'turnover_reduction' program insight. Moving the EMA smoothing step to the raw components before ranking preserves signal strength and improves RankICIR, while avoiding the distortion of smoothing already-ranked values. I also address the 'mechanism_expansion' risk of dividend ex-date price gaps by scaling the overnight gap with vwap instead of a potentially unadjusted raw open-to-close ratio, and extend the windowing to 63 days to match the optimal medium-term market structure.
  - изменение: Moved smoothing (EMA) from post-ranking to pre-ranking on the raw multi-dimensional pressure signal.
  - изменение: Adjusted the overnight shift calculation to use volume-weighted average price (vwap) as a robust reference, avoiding split and dividend ex-date raw price jumps.
  - изменение: Extended the rolling volatility and trend reference windows from 42 days to 63 days (quarterly business days).
