# Factor `d791ae88` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cca90676`; explore=`c8c6f878`; inspirations=`08fe2606`, `ed7e092a`

## Why this mutation
The current factor suffers from high style correlation and excessive turnover. By incorporating a non-linear log-transformed liquidity measure and penalizing tail risk with a Parkinson-range volatility term, we diversify the alpha mechanism while maintaining structural integrity.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (34.7) is inefficient; the autocorrelation 0.945 suggests slow decay. Reduce decay window (45) to 20-30 or adjust weights to favor microstructure features with shorter information horizons.
- [strategy_mutation][beneficial][high]: Style correlation (0.769) is high. Replace vol_adj_ret (momentum-like) with an Amihud liquidity shock or overnight-gap anomaly to lower style_max_corr and improve diversification.
- [strategy_mutation][beneficial][high]: Martin_recency is poor (-3.016). Add a Parkinson range-based volatility term (high/low) to the signal construction to better penalize names with high tail risk during drawdown periods.

## Concrete changes from the parent
1. **Introduced a non-linear log-transform for liquidity normalization; specifically replaced linear turnover scaling with log-transformed turnover relative to 120-day mean volume.** — Linear scaling often over-penalizes moderate outliers; logarithmic transformation captures the regime-dependent impact of liquidity shocks more effectively without scaling extremes.
2. **Incorporated a Parkinson-range volatility penalty; specifically subtracted a 20-day rolling mean of (log(high) - log(low))^2 from the base signal.** — This penalizes high-tail-risk names, directly addressing the poor Martin recency by reducing exposure to names prone to sudden, volatile drawdowns.
3. **Reduced smoothing window and replaced momentum-like components; specifically reduced DECAYLINEAR from 45 to 25 and replaced vol_adj_ret with an overnight gap anomaly.** — Lowering the decay window accelerates alpha capture while the overnight gap provides a non-momentum signal source, reducing style correlation with canonical trend-following factors.

