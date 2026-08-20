# Factor `bf6dbf3a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`856b7297`; explore=`8dbbbebb`; inspirations=`5b023ca6`, `fdca5b97`

## Why this mutation
The current signal is a style-clone and suffers from high turnover. I am introducing a volume-weighted microstructure factor using Amihud illiquidity and volume-price correlation to capture underexplored anomalies while strictly enforcing low churn via longer DECAYLINEAR windows.

## Insights used
- The current mechanism is a style clone (style_max_corr=0.917). The mutation agent must abandon the momentum/volatility blend and introduce a new structural signal like cross-sectional lead-lag or macro-regime interaction.
- Introduce liquidity-based signals like Amihud or Corwin-Schultz spread. Current reliance on price-only RSI renders it redundant; adding volume information (e.g., turnover/vwap) would exploit underexplored market-microstructure anomalies.
- Large gap between fitness (0.476) and b2_net_pnl (0.7625) suggests the factor captures beta-residual alpha better than raw long-only returns. Enhance beta-neutrality by explicitly residualizing against market returns.

## Concrete changes from the parent
1. **Implemented a multi-factor structural signal combining Amihud illiquidity and volume-price correlation.** — Moving away from simple price momentum into microstructure-based signals (liquidity/volume) reduces style correlation with existing momentum-heavy archives.
2. **Added explicit residualization against the IMOEX market return using REGBETA.** — This targets the identified gap between long-only fitness and beta-neutral performance, ensuring the signal is pure idiosyncratic alpha.
3. **Increased signal smoothing using a 60-bar DECAYLINEAR window.** — Higher smoothing reduces signal noise and rank churn, directly addressing the high turnover penalty observed in the original factor.

