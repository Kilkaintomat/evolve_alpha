# Factor `bb37619a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9cbed0db`; explore=`c175950c`; inspirations=`88a25a35`, `3d70a220`

## Why this mutation
The current factor suffers from extreme signal turnover and style redundancy with momentum. I will replace the redundant SMA momentum with a combined idiosyncratic-microstructure signal that utilizes volume-price divergence (VWAP) and idiosyncratic return decay to improve signal quality while maintaining market neutrality.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism relies on 20-bar momentum (SMA(ret20)). High signal turnover (272.4) and extreme autocorrelation (0.994) indicate stale, redundant momentum signaling. Replace momentum with intraday microstructure metrics like VWAP-relative pricing or volume-weighted reversal.
- [mechanism_design][beneficial][high]: Information decay (ic_decay_horizon_raw=8.5) is too slow for the cost structure. Introduce intraday volatility, such as Parkinson range or volume-price divergence, to capture faster alpha components that do not rely on slow momentum.

## Concrete changes from the parent
1. **Replace simple price momentum with a composite idiosyncratic-microstructure alpha.** — Simple momentum is style-saturated and high-turnover. By shifting to idiosyncratic returns (beta-residual) combined with volume-price divergence, we capture structural microstructure frictions rather than trending price movements, improving information decay and reducing turnover penalties.
2. **Increase smoothing frequency via DECAYLINEAR to lower signal turnover.** — The high turnover regularizer (0.681) is a primary fitness drain. Replacing simple SMA with a linear decay model on the idiosyncratic alpha component provides a better balance between signal persistence and responsiveness to new data.

