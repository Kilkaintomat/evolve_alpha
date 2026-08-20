# Factor `694a0d98` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed282f42`; explore=`bc8dc20f`; inspirations=`8a49ffde`, `feec0956`

## Why this mutation
This mutation preserves the dual-signal momentum/divergence framework while addressing the identified volatility and turnover issues through decay-linear smoothing and volatility-based weighting. By integrating an open/close gap component, we diversify the mechanism away from pure momentum and improve the signal's information horizon.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][rigid][medium]

## Concrete changes from the parent
1. **Introduced DECAYLINEAR to smooth momentum and divergence components.** — High signal turnover (211.4) was penalizing fitness; applying DECAYLINEAR reduces transient noise and stabilizes the ranking, which is crucial for lowering turnover costs.
2. **Incorporated overnight gap component (open - close.shift(1)) as a third signal.** — The current signal ignores overnight information; adding an open/close decomposition diversifies the mechanism, capturing overnight risk premia and reducing reliance on purely intraday VWAP pressure.
3. **Applied inverse-volatility weighting to the signal components.** — Weighting components by their inverse 60-bar volatility prevents noisier signals from dominating the cross-section, which was previously observed to weaken RankIC.

