# Factor `fae01814` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`48bc6f91`; explore=`ebbd9cde`; inspirations=`62137944`, `57690192`

## Why this mutation
By integrating a Parkinson-volatility-conditioned liquidity-pressure signal with a regime-aware FX trend interaction, I target both structural microstructure frictions and macro-regime sensitivity. The increased decay window reduces signal turnover, addressing the high-churn failure mode identified in lineage insights while maintaining the mechanism's predictive edge.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Liquidity pressure (vol/vwap) is too noisy. Replace with Amihud illiquidity (abs(ret)/value) or volume-to-shares-outstanding to better capture genuine microstructure frictions rather than raw volume pressure.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).

## Concrete changes from the parent
1. **Replaced simple volume/VWAP pressure with an Amihud-style illiquidity measure (abs(ret)/value) conditioned by Parkinson volatility.** — Genuine illiquidity captures price impact per dollar traded better than raw volume pressure, which is often biased by liquidity provision rather than genuine friction.
2. **Increased signal persistence by replacing 30-bar EMA with a 150-bar DECAYLINEAR smoothing.** — Longer-horizon smoothing reduces high-frequency signal jitter and turnover costs, which are primary fitness detractors in the current lineage.
3. **Added a 'distance to 252-bar high' component to act as a momentum-reversal anchor.** — Incorporating mean-reversion features relative to historical highs provides an anchor to the liquidity pressure signal, improving cross-sectional information content and RankIC.

