# Factor `6e629a81` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ebbd9cde`; explore=`9160d41e`; inspirations=`62137944`, `4a2f6605`

## Why this mutation
The current signal suffers from excessive turnover due to short EMA windows and noisy microstructure proxies. I am introducing a volatility-normalized microstructure signal and increasing the smoothing horizon to balance alpha capture with transaction cost efficiency.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- [strategy_mutation][rigid][medium]: VWAP divergence (close-vwap)/close is a noisy microstructure proxy. Replace or augment with volume-weighted indicators like volume-price correlation or Amihud illiquidity to capture more structural liquidity information.
- [strategy_mutation][beneficial][low]: Beta estimation at 60 bars is standard but sensitive to regime shifts. Consider using a decay-weighted beta (DECAYLINEAR) to allow for faster adaptation to market-wide risk regime changes.

## Concrete changes from the parent
1. **Replaced the short-term EMA smoothing with a longer-horizon DECAYLINEAR (150 bars).** — High signal turnover (992.4) was severely penalizing fitness. Extending the smoothing window significantly reduces churn while preserving long-term structural alpha.
2. **Replaced the noisy (close-vwap)/close divergence with a normalized volume-weighted price-return correlation.** — The previous divergence proxy was noisy and sensitive to outliers. Using volume-weighted relationships provides a more robust measure of institutional liquidity pressure.
3. **Transitioned from a fixed 60-bar beta estimation window to a 250-bar decay-weighted beta.** — A fixed window is prone to regime sensitivity; decay-weighting the beta allows the model to adapt to changing risk regimes smoothly without sudden parameter jumps.

