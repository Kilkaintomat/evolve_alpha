# Factor `ca9a3311` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`59ef498c`; explore=`1a71c15c`; inspirations=`775f0ce7`, `70e7d9ce`

## Why this mutation
The current signal is overly stable and relies on high-correlation microstructure components (Amihud/Parkinson). I introduced a mean-reverting component (short-term return reversal) and used multiplicative interaction to capture liquidity-panic states while reducing the smoothing window to improve adaptivity.

## Insights used
- Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.
- Test multiplicative interaction terms (flow * gap) to focus on states where information and flow alignment are strongest.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR window from 60 to 20 to improve signal responsiveness and reduce autocorrelation.** — High autocorrelation (0.997) suggests an overly stale signal; a shorter decay window forces the factor to capture recent information faster, improving IC decay horizons.
2. **Integrated TS_RANK(ret, 5) mean-reversion component and combined it with flow signals via multiplicative interaction.** — Linear additive signals often wash out; multiplicative interactions act as a gate, ensuring the signal is only active when both flow intensity and mean-reversion pressure align.

