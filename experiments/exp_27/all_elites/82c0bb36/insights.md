# Factor `82c0bb36` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775f0ce7`; explore=`1a71c15c`; inspirations=`70e7d9ce`, `5fc6066c`

## Why this mutation
The current mechanism is too stable (autocorr 0.997), leading to high turnover penalties and poor intraday responsiveness. By incorporating a daily return reversal component and optimizing the decay window, we aim to capture better short-term mean reversion and reduce the style correlation caused by over-reliance on a simple Amihud liquidity gate.

## Insights used
- Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.
- The liquidity_gate using Amihud suppresses signal too aggressively (style_max_corr 0.837). Replace this with a relative volume rank or volatility-weighted signal to reduce style correlation.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 60 to 20.** — High autocorrelation indicates excessive signal persistence; a shorter decay window makes the strategy more responsive to recent intraday shocks and reduces the information decay horizon.
2. **Integrated short-term mean reversion component using TS_RANK(ret, 5).** — Capturing daily return reversal adds a fast-moving signal component that complements the slower flow and gap indicators, diversifying the alpha beyond pure trend-following.
3. **Replaced aggressive Amihud-based liquidity gate with a relative volume rank.** — A structural liquidity gate based on relative volume is more robust and less correlated with price-based style factors than Amihud, which helps in reducing style_max_corr.

