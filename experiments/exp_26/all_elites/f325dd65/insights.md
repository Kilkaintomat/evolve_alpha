# Factor `f325dd65` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e37f5e5c`; explore=`4e778f3f`; inspirations=`bee5edcc`, `6a7b2efe`

## Why this mutation
The signal components are refined by introducing a stronger microstructure friction mechanism and a regime-aware volatility filter to address the identified weaknesses in RankIC and Martin ratio consistency. By replacing the overly static 50-day smoothing with a more adaptive, regime-conditioned volatility filter, I aim to improve the factor's responsiveness to liquidity dry-ups without sacrificing the turnover benefits.

## Insights used
- The current signal blends momentum with liquidity shocks, but exhibits high style correlation (0.864) with canonical momentum. Introduce a non-linear interaction, such as volume-conditioned reversal, to reduce style overlap and decay.
- Amihud shocks (liq_shock) currently use a 60-day mean. To better capture liquidity risk, utilize a relative comparison (current vs 5-day mean) to detect acute liquidity dry-ups faster.
- The Parkinson-Vol gate (1.0/(1.0+RANK(parkinson))) is a strong volatility-dampening mechanism. Extend this to weight the reversal component of the signal differently during high-volatility regimes.

## Concrete changes from the parent
1. **Implemented a regime-dependent microstructure filter by cross-sectionally scaling the reversal signal based on a 5-day relative Amihud liquidity shock.** — This allows the factor to dynamically reduce exposure to liquidity-strained names, addressing the poor performance in volatile regimes and improving the RankIC.
2. **Integrated a Parkinson-volatility-conditioned weighting for the reversal component.** — By scaling the reversal signal with a Parkinson-based gate, the model avoids high-volatility noise, which should stabilize the beta-neutral book across market phases and improve the Martin ratio.

