# Factor `39bb5689` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9160d41e`; explore=`a95cdd40`; inspirations=`62137944`, `ebbd9cde`

## Why this mutation
This mutation preserves the structural strengths of Parent 1 (beta-neutralization and microstructure divergence) while aggressively addressing the identified high turnover issue using a longer decay window. By transitioning to a more robust, liquidity-conditioned mechanism that incorporates intraday information, we expect to improve the signal-to-noise ratio and reduce transaction costs.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- Implement an Amihud illiquidity measure (abs(ret)/value) or volume-weighted price pressure (vwap vs close) to replace the current price-volume correlation.
- Beta estimation at 60 bars is standard but sensitive to regime shifts. Consider using a decay-weighted beta (DECAYLINEAR) to allow for faster adaptation to market-wide risk regime changes.

## Concrete changes from the parent
1. **Increased EMA window from 40 to 120 bars to improve signal persistence and reduce turnover-related regularizer penalty.** — High signal churn was identified as the primary fitness killer. Increasing the smoothing window significantly reduces the annual gross turnover, improving net profitability.
2. **Replaced simple VWAP divergence with an Amihud-weighted microstructure pressure signal.** — Amihud illiquidity (abs(ret)/value) provides a superior proxy for liquidity-driven price anomalies compared to raw price-vwap ratios, enhancing signal validity.
3. **Switched from simple REGBETA to a decay-weighted beta estimation for improved regime adaptation.** — Applying a decay-weighted approach to beta sensitivity allows the model to prioritize recent regime data without becoming overly sensitive to short-term noise.

