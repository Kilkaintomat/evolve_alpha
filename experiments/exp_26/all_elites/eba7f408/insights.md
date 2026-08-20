# Factor `eba7f408` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`856b7297`; explore=`8dbbbebb`; inspirations=`5b023ca6`, `908c3363`

## Why this mutation
The current momentum-based signal is redundant (style_max_corr=0.868) and suffers from excessive turnover costs. By shifting to a volume-conditioned microstructure mechanism—specifically the interaction between price divergence from VWAP and abnormal trading volume—we introduce a novel signal that exploits microstructure frictions rather than just price trends, while increasing signal stability to reduce turnover.

## Insights used
- mechanism_diversification
- turnover_optimization
- new_mechanism

## Concrete changes from the parent
1. **Integrated a volume-conditioned microstructure pressure signal by calculating the price-to-VWAP divergence and scaling it by daily abnormal volume.** — This moves the factor away from price-only momentum, creating a unique mechanism that thrives on liquidity shocks and microstructure imbalances, reducing style correlation and providing a more robust alpha source than simple RSI-like signals.
2. **Applied stronger temporal smoothing using DECAYLINEAR on the composite signal.** — High turnover (114.4) was significantly penalizing fitness; smoothing the final output with a decay-based window increases rank consistency and reduces the cumulative trading costs, meeting the regularizer threshold.
3. **Adopted beta-residualized return components rather than raw returns.** — Exploiting the insight that the factor performs better in beta-neutral applications, we explicitly remove market beta exposure before signal construction to sharpen the idiosyncratic alpha.

