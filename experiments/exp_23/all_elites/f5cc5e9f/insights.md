# Factor `f5cc5e9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed4f1acf`; explore=`f5630865`; inspirations=`57e81efd`, `4a47e48d`

## Why this mutation
The factor is currently a high-performing momentum clone with high style correlation. I am introducing a cross-sectional market lead-lag component (beta to lagged market return) and an Amihud-shock liquidity factor to differentiate the signal, while using a shorter 60-day Parkinson range to improve responsiveness to recent market stress.

## Insights used
- Factor turnover is high (112.8), causing a 0.282 penalty.
- Style_max_corr is high (0.862), indicating the factor is a momentum clone.
- The Parkinson range component uses a static 120-day DECAYLINEAR, which may over-smooth during volatility clusters.

## Concrete changes from the parent
1. **Integration of market lead-lag and abnormal liquidity signals to reduce style correlation.** — By incorporating sensitivity to lagged market returns, the factor captures lead-lag effects which are distinct from pure residual momentum. Adding an abnormal Amihud liquidity measure captures microstructure friction, helping to lower style_max_corr.
2. **Transition to adaptive windowing for volatility components.** — Replacing static 120-day windows with 60-day windows for Parkinson volatility better aligns the signal with recent volatility clusters, addressing the rigidity of the previous implementation and improving Martin recency.

