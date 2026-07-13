# Происхождение фактора 7ba3b9d9 (exp_12)

## Шаг 0: c01a8171 (seed_33_trend_quality)
- поколение: 1; fitness: 3.876507042375567
- стартовый сид (initial_program)

## Шаг 1: ad37ad97
- поколение: 3; fitness: 4.86889761934236
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: c01a8171, 5791dbb6
- обоснование LLM: By synthesizing the idiosyncratic path quality of Parent 1 with the volume-surge and overnight-gap mechanisms of Parent 2, we create a robust, multi-horizon alpha factor. Scaling the market-residualized trend quality with volume conviction and sentiment indicators filters out market beta and illiquid noise, delivering a highly predictive, low-turnover, and low-correlation factor.
  - изменение: Reconstruct an idiosyncratic, beta-neutral price path for trend quality calculation; specifically, estimate asset beta against the market over 90 days, shift beta by 1 to avoid lookahead, subtract beta-exposure from returns, and cumulate the residual returns.
  - изменение: Construct a smoothed overnight gap indicator to represent early institutional demand pressure; specifically, calculate open vs prior close return, smooth it with EMA(10), and rank it cross-sectionally.
  - изменение: Condition the blended trend-sentiment signal using a robust volume-surge multiplier; specifically, normalize volume by its 120-day average, smooth it via EMA(15), rank it, and offset by 1.0 to form an amplification factor.

## Шаг 2: 7ba3b9d9
- поколение: 4; fitness: 6.055814022120942
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: ad37ad97, 5791dbb6
- обоснование LLM: This mutation preserves the idiosyncratic trend and overnight gap core of Parent 1 while systematically addressing its weaknesses. We standardize the overnight gap to prevent high-priced stock outliers, streamline trend horizons to reduce collinearity, sign the volume multiplier asymmetrically to model capitulation on down-days, and double the final smoothing to lower turnover.
  - изменение: Cross-sectional standardization of fragile raw price-based indicators prior to temporal smoothing; specifically, applied RANK to the raw overnight gap to prevent high-priced stock outliers from dominating institutional flow signals.
  - изменение: Asymmetric volume conditioning based on the underlying trend state; specifically, constructed a volume multiplier that amplifies positive momentum trends but dampens negative trends under high volume to model capitulation support.
  - изменение: Enhanced low-churn smoothing of the final composite ranking signal; specifically, increased the final smoothing parameter from EMA(10) to EMA(20) to reduce high-frequency rank oscillations and lower annual turnover.
