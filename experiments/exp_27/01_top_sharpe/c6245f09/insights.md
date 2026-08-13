# Factor `c6245f09` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dd48bcef`; explore=`9b91aada`; inspirations=`45f1e0d9`, `fbbe88a5`

## Why this mutation
This mutation preserves the proven trade-price interaction mechanism while addressing the harmful high autocorrelation and turnover drag by introducing a non-linear SIGNEDPOWER signal amplification and a shorter-term microstructure drift component. By blending these with an overnight price jump component, we target a more diverse alpha source, aiming to improve RankIC and reduce style correlation.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_discovery][fragile][high]
- [indicator_innovation][neutral][high]

## Concrete changes from the parent
1. **Reduced smoothing window and applied non-linear signal transformation; specifically decreased DECAYLINEAR span from 30 to 15 and wrapped the raw signal in SIGNEDPOWER(., 0.5) before ranking.** — High autocorrelation (0.989) indicated a rigid signal; shorter decay increases turnover responsiveness, while SIGNEDPOWER helps amplify high-conviction microstructure moves, which should reduce the turnover-regularized fitness penalty.
2. **Introduced an overnight gap component; specifically added (open / close.shift(1) - 1) as an independent feature in the composite signal.** — Overnight price discovery is an underexplored alpha source on MOEX; adding this component captures microstructure information distinct from intraday VWAP pressure, helping to reduce style correlation with momentum clones.
3. **Refined the microstructure drift component; specifically replaced the 5-bar mean-reversion with a volatility-normalized 5-bar return to improve signal robustness.** — Normalizing the drift by recent volatility prevents high-volatility, low-information days from dominating the signal, which is critical for maintaining consistency in the beta-neutral book.

