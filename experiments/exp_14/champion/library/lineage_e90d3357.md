# Происхождение фактора e90d3357 (exp_14)

## Шаг 0: ac53d89a (seed_14_bab)
- поколение: 1; fitness: 7.437077441076373
- стартовый сид (initial_program)

## Шаг 1: 85944c56
- поколение: 2; fitness: 6.1044579225427515
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: ac53d89a, e3dc9d1d
- обоснование LLM: We combine the structural stability of Parent 1's low-beta concept with Parent 2's price pressure concept, mediated by overnight gap behavior to solve the high niche similarity and high turnover issues. By smoothing the combined signal with a longer-horizon decay, we ensure low annual turnover and robust performance across regimes.
  - изменение: Introduced a slow-decaying low-beta interaction with overnight gap and intraday pressure to capture higher-alpha, style-differentiated behaviors.
  - изменение: Implemented a long-window linear decay smoothing (DECAYLINEAR with 42 bars) on the combined ranking matrix.

## Шаг 2: 5b0d76e9
- поколение: 5; fitness: 7.892839220914572
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 85944c56, 2c538d58
- обоснование LLM: This strategy synthesizes Parent 2's highly successful volume-conditioned VWAP pressure mechanism (which has an incredibly low style correlation) with Parent 1's robust price pressure architecture (overnight gaps and intraday ranges normalized by rolling volatility). By cross-conditioning the highly-predictive VWAP pressure factor with the normalized intraday buying pressure, we construct a powerful joint-signal that remains highly diversified from standard style factors.
  - изменение: Synthesized Parent 2's risk-adjusted VWAP pressure with Parent 1's daily price range and overnight gap framework, creating a robust, multi-dimensional flow index.
  - изменение: Replaced un-normalized daily return volatility with cross-sectionally stable rolling standard deviation of close prices over a robust 42-day window.
  - изменение: Preserved the highly effective EMA(21) filter on final cross-sectional ranks.

## Шаг 3: e90d3357
- поколение: 6; fitness: 5.5890612134326885
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 5b0d76e9, 370b7d62
- обоснование LLM: I will synthesize the robust multi-factor price-volume flow concept from Parent 1 with the highly stable, low-turnover smoothing mechanism (DECAYLINEAR) from Parent 2. Crucially, I will act on the [turnover_reduction] insight by applying the smoothing step (EMA/DECAYLINEAR) on the raw signals prior to the global cross-sectional RANK, rather than smoothing the post-ranked matrix, which preserves clean monotonic relationships. I will also incorporate the [new_mechanism_search] and [normalization_fragility] insights by using log-differences for scale invariance and utilizing VWAP pressure and ruble turnover to reduce correlation to canonical styles.
  - изменение: Apply exponential smoothing and linear decay on signals before cross-sectional RANK to avoid ranking-distortion noise; specifically, compute the raw multi-factor pressure blend, apply EMA and DECAYLINEAR to it directly, and only rank the resulting smoothed matrix.
  - изменение: Replace vulnerable division-based overnight gap calculations with scale-invariant log-returns; specifically, calculate overnight gap as LOG(open) - LOG(previous close).
  - изменение: Condition intraday VWAP pressure using relative value turnover to isolate institutional flow from retail noise; specifically, multiply the close-to-vwap log difference by the ratio of short-term value turnover to long-term value turnover.
