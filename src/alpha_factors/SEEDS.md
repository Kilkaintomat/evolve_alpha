# Initial alpha-factor seed pool

Files are numbered `seed_<n>_<slug>.py`, n = 1..54. Each seed is a wide
`entrypoint(panel) -> (begin, secid)` factor using only `helper` operators (plus plain
trailing pandas ops) and the exposed panel columns; higher value means stronger expected
out-performance, and the ТЗ walk-forward buys the TOP of the ranking (long-only top-K with a
RUONIA cash leg), so the top of every ranking is the side that matters. Every seed body
carries brief line comments (in Russian) that double as documentation for the LLM mutator.
No fundamentals anywhere: prices, volumes, dividends, index and macro reference series only.

Seeds 1-24 implement the original 24-factor taxonomy of report _2 (taxonomy #5 industry
momentum is omitted: no sector classification in the data). Seeds 25-39 came from the first
literature sweep (101 Alphas, Qlib Alpha158, overnight/price-volume/liquidity anomalies,
MOEX-specific evidence). Seeds 40-54 were added 2026-07-02 for the ТЗ long-only Calmar
objective: conditional reversals, calendar seasonality, dividend-season anticipation,
range-based and term-structure volatility, market lead-lag, macro-beta regimes, VWAP
pressure, sign-consistency momentum, and the stock's own trailing Calmar.

| # | file | category | factor | reference | data |
|---|------|----------|--------|-----------|------|
| 1 | seed_1_mom_12_1 | Momentum | 12-1 price momentum | Jegadeesh-Titman 1993 | adj_close |
| 2 | seed_2_mom_6_1 | Momentum | 6-1 intermediate momentum | - | adj_close |
| 3 | seed_3_mom_12_7_echo | Momentum | 12-7 echo momentum | Novy-Marx 2012 | adj_close |
| 4 | seed_4_resid_mom | Momentum | residual momentum | Blitz-Huij-Martens 2011 | ret, mkt_ret |
| 5 | seed_5_trend_ownret | Momentum | vol-scaled time-series trend | Moskowitz-Ooi-Pedersen 2012 | ret |
| 6 | seed_6_high_52w | Momentum | 52-week high | George-Hwang 2004 | adj_close |
| 7 | seed_7_reversal_1m | Reversal | short-term reversal | Jegadeesh 1990; Lehmann 1990 | adj_close |
| 8 | seed_8_reversal_lt | Reversal | long-term reversal (24-13m) | De Bondt-Thaler 1985 | adj_close |
| 9 | seed_9_resid_reversal | Reversal | residual reversal | Blitz et al 2013 | ret, mkt_ret |
| 10 | seed_10_divyield | Value | dividend yield | Litzenberger-Ramaswamy 1979 | div_yield |
| 11 | seed_11_ivol | Low risk | idiosyncratic volatility | Ang-Hodrick-Xing-Zhang 2006 | ret, mkt_ret |
| 12 | seed_12_lowvol_total | Low risk | total volatility | - | ret |
| 13 | seed_13_lowbeta | Low risk | low beta | - | ret, mkt_ret |
| 14 | seed_14_bab | Low risk | betting against beta (63-bar) | Frazzini-Pedersen 2014 | ret, mkt_ret |
| 15 | seed_15_amihud | Liquidity | Amihud illiquidity | Amihud 2002 | ret, value |
| 16 | seed_16_turnover | Liquidity | turnover | Datar-Naik-Radcliffe 1998 | turnover |
| 17 | seed_17_spread_cs | Liquidity | Corwin-Schultz spread | Corwin-Schultz 2012 | high, low |
| 18 | seed_18_liq_beta | Liquidity | market-liquidity beta (reworked 07-02) | Pastor-Stambaugh 2003 | ret, value |
| 19 | seed_19_max_daily | Lottery | MAX daily return | Bali-Cakici-Whitelaw 2011 | ret |
| 20 | seed_20_idio_skew | Skewness | idiosyncratic skewness | Boyer-Mitton-Vorkink 2010 | ret, mkt_ret |
| 21 | seed_21_coskewness | Skewness | coskewness | Harvey-Siddique 2000 | ret, mkt_ret |
| 22 | seed_22_price_ma | Technical | price vs moving average | Brock-Lakonishok-LeBaron 1992 | adj_close |
| 23 | seed_23_alpha101 | Technical | smoothed Alpha#101 (reworked 07-02) | Kakushadze 2016 | OHLC |
| 24 | seed_24_alpha006 | Technical | formulaic Alpha#6 | Kakushadze 2016 | open, volume |
| 25 | seed_25_reversal_11_12 | Reversal | 11-12 month reversal (MOEX evidence) | Teplova-Mikova 2016 | adj_close |
| 26 | seed_26_fip_mom | Momentum | frog-in-the-pan continuity x momentum | Da-Gurun-Warachka 2014 | adj_close, ret |
| 27 | seed_27_mom_volume | Momentum | volume-conditioned momentum | Lee-Swaminathan 2000; Teplova-Tomtosov 2021 | adj_close, turnover |
| 28 | seed_28_abnormal_volume | Attention | high-volume return premium | Gervais-Kaniel-Mingelgrin 2001 | volume |
| 29 | seed_29_obv_slope | Price-volume | on-balance-volume slope | Granville 1963 (heuristic) | adj_close, volume |
| 30 | seed_30_clv_cmf | Price-volume | Chaikin money flow (CLV) | Chaikin (heuristic) | OHLC, volume |
| 31 | seed_31_cord_retvol | Price-volume | return / volume-change correlation | Qlib CORD; Kakushadze #2/#13 | ret, volume |
| 32 | seed_32_rsv_channel | Technical | 20-day channel position (RSV) | Donchian; Qlib RSV | high, low, close |
| 33 | seed_33_trend_quality | Technical | signed trend R-squared | Qlib RSQR | adj_close |
| 34 | seed_34_vol_of_vol | Low risk | volatility of volatility | Baltussen et al 2018 | ret |
| 35 | seed_35_downside_beta | Risk asymmetry | downside-beta asymmetry | Ang-Chen-Xing 2006 | ret, mkt_ret |
| 36 | seed_36_tug_of_war | Overnight | intraday-minus-overnight persistence | Lou-Polk-Skouras 2019 | open, close |
| 37 | seed_37_overnight_rev | Overnight | overnight-return reversal | Berkman et al 2012 | open, close |
| 38 | seed_38_alpha012 | Technical | smoothed Alpha#12 (reworked 07-02) | Kakushadze 2016 | adj_close, volume |
| 39 | seed_39_fx_beta_cond | Macro (exp.) | FX beta x ruble-trend regime | Saleem-Vaihekoski 2007 | ret, usdrub |
| 40 | seed_40_rev_quiet | Reversal | quiet reversal (low-turnover dips) | Lee-Swaminathan 2000 | adj_close, turnover |
| 41 | seed_41_panic_bounce | Reversal | 5d drop x volume spike (liquidity provision) | Nagel 2012 | adj_close, volume |
| 42 | seed_42_div_season | Value/seasonal | dividend-season anticipation (past same-month payouts) | ex-day run-up literature | dividend, close |
| 43 | seed_43_seasonal_month | Seasonality | same-calendar-month seasonality | Heston-Sadka 2008 | ret |
| 44 | seed_44_parkinson_lowvol | Low risk | Parkinson range volatility, long low | Parkinson 1980 | high, low |
| 45 | seed_45_vol_term | Low risk | vol term structure (fresh-shock flag) | - | ret |
| 46 | seed_46_lead_lag | Lead-lag | beta to lagged market x today's move | Lo-MacKinlay 1990 | ret, mkt_ret |
| 47 | seed_47_brent_beta_cond | Macro (exp.) | oil beta x Brent-trend regime | Boons et al | ret, brent |
| 48 | seed_48_rate_beta_cond | Macro (exp.) | rate beta x RUONIA-trend regime | - | ret, ruonia |
| 49 | seed_49_close_vs_vwap | Price-volume | closing pressure vs VWAP | WQ Alpha#41 kin | close, vwap |
| 50 | seed_50_consistency | Momentum | sign-only consistency (up-day share) | Grinblatt-Moskowitz 2004; Qlib CNTD | ret |
| 51 | seed_51_own_calmar | Path quality | stock's own trailing Calmar (Ulcer-style) | Atilgan et al 2020 kin | adj_close |
| 52 | seed_52_trend_multi_ma | Technical | multi-horizon trend agreement (7 MA blend) | Han-Zhou-Zhu 2016 | adj_close |
| 53 | seed_53_low_mktcorr | Low risk | betting against correlation | Asness-Frazzini-Gormsen-Pedersen 2020 | ret, mkt_ret |
| 54 | seed_54_shallow_mdd | Path quality | shallow trailing drawdown | Goldberg-Mouti 2022 | adj_close |
| 55 | seed_55_lead_lag_slow | Lead-lag | DECAYLINEAR-slowed market echo (#46 twin) | Lo-MacKinlay 1990 | ret, mkt_ret |
| 56 | seed_56_panic_bounce_slow | Reversal | decay-accumulated panic bounce (#41 twin) | Nagel 2012 | adj_close, volume |
| 57 | seed_57_vwap_press_slow | Price-volume | quarterly VWAP-pressure footprint (#49 twin) | WQ Alpha#41 kin | close, vwap |
| 58 | seed_58_tug_of_war_slow | Overnight | quarterly tug-of-war legs (#36 twin) | Lou-Polk-Skouras 2019 | open, close |
| 59 | seed_59_attention_slow | Attention | decay-accumulated volume surge (#28 twin) | Gervais et al 2001 | volume |
| 60 | seed_60_alpha006_slow | Technical | monthly quiet-accumulation Alpha#6 (#24 twin) | Kakushadze 2016 | open, volume |

Reworks of 2026-07-02: #18 replaced the weak signed-volume-correlation proxy with a proper
market-liquidity beta (rolling beta to smoothed changes of the market-wide Amihud level);
#23 and #38 trade DECAYLINEAR(10)-smoothed versions of their one-day alphas, because the ТЗ
execution (decide t, fill t+1) kills raw daily signals while their smoothed trends keep the
tradable-horizon IC.

Seeds 55-60 (2026-07-09, exp_11 seed audit): slowed DECAYLINEAR twins of the six
highest-turnover seeds (#24 #28 #36 #41 #46 #49, raw 100-254x annual gross turnover on the
tail-signal book), so the overnight / lead-lag / attention / vwap-pressure mechanism
families enter the archive ALIVE under the ricir fitness with its turnover penalty (the
raw versions kept for documentation). Measured under the exp_11 contour: #58 fit +2.19
(21x vs 103x raw), #57 +1.00, #60 +0.66; #55/#56/#59 stay negative — the lead-lag,
panic-bounce and attention premia are weak or sign-flipped in the recency-weighted window,
which is information about the regime, not a smoothing artifact.

Proxy notes: #16 uses a static ISSUESIZE for the turnover ratio; #34 proxies option-implied
vol-of-vol with realized vol; #36/#37 overnight legs cross dividend gaps on ex-dates (raw
open/close); #39/#47/#48 are regime-conditioned by design and flagged experimental; #42/#43
need ~2 years of same-month history before emitting (coverage burns early train bars);
#51 floors the trailing drawdown at 2% to avoid dividing by ~0 on monotone risers.
Deliberately skipped: WorldQuant alphas needing IndNeutralize (no sector map) or carrying
many-digit fitted constants (#58+, overfit signature); turn-of-month/weekday overlays (no
cross-sectional dispersion without interactions, untested on MOEX); ex-dividend drift from a
FORWARD calendar (look-ahead; #42 is the causal, history-based version of the idea).

All seeds are past-only (trailing windows, positive shifts, cumulative sums) and verified via
`scripts/smoke_eval.py`: execution + ТЗ walk-forward validity (coverage >= 0.5) + the
prefix-replay leak check from `factor_research.leakcheck` on every seed.
