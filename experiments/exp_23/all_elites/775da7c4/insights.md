# Factor `775da7c4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d1435f29`; explore=`ae6c6a0d`; inspirations=`59f63c06`, `9e3f0d53`

## Why this mutation
This mutation combines the price-range mechanism of Parent 2 with a volume-weighted liquidity adjustment suggested by Parent 1's inputs. By applying DECAYLINEAR to the resulting signal, we reduce turnover and increase signal persistence, directly addressing the high-turnover failure identified in Parent 2.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (309.4) is extremely high, causing a 0.774 penalty. Use DECAYLINEAR or EMA to smooth the factor and lower turnover without sacrificing the underlying range-relative mechanism.
- [new_mechanism][beneficial][high]: Integrate volume-weighted price pressure by replacing the raw range position with (close-low)/(high-low) * volume_ratio, capturing liquidity dynamics instead of pure price-range mean reversion.
- [strategy_mutation][fragile][medium]: Current signal is raw price-based (high). Incorporate cross-sectional normalization using ZSCORE or SCALE after the IMAX operation to ensure the factor is cross-sectionally robust and centered.

## Concrete changes from the parent
1. **Integrated a volume-weighted range oscillator with DECAYLINEAR smoothing.** — Replacing simple range ratios with volume-weighted metrics captures liquidity-informed price pressure, while DECAYLINEAR smoothing ensures lower turnover and higher autocorrelation, essential for reducing the turnover penalty.
2. **Applied cross-sectional ZSCORE to the final factor output.** — ZSCORE normalization ensures the factor distribution is robust across the cross-section, mitigating the effects of outliers and improving the stability of the ranking across different market liquidity conditions.

