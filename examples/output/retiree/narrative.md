# A fictional retiree: withdrawals, sequence risk, and regime shifts

Not financial advice. This is an educational reading of synthetic analysis from riaguard. riaguard and riaguard-sims analyze and alert only. They never place trades, never connect to a broker, and never recommend a security or a transaction. The people and businesses here are fictional. No real person, account, or market data is used. Choices about real money belong with the reader and, where appropriate, a qualified adviser.

**Persona.** Jordan Hale is a fictional retiree created for this simulation. Jordan is not a real person. The portfolio value and the withdrawal are scenario assumptions, not an account.

**Engine.** `python` via `python -m riaguard`.

**Contract.** `riaguard.cli.v1`. Each step sends one JSON request and reads one JSON response. This driver does not import riaguard.

Backticked `name=value` tokens are the JSON encoding of a field from that step's CLI response, so they can be checked against `result.json`.

## 1. Synthetic calm regime

**Why.** The first half of the fictional portfolio is a seeded path with a small positive drift and modest volatility. It is generated inside riaguard, not taken from a market.

**Call.** `data.synthetic_prices`

riaguard built the calm regime with data.synthetic_prices. The request fixed seed 101, 504 bars, mu 0.00045, sigma 0.008, cycle_period 60, cycle_amp 0.0, starting 2019-01-02. Those are the only inputs. Nothing was read from a market feed.

The response runs from 2019-01-02 to 2020-12-07, 504 closes. The first close is `close[0]=99.41459819305352` and the last close is `close[-1]=108.6449857404239`. Last divided by first, minus one, is 9.28%. That ratio is arithmetic on the closes the CLI returned.

## 2. Synthetic stressed regime

**Why.** The second half uses a different seed, a negative drift, and a wider volatility. Its start date is the day after the calm series ends, so the stitched calendar keeps moving forward. The file's other stress parameters stay fixed.

**Call.** `data.synthetic_prices`

riaguard built the stressed regime with data.synthetic_prices. The request fixed seed 202, 504 bars, mu -0.00015, sigma 0.022, cycle_period 40, cycle_amp 0.02, starting 2020-12-08. Those are the only inputs. Nothing was read from a market feed.

The response runs from 2020-12-08 to 2022-11-11, 504 closes. The first close is `close[0]=104.0506743431999` and the last close is `close[-1]=51.849859054664655`. Last divided by first, minus one, is -50.17%. That ratio is arithmetic on the closes the CLI returned.

## 3. Quality check on the calm-regime bars

**Why.** Each regime is checked on its own before the driver stitches them. A stitch should not hide a bad bar.

**Call.** `quality.check_bars`

quality.check_bars read the calm-regime bars and reported `rows=504`, `ok=true`, `duplicate_timestamps=0`, `non_monotonic=false`, `nan_rows=0`, `non_positive_price=0`, `ohlc_inconsistent=0`, and `negative_volume=0`. It flagged 0 suspect bad ticks, 0 missing sessions, and 16 unexpected sessions (first dates: 2019-01-21, 2019-02-18, 2019-04-19, 2019-05-27, 2019-07-04). A synthetic business-day calendar still includes weekday exchange holidays, and the checker treats those dates as unexpected. That is the calendar, not a broken print. ok is about duplicates, order, missing numbers, non-positive prices, and OHLC consistency.

## 4. Quality check on the stressed-regime bars

**Why.** Each regime is checked on its own before the driver stitches them. A stitch should not hide a bad bar.

**Call.** `quality.check_bars`

quality.check_bars read the stressed-regime bars and reported `rows=504`, `ok=true`, `duplicate_timestamps=0`, `non_monotonic=false`, `nan_rows=0`, `non_positive_price=0`, `ohlc_inconsistent=0`, and `negative_volume=0`. It flagged 0 suspect bad ticks, 0 missing sessions, and 17 unexpected sessions (first dates: 2020-12-25, 2021-01-01, 2021-01-18, 2021-02-15, 2021-04-02). A synthetic business-day calendar still includes weekday exchange holidays, and the checker treats those dates as unexpected. That is the calendar, not a broken print. ok is about duplicates, order, missing numbers, non-positive prices, and OHLC consistency.

## 5. Metrics before any withdrawal

**Why.** These are the stitched synthetic market returns, with no dollars taken out. They are the baseline the withdrawal paths are compared with.

**Call.** `metrics.summary`

The driver stitched 504 calm closes to the stressed closes after scaling the stressed path so it starts at the last calm close. The first stressed bar kept in the stitch is 2020-12-09 (bar 504), close `close=107.23525502391955`. The market-return series below is the close-to-close change of that stitch, with a leading 0. No withdrawal has been applied yet.

metrics.summary on the stitched market returns, with no withdrawal reported `CAGR=-0.14108531915573186`, `vol=0.27016119494954344`, `Sharpe=-0.42754671082125956`, `Sortino=-0.5834313331998671`, `Calmar=-0.21108551665702444`, `maxDD=-0.6683799125118084`, `maxDD_bars=436`, `hit_rate=0.5014895729890765`, `PSR0=0.1962802236714401`. In percent, CAGR is -14.11%, vol is 27.02%, and maxDD is -66.84%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target.

## 6. Metrics with the withdrawal in calendar order

**Why.** The driver applies a fixed dollar withdrawal after each bar's market return, then asks riaguard for metrics on those withdrawal-adjusted returns. The dollar balance is bookkeeping in this driver. The Sharpe, drawdown, and related fields come from the CLI.

**Call.** `metrics.summary`

metrics.summary on the calendar-order withdrawal reported `CAGR=-0.18447519554632108`, `vol=0.2701827791457023`, `Sharpe=-0.619187383840042`, `Sortino=-0.8376137595348374`, `Calmar=-0.2681583937866037`, `maxDD=-0.6879336982198796`, `maxDD_bars=451`, `hit_rate=0.49950347567030784`, `PSR0=0.10777383814746339`. In percent, CAGR is -18.45%, vol is 27.02%, and maxDD is -68.79%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target. The returns sent to that call are not the raw market returns. The driver started from $800,000.00, applied each market or strategy return, then withdrew $142.86 when the balance could pay it. Total withdrawn was $143,714.29. Ending balance was $354,152.35. The balance stayed above zero on every bar. Those dollar figures are this driver's arithmetic. The CAGR, Sharpe, maxDD, and the other named fields above are what the CLI returned for the withdrawal-adjusted return series.

## 7. Metrics with the same returns reversed

**Why.** Sequence risk is the same multiset of returns in the opposite order, with the same dollar withdrawal. Only the order changes. The driver reverses the series and riaguard scores the result.

**Call.** `metrics.summary`

metrics.summary on the reversed-order withdrawal reported `CAGR=-0.2225980475574615`, `vol=0.27002911244769906`, `Sharpe=-0.7968091538160803`, `Sortino=-1.0703472601899553`, `Calmar=-0.3226099525426565`, `maxDD=-0.6899912597334668`, `maxDD_bars=983`, `hit_rate=0.49652432969215493`, `PSR0=0.055515765544781576`. In percent, CAGR is -22.26%, vol is 27.00%, and maxDD is -69.00%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target. The returns sent to that call are not the raw market returns. The driver started from $800,000.00, applied each market or strategy return, then withdrew $142.86 when the balance could pay it. Total withdrawn was $143,714.29. Ending balance was $292,486.91. The balance stayed above zero on every bar. Those dollar figures are this driver's arithmetic. The CAGR, Sharpe, maxDD, and the other named fields above are what the CLI returned for the withdrawal-adjusted return series.

## 8. Drawdown path while withdrawing in calendar order

**Why.** The summary's maxDD is one number. The drawdown series shows how deep the withdrawal-adjusted equity sat, bar by bar, on the calendar-order path.

**Call.** `metrics.drawdown`

metrics.drawdown on the calendar-order withdrawal path bottomed at `drawdown=-0.6879336982198796` (-68.79%) at 2022-10-11T00:00:00+00:00. That is the withdrawal-adjusted equity divided by its running peak, minus one, at the worst bar.

## 9. Drawdown path while withdrawing in reverse order

**Why.** The same drawdown op on the reversed path shows whether the worst trough depended on the order of the returns.

**Call.** `metrics.drawdown`

metrics.drawdown on the reversed-order withdrawal path bottomed at `drawdown=-0.6899912597334668` (-69.00%) at bar 255. That is the withdrawal-adjusted equity divided by its running peak, minus one, at the worst bar.

## 10. Regime slope of the stitched portfolio

**Why.** A causal Kalman trend on the log of the stitched index describes when the fictional portfolio's level was rising or falling. The stressed regime begins at a known bar, so a reader can see whether the slope turned down there.

**Call.** `streaming.kalman_trend`

streaming.kalman_trend on the log of the stitched index returned a level and a slope per bar. At the start of the stressed regime (2020-12-09) the slope is `slope=0.0010956321702990047` and the level is `level=4.67642972215737`. On the last bar the slope is `slope=0.0003140773172482528` and the level is `level=3.9746415846480265`. After a 20-bar warmup, the slope is negative on 206 of 484 calm-regime bars (43%) and on 288 of 503 stressed bars (57%). A higher share of negative slopes in the second half is the filter's way of saying the stressed synthetic regime spent more time drifting down. The slope is an estimate from past and current bars only. It does not say the next year will repeat the stress.

## 11. Unusual market moves around the regime change

**Why.** A rolling z-score on the stitched market returns, before withdrawals, flags bars that were extreme versus their own recent window.

**Call.** `streaming.rolling_zscore`

streaming.rolling_zscore used a window of 40 bars. 41 bars reached absolute z of 2.0 or more, 26 of them on or after the stressed regime began. The largest readings were: 2020-12-15 (stressed regime) z `z=3.1916157285077262` on market return `return=0.03605203740667995` (3.61%); 2019-05-01 (calm regime) z `z=-2.8925935446497637` on market return `return=-0.025351978757005122` (-2.54%); 2021-01-29 (stressed regime) z `z=2.847106432419499` on market return `return=0.06809501480562719` (6.81%). Those bars were unusual relative to the recent window. They are not instructions to change the withdrawal.

## 12. Alerts when the Kalman slope changed sign

**Why.** kalman_slope scores the estimated per-bar slope of log price. explain.alerts records each change in the sign of that slope. A sign change is the regime shift this scenario is built to show. The alert is not an order.

**Call.** `explain.alerts`

explain.alerts returned 101 slope sign changes on symbol PORTFOLIO (51 up, 50 down). 44 of them are dated on or after 2020-12-09, the first bar of the stressed regime. A down-cross means the estimated slope moved from non-negative to negative, which is the filter calling a shift from rising or flat to falling. The threshold on this signal is zero because the score is the slope itself.

On 2019-03-13T00:00:00+00:00 the kalman_slope(0.0001, 1e-06) alert for PORTFOLIO recorded `event="direction_change"`, `from=0`, `to=1`, `crossed="up"`, `score=0.001527649139194697`, `threshold=0.0`. Features at that bar: `kalman_level=4.649235449633015`, `kalman_slope=0.001527649139194697`. The config hash on the alert is `config_hash="c373b4018fc85396e50535b90ded606c5c279a7b760dc100e2a76edd7eb7350b"`. The alert's own disclaimer is: "Research alert. Not investment advice. No order was placed."

On 2020-12-10T00:00:00+00:00 the kalman_slope(0.0001, 1e-06) alert for PORTFOLIO recorded `event="direction_change"`, `from=1`, `to=-1`, `crossed="down"`, `score=-0.0003537585307882415`, `threshold=0.0`. Features at that bar: `kalman_level=4.6620584832188285`, `kalman_slope=-0.0003537585307882415`. The config hash on the alert is `config_hash="c373b4018fc85396e50535b90ded606c5c279a7b760dc100e2a76edd7eb7350b"`. The alert's own disclaimer is: "Research alert. Not investment advice. No order was placed."

On 2022-11-11T00:00:00+00:00 the kalman_slope(0.0001, 1e-06) alert for PORTFOLIO recorded `event="direction_change"`, `from=-1`, `to=1`, `crossed="up"`, `score=0.0007398003583239433`, `threshold=0.0`. Features at that bar: `kalman_level=3.984027652165617`, `kalman_slope=0.0007398003583239433`. The config hash on the alert is `config_hash="c373b4018fc85396e50535b90ded606c5c279a7b760dc100e2a76edd7eb7350b"`. The alert's own disclaimer is: "Research alert. Not investment advice. No order was placed."

## 13. Hash of the slope-alert config

**Why.** Re-hashing the config stored on the first alert checks that the hash travels with the record.

**Call.** `explain.config_hash`

explain.config_hash returned `config_hash="c373b4018fc85396e50535b90ded606c5c279a7b760dc100e2a76edd7eb7350b"`. The first alert stores `config_hash="c373b4018fc85396e50535b90ded606c5c279a7b760dc100e2a76edd7eb7350b"`. They match.

## 14. Hypothetical buy-and-hold

**Why.** engine.run with buy-and-hold stays invested in the stitched synthetic index, charging the scenario's costs and waiting one bar before the position earns a return.

**Call.** `engine.run`

engine.run for the buy-and-hold is named `strategy="buy_and_hold"`. CLI stats: `CAGR=-0.14117268080816248` (-14.12%), `vol=0.2701669227879116` (27.02%), `Sharpe=-0.42790815546223865`, `maxDD=-0.668379912511808` (-66.84%), `maxDD_bars=436`, `exposure=0.9990069513406157`, `turnover=0.2502482621648461`, `cost_drag_bps_yr=1.0009930486593843`. These are hypothetical research results on the synthetic stitch. The engine did not place an order.

## 15. Hypothetical volatility-targeted holding

**Why.** The same buy-and-hold direction, scaled so recent realised volatility points at the scenario's vol target and never above 1. When volatility rises, the hypothetical position gets smaller. This is a research sizing rule, not a product recommendation.

**Call.** `engine.run`

engine.run for the volatility-targeted holding is named `strategy="buy_and_hold"`. CLI stats: `CAGR=-0.03132206787209191` (-3.13%), `vol=0.10156913910942424` (10.16%), `Sharpe=-0.2625541589526545`, `maxDD=-0.2492094002004981` (-24.92%), `maxDD_bars=437`, `exposure=0.4996010113571477`, `turnover=3.1473884010120936`, `cost_drag_bps_yr=12.589553604048376`. These are hypothetical research results on the synthetic stitch. The engine did not place an order.

## 16. Hypothetical long-flat EMA overlay

**Why.** A third research path holds the stitched index only when a fast EMA is above a slow EMA. It is here so a later overfitting check has more than one rule to compare. It is not a suggested allocation.

**Call.** `engine.run`

engine.run for the long-flat EMA overlay is named `strategy="ema_cross(20, 80)"`. CLI stats: `CAGR=-0.07032455210126098` (-7.03%), `vol=0.17307359263248` (17.31%), `Sharpe=-0.33467794667665`, `maxDD=-0.4222508471045274` (-42.23%), `maxDD_bars=445`, `exposure=0.37735849056603776`, `turnover=3.503475670307845`, `cost_drag_bps_yr=14.013902681231382`. These are hypothetical research results on the synthetic stitch. The engine did not place an order.

## 17. Withdrawal applied to the buy-and-hold simulation

**Why.** The engine's returns already include simulated costs. The driver then takes the same dollar withdrawal out of a balance that follows those returns, and riaguard scores that combined path.

**Call.** `metrics.summary`

metrics.summary on the buy-and-hold after the withdrawal reported `CAGR=-0.18457723903313406`, `vol=0.2701885111372913`, `Sharpe=-0.6196312296507174`, `Sortino=-0.8381947353410372`, `Calmar=-0.2683031714122328`, `maxDD=-0.6879428150684863`, `maxDD_bars=451`, `hit_rate=0.49950347567030784`, `PSR0=0.10760944077703938`. In percent, CAGR is -18.46%, vol is 27.02%, and maxDD is -68.79%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target. The returns sent to that call are not the raw market returns. The driver started from $800,000.00, applied each market or strategy return, then withdrew $142.86 when the balance could pay it. Total withdrawn was $143,714.29. Ending balance was $353,975.30. The balance stayed above zero on every bar. Those dollar figures are this driver's arithmetic. The CAGR, Sharpe, maxDD, and the other named fields above are what the CLI returned for the withdrawal-adjusted return series.

## 18. Withdrawal applied to the vol-targeted simulation

**Why.** Same withdrawal, applied to the volatility-targeted hypothetical returns, so the comparison is about sizing under a fixed payout rather than about a different spending rule.

**Call.** `metrics.summary`

metrics.summary on the vol-targeted holding after the withdrawal reported `CAGR=-0.0783752218209205`, `vol=0.10156957421706887`, `Sharpe=-0.7526775174457521`, `Sortino=-1.0250527227744688`, `Calmar=-0.24664543053728435`, `maxDD=-0.31776474289505574`, `maxDD_bars=933`, `hit_rate=0.4726911618669315`, `PSR0=0.0664589342931691`. In percent, CAGR is -7.84%, vol is 10.16%, and maxDD is -31.78%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target. The returns sent to that call are not the raw market returns. The driver started from $800,000.00, applied each market or strategy return, then withdrew $142.86 when the balance could pay it. Total withdrawn was $143,714.29. Ending balance was $577,360.69. The balance stayed above zero on every bar. Those dollar figures are this driver's arithmetic. The CAGR, Sharpe, maxDD, and the other named fields above are what the CLI returned for the withdrawal-adjusted return series.

## 19. Walk-forward choice among three EMA filters

**Why.** engine.walk_forward scores a few EMA settings on a past training window and holds the winner on the next test window. The score is in-sample research on this synthetic series. Changing the winner from fold to fold is a sign the ranking was unstable.

**Call.** `engine.walk_forward`

engine.walk_forward produced 5 test folds. On the stitched test bars it reported `CAGR=-0.10599359056288027`, `Sharpe=-0.413421022870078`, and `maxDD=-0.422250847104528` (-42.23%). From 2020-06-15 to 2020-12-07 the training score picked `chosen="ema_cross(30, 120)"` with `train_score=0.34236747158854836`. From 2020-12-09 to 2021-06-02 the training score picked `chosen="ema_cross(20, 80)"` with `train_score=0.8479217270997044`. From 2021-06-03 to 2021-11-25 the training score picked `chosen="ema_cross(20, 80)"` with `train_score=0.44184416652820246`. From 2021-11-26 to 2022-05-20 the training score picked `chosen="ema_cross(20, 80)"` with `train_score=0.10859809151468637`. From 2022-05-23 to 2022-11-11 the training score picked `chosen="ema_cross(30, 120)"` with `train_score=-0.71078959489515`. The training score is a research Sharpe on past bars of this synthetic series. A fold's winner is not a fund to buy, and the next fold is allowed to disagree.

## 20. Probability of backtest overfitting

**Why.** metrics.pbo asks how often the rule that looked best on one half of the sample ranks below the median on the other half. Three columns go in: buy-and-hold, the EMA overlay, and the vol-targeted holding. A high PBO means the winner did not travel well, even on synthetic data.

**Call.** `metrics.pbo`

metrics.pbo returned `pbo=0.9428571428571428`, `n_combinations=70`, and `median_logit=-1.0986122886681098`. A PBO near 1 means the in-sample winner often landed in the worse half out of sample. Three rules on one synthetic path are a small horse-race. Even a low PBO would not make any of them a withdrawal plan. The number is a warning about overfitting, not a ranking to implement.

## 21. Multiresolution of the stitched returns

**Why.** wavelet_mra splits the whole return sample into a slow piece and faster detail pieces. It uses the entire window, so it is a hindsight description, not a causal alert.

**Call.** `spectral.wavelet_mra`

spectral.wavelet_mra with wavelet db4 and level 3 returned `name="A3"`, `name="D3"`, `name="D2"`, `name="D1"`. A3 variance 4.225923e-05 (mean of squares of the CLI values) D3 variance 3.678576e-05 (mean of squares of the CLI values) D2 variance 7.014919e-05 (mean of squares of the CLI values) D1 variance 1.404773e-04 (mean of squares of the CLI values). The variances are driver arithmetic on the component arrays, so a reader can see which scale carried more of the synthetic returns. The decomposition sees the whole sample, including bars that a person living through the calm regime would not have had yet. It is not an alert.

## 22. Check that the EMA overlay does not peek ahead

**Why.** engine.assert_causal recomputes the signal on truncated and noise-filled futures. If past outputs move, the signal was using information it would not have had. A passing check supports reading the alerts as causal descriptions.

**Call.** `engine.assert_causal`

engine.assert_causal returned `causal=true`. On the cuts it tried, dropping the future or replacing it with noise left the EMA outputs at earlier bars unchanged. That supports reading the overlay as a causal calculation on this series. A passing check is not a promise about any other signal, and it is not investment advice.

## 23. Confirm the model explainer is off

**Why.** Regime language in this report comes from the Kalman slope and the alerts, not from a language model.

**Call.** `ai.status`

ai.status reported `enabled=false` and `engine="python"`. The driver forces RIAGUARD_AI off for the subprocess, so the model explainer stays disabled and this write-up uses the numeric alerts only. Analysis calls do not depend on that switch.

## What to consider next

1. With a starting $800,000.00 and $36,000.00 a year ($142.86 a bar), the calendar-order path finished at $354,152.35 and the reversed path finished at $292,486.91. The difference is $61,665.43. Calendar-order maxDD was `maxDD=-0.6879336982198796` (-68.79%); reversed maxDD was `maxDD=-0.6899912597334668` (-69.00%). Same returns, same withdrawal, different order, different ending balance. That is sequence risk on this synthetic sample. A person drawing income might ask an adviser how a fixed dollar withdrawal behaves after a deep loss, including whether a smaller withdrawal following a drawdown would have changed the path. This tool does not choose a withdrawal and does not move money.

2. The planning note in this scenario says a drawdown of `drawdown_review=-0.2` is where Jordan wanted to revisit the payout. The calendar-order withdrawal maxDD is `maxDD=-0.6879336982198796` (-68.79%). The synthetic path reached that note. Revisiting a plan is a conversation, not a sale. Ruin flag for the calendar path: the balance did not hit zero.

3. The stressed regime in this stitch starts on 2020-12-09. The last Kalman slope is `slope=0.0003140773172482528`. The first alert on or after that date crossed `crossed="down"` from `from=1` to `to=-1` with `score=-0.0003537585307882415` against `threshold=0.0` on 2020-12-10T00:00:00+00:00. There were 101 slope alerts in total. They describe sign changes of a causal filter on fictional prices. A reader can use them to see when the estimate flipped, and should not read a flip as a trade.

4. Before withdrawals, buy-and-hold reported maxDD `maxDD=-0.668379912511808`, CAGR `CAGR=-0.14117268080816248`, and Sharpe `Sharpe=-0.42790815546223865`, while the vol-targeted holding reported maxDD `maxDD=-0.2492094002004981`, CAGR `CAGR=-0.03132206787209191`, and Sharpe `Sharpe=-0.2625541589526545`. On this path the vol-targeted maxDD is milder than buy-and-hold. Its CAGR is higher than buy-and-hold on this seed. After the same dollar withdrawal, ending balances were $353,975.30 (buy-and-hold) and $577,360.69 (vol-targeted). Withdrawal-path maxDD was `maxDD=-0.6879428150684863` and `maxDD=-0.31776474289505574`. Those are research observations about sizing on this seed. They are not a recommendation to target a volatility or to change a real portfolio.

5. Walk-forward used 5 folds and picked 2 distinct settings (ema_cross(20, 80), ema_cross(30, 120)). The folds did not all pick the same setting. metrics.pbo on the three full-sample rules returned `pbo=0.9428571428571428` over `n_combinations=70` combinations, with `median_logit=-1.0986122886681098`. PBO is at least one half, so the in-sample winner often landed in the worse half out of sample. The ranking of these research rules is a hypothesis about invented data. It is not a reason to place an order, and this program cannot place one.

These considerations are educational notes on a synthetic scenario. They are not orders, not instructions to buy or sell, and not financial advice.
