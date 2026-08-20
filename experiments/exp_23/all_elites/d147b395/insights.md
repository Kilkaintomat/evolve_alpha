# Factor `d147b395` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd5a3d45`; explore=`a13419b6`; inspirations=`692152ee`, `b441db50`

## Why this mutation
I synthesized the robust momentum-volume mechanism from the high-fitness parent with the liquidity and microstructure insights gathered from exploration-focused lineage. By integrating VWAP-price deviation and Amihud liquidity normalization, I expect to differentiate the factor from simple style momentum while lowering turnover.

## Insights used
- The factor utilizes 20-day momentum and volume scaling, but the current signal relies on a linear macro-conditioning (USDRUB) which may be unstable. Replace linear currency trend with a sign-based regime switch.
- The volume-price interplay is basic. Introduce an interaction with VWAP (e.g., close/vwap - 1) to capture intraday pressure, as simple volume-norm is often captured by standard momentum factors.
- The current factor is too similar to momentum (style_max_corr_raw=0.214). Introduce an Amihud liquidity penalty to bias ranking towards stocks with higher liquidity quality, reducing turnover costs.

## Concrete changes from the parent
1. **Replaced linear macro-conditioning with a sign-based regime switch; specifically transformed the 20-day USDRUB trend into an indicator of market regime.** — Linear trends in macro variables are often noisy and unstable; using the sign of the trend creates a categorical regime filter that is more resilient to regime shifts.
2. **Incorporated VWAP-price deviation as an intraday pressure metric; specifically implemented (close / vwap - 1) as a multiplicative component to the momentum signal.** — VWAP deviation captures micro-price pressure not observed in simple daily bar returns, helping to refine the entry/exit signal and lower style correlation.
3. **Applied an Amihud-based liquidity penalty to the final ranking; specifically scaled down signals in stocks where volume is low relative to price impact.** — Liquidity-based weighting biases the portfolio toward higher-quality stocks, improving execution and reducing turnover-related costs.

