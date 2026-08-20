# Factor `35f2aa02` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ee618511`; explore=`477e0e80`; inspirations=`25e6b831`, `bb7e2cd9`

## Why this mutation
I am addressing the high turnover and liquidity issues by introducing a continuous liquidity cost filter (Amihud) and aligning the decay windows of the momentum and VWAP divergence components to 252 days to improve signal persistence. Additionally, I am replacing the volatile Parkinson volatility normalization with a more robust, smoother EMA based volatility measure to prevent signal spikes.

## Insights used
- The signal turnover (199.1) is high, significantly reducing fitness. Introduce decay or increase the window of the Amihud filter and momentum components to stabilize ranking and lower churn.
- The vol_ts term denominator (sqrt(vol_long) * vol_ts) is overly aggressive, causing extreme factor values. Constrain with a winsorization or clipping mechanism to prevent noise-driven ranking flips.
- The factor utilizes raw vwap_divergence. Replace with a rolling ZSCORE of (close/vwap - 1) to ensure cross-sectional consistency and remove potential scale bias from high-priced stocks.

## Concrete changes from the parent
1. **Harmonized and lengthened decay windows to 252 days for momentum and microstructure components to lower turnover.** — Synchronizing signal decay windows reduces phase shifts between components, leading to more consistent ranking and lower signal churn.
2. **Replaced raw vwap_divergence with a cross-sectional ZSCORE to normalize scale.** — Using a cross-sectional ZSCORE ensures that the VWAP divergence signal is comparable across stocks of different price levels, preventing high-priced outliers from dominating the factor.
3. **Integrated an Amihud-based liquidity penalty to suppress signals in illiquid and high-turnover stocks.** — Incorporating liquidity costs directly into the signal formation process helps avoid selecting stocks that are prone to high transaction costs and liquidity risk.

