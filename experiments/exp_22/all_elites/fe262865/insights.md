# Factor `fe262865` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb4dd125`; explore=`ceb54cfa`; inspirations=`50543880`, `33ce39df`

## Why this mutation
This solution addresses the style-correlation and signal-responsiveness issues by replacing the price-volume partition with a liquidity-adjusted intraday momentum mechanism. It incorporates explicit beta-residualization to improve alpha purity and utilizes volume-weighted drift to capture institutional execution persistence.

## Insights used
- The current Volume Pressure mechanism is a clone-prone style (style_max_corr=0.85). Introduce structural diversity by replacing price-based volume partitioning with liquidity-adjusted metrics like Amihud or turnover-volume correlation to lower style correlation.
- Implement a 'gap' component using (open - close.shift(1)) to capture overnight information, as the current factor ignores intraday vs overnight decomposition, which is a rich independent anomaly source.
- Current signal relies on volume conditioned by price direction. Add a market-beta residualization (REGBETA) to the factor itself to ensure the ranking captures stock-specific skill rather than market-wide volume trends.

## Concrete changes from the parent
1. **Integrated overnight gap and intraday drift components.** — Separating overnight returns (open/close.shift(1)) and intraday drift (close/open) provides a clearer microstructure decomposition, capturing distinct informational anomalies that simple return metrics miss.
2. **Added beta-residualization via REGBETA.** — Subtracting market-beta exposure ensures the signal focuses on stock-specific alpha rather than market-wide volume trends, improving the beta-neutral performance of the ranking.
3. **Utilized a volume-weighted liquidity penalty.** — Incorporating trading volume and price volatility as a liquidity discount term reduces the signal's exposure to noisy or illiquid stocks, increasing robustness.

