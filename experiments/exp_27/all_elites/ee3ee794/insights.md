# Factor `ee3ee794` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`afa901a8`; explore=`a3c97a5c`; inspirations=`372753ca`, `bf9070af`

## Why this mutation
I am combining the structure of Parent 1 with a new mechanism based on price-volume divergence and macro context, targeting the identified style saturation and low signal strength. By replacing the brittle TS_MAX(TS_STD) with a volume-weighted VWAP deviation and a macro-trend interaction, I expect to improve signal persistence and reduce the style correlation.

## Insights used
- Current momentum-volatility blend is style-saturated (style_max_corr=0.451). Replace TS_MAX(TS_STD) logic with price-volume interaction mechanism, such as abnormal volume (volume/SMA(volume, 60)) scaled by return to capture liquidity-based reversals.
- The factor relies on raw close price transformation. Incorporate exogenous data context (e.g., USDRUB or brent) to create a macro-conditioned tilt, as current model lacks regime responsiveness.
- Introduce intra-day gap behavior (open/close ratio) to capture short-term microstructure inefficiencies that decay faster than current trend-following components.

## Concrete changes from the parent
1. **Implemented a multi-factor signal combining VWAP pressure, abnormal volume, and macro-regime interaction.** — This moves away from a simple price-volatility lookback towards a more robust structural model. VWAP pressure captures microstructure mispricing, abnormal volume scales confidence, and macro-trends provide regime context, which is key for long-term consistency.
2. **Introduced intraday gap behavior as a volatility-gating component.** — Using (open / shift(close, 1) - 1) helps capture overnight informational inefficiencies. This helps the mechanism differentiate between trend persistence and noise, lowering the high autocorrelation observed in the parent.

