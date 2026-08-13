# Factor `573d82a3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf0e3658`; explore=`fcb96177`; inspirations=`17461277`, `2720ecec`

## Why this mutation
This mutation preserves the stable 252d residual trend mechanism while introducing an overnight-intraday gap decomposition to improve signal uniqueness. By conditioning the signal on the gap return, we reduce style correlation with saturated momentum factors and improve responsiveness to information diffusion anomalies.

## Insights used
- strategy_mutation[harmful][high]
- new_mechanism[beneficial][high]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Incorporated an overnight vs intraday return decomposition as an alpha component.** — Overnight price gaps often contain different information than intraday trends; by adding this term, we introduce a new structural signal that reduces reliance on saturated beta-residual momentum models.
2. **Replaced fixed 252d trend-strength weights with a dynamically scaled composite.** — High autocorrelation (0.945) suggested excessive rigidity; introducing a gap-based rotation mechanism allows the model to shift weights towards intraday signals when overnight price action is noisy.

