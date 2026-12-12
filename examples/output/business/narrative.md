# Harborline Supply: cash, reserves, and input-cost exposure

Not financial advice. This is an educational reading of synthetic analysis from riaguard. riaguard and riaguard-sims analyze and alert only. They never place trades, never connect to a broker, and never recommend a security or a transaction. The people and businesses here are fictional. No real person, account, or market data is used. Choices about real money belong with the reader and, where appropriate, a qualified adviser.

**Persona.** Harborline Supply is a fictional small business, and the owner in this write-up is fictional. Dollar amounts are scenario assumptions, not a bank balance, a brokerage account, or anyone's books.

**Engine.** `python` via `python -m riaguard`.

**Contract.** `riaguard.cli.v1`. Each step sends one JSON request and reads one JSON response. This driver does not import riaguard.

Backticked `name=value` tokens are the JSON encoding of a field from that step's CLI response, so they can be checked against `result.json`.

## 1. Confirm the run stays offline

**Why.** A business reading should not depend on a live market feed. The contract's fetch op stays on the synthetic fallback when the network is disallowed.

**Call.** `data.fetch`

The driver asked data.fetch with allow_network set to false. The CLI answered with `source="synthetic (network disabled)"` and a frame of 1500 bars. The contract uses that source string when the socket stays closed, and the frame is the library's own synthetic fallback, not a market download. The rest of this simulation uses the seeded series below, which are also generated inside riaguard.

## 2. Synthetic treasury-like cash sleeve

**Why.** The treasury-like cash sleeve is a seeded geometric path inside riaguard. The seed and the drift and volatility are fixed in the scenario file so the same CLI revision repeats it.

**Call.** `data.synthetic_prices`

riaguard built the treasury-like cash sleeve with data.synthetic_prices. The request fixed seed 11, 504 bars, mu 0.00015, sigma 0.0012, cycle_period 60, cycle_amp 0.0, starting 2022-01-03. Those are the only inputs. Nothing was read from a market feed.

The response runs from 2022-01-03 to 2023-12-07, 504 closes. The first close is `close[0]=100.01910495683485` and the last close is `close[-1]=109.54639404080305`. Last divided by first, minus one, is 9.53%. That ratio is arithmetic on the closes the CLI returned.

The scenario assigns a starting notional of $180,000.00 to this sleeve. Scaling the CLI index so the first close matches that notional puts the ending level at $197,145.84.

## 3. Synthetic investment-reserve sleeve

**Why.** The investment-reserve sleeve is a seeded geometric path inside riaguard. The seed and the drift and volatility are fixed in the scenario file so the same CLI revision repeats it.

**Call.** `data.synthetic_prices`

riaguard built the investment-reserve sleeve with data.synthetic_prices. The request fixed seed 21, 504 bars, mu 0.0004, sigma 0.012, cycle_period 60, cycle_amp 0.0, starting 2022-01-03. Those are the only inputs. Nothing was read from a market feed.

The response runs from 2022-01-03 to 2023-12-07, 504 closes. The first close is `close[0]=100.47163681128723` and the last close is `close[-1]=125.52128518861944`. Last divided by first, minus one, is 24.93%. That ratio is arithmetic on the closes the CLI returned.

The scenario assigns a starting notional of $420,000.00 to this sleeve. Scaling the CLI index so the first close matches that notional puts the ending level at $524,714.65.

## 4. Synthetic input-cost index

**Why.** The input-cost index is a seeded geometric path inside riaguard. The seed and the drift and volatility are fixed in the scenario file so the same CLI revision repeats it.

**Call.** `data.synthetic_prices`

riaguard built the input-cost index with data.synthetic_prices. The request fixed seed 31, 504 bars, mu 5e-05, sigma 0.016, cycle_period 48, cycle_amp 0.03, starting 2022-01-03. Those are the only inputs. Nothing was read from a market feed.

The response runs from 2022-01-03 to 2023-12-07, 504 closes. The first close is `close[0]=99.37448249572093` and the last close is `close[-1]=194.2088986302326`. Last divided by first, minus one, is 95.43%. That ratio is arithmetic on the closes the CLI returned.

## 5. Quality check on the investment-reserve bars

**Why.** Before any metric, check whether the synthetic bars are internally consistent and how they sit on the approximate exchange calendar.

**Call.** `quality.check_bars`

quality.check_bars read the investment-reserve bars and reported `rows=504`, `ok=true`, `duplicate_timestamps=0`, `non_monotonic=false`, `nan_rows=0`, `non_positive_price=0`, `ohlc_inconsistent=0`, and `negative_volume=0`. It flagged 0 suspect bad ticks, 0 missing sessions, and 18 unexpected sessions (first dates: 2022-01-17, 2022-02-21, 2022-04-15, 2022-05-30, 2022-06-20). A synthetic business-day calendar still includes weekday exchange holidays, and the checker treats those dates as unexpected. That is the calendar, not a broken print. ok is about duplicates, order, missing numbers, non-positive prices, and OHLC consistency.

## 6. Quality check on the cash-sleeve bars

**Why.** Before any metric, check whether the synthetic bars are internally consistent and how they sit on the approximate exchange calendar.

**Call.** `quality.check_bars`

quality.check_bars read the cash-sleeve bars and reported `rows=504`, `ok=true`, `duplicate_timestamps=0`, `non_monotonic=false`, `nan_rows=0`, `non_positive_price=0`, `ohlc_inconsistent=0`, and `negative_volume=0`. It flagged 0 suspect bad ticks, 0 missing sessions, and 18 unexpected sessions (first dates: 2022-01-17, 2022-02-21, 2022-04-15, 2022-05-30, 2022-06-20). A synthetic business-day calendar still includes weekday exchange holidays, and the checker treats those dates as unexpected. That is the calendar, not a broken print. ok is about duplicates, order, missing numbers, non-positive prices, and OHLC consistency.

## 7. Quality check on the input-cost bars

**Why.** Before any metric, check whether the synthetic bars are internally consistent and how they sit on the approximate exchange calendar.

**Call.** `quality.check_bars`

quality.check_bars read the input-cost bars and reported `rows=504`, `ok=true`, `duplicate_timestamps=0`, `non_monotonic=false`, `nan_rows=0`, `non_positive_price=0`, `ohlc_inconsistent=0`, and `negative_volume=0`. It flagged 0 suspect bad ticks, 0 missing sessions, and 18 unexpected sessions (first dates: 2022-01-17, 2022-02-21, 2022-04-15, 2022-05-30, 2022-06-20). A synthetic business-day calendar still includes weekday exchange holidays, and the checker treats those dates as unexpected. That is the calendar, not a broken print. ok is about duplicates, order, missing numbers, non-positive prices, and OHLC consistency.

## 8. Metrics on the cash sleeve

**Why.** The cash sleeve is the low-volatility synthetic path. Its summary says how noisy that reserve of operating money was in this scenario.

**Call.** `metrics.summary`

metrics.summary on the cash-sleeve returns reported `CAGR=0.04654416651749771`, `vol=0.018470086395891056`, `Sharpe=2.4725265126802216`, `Sortino=3.9224644679693768`, `Calmar=5.2485500142904895`, `maxDD=-0.008868004761461656`, `maxDD_bars=51`, `hit_rate=0.5734126984126984`, `PSR0=0.999734614154053`. In percent, CAGR is 4.65%, vol is 1.85%, and maxDD is -0.89%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target.

## 9. Metrics on the investment reserves

**Why.** The reserve sleeve is the part of the scenario exposed to wider synthetic moves. The summary is the baseline before any overlay is discussed.

**Call.** `metrics.summary`

metrics.summary on the reserve-sleeve returns reported `CAGR=0.1177301087758913`, `vol=0.17742240719008276`, `Sharpe=0.716078073087843`, `Sortino=1.026684890527221`, `Calmar=0.37385144762338907`, `maxDD=-0.3149114695805335`, `maxDD_bars=325`, `hit_rate=0.5178571428571429`, `PSR0=0.8430530764836848`. In percent, CAGR is 11.77%, vol is 17.74%, and maxDD is -31.49%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target.

## 10. Metrics on cash plus reserves

**Why.** The owner in the scenario holds both sleeves at once. The blend is their dollar sum, and these returns are that combined path.

**Call.** `metrics.summary`

metrics.summary on the blended cash-plus-reserves returns reported `CAGR=0.09685952837473821`, `vol=0.12281015490764755`, `Sharpe=0.8142603429417774`, `Sortino=1.172066424478174`, `Calmar=0.45153688074546305`, `maxDD=-0.21451077975032373`, `maxDD_bars=301`, `hit_rate=0.5158730158730159`, `PSR0=0.8736754765779542`. In percent, CAGR is 9.69%, vol is 12.28%, and maxDD is -21.45%. CAGR is the compounded growth of this series, scaled to a year of 252 bars. vol is the annualised standard deviation. Sharpe divides average excess return by that volatility. Sortino uses downside deviation instead. Calmar divides CAGR by the absolute max drawdown. maxDD is the deepest peak-to-trough loss of the equity curve built from these returns, and maxDD_bars is the longest stretch spent below a prior high. PSR0 is the probabilistic Sharpe ratio against a zero benchmark. hit_rate here is the share of bars with a positive return. No position series was sent, so this is not a traded hit rate. The figures describe this synthetic path. They are not a forecast and not a target.

## 11. Drawdown path of the reserves

**Why.** The summary reports the worst drawdown as one number. The drawdown series shows when that trough happened.

**Call.** `metrics.drawdown`

metrics.drawdown on the reserve sleeve returned one number per bar. The lowest value is `drawdown=-0.3149114695805335` on 2023-02-14, which is -31.49%. Each value is that bar's equity divided by the running peak, minus one. A later recovery does not erase the trough already recorded.

## 12. Equity curve of the blend

**Why.** Compounding the blended returns shows how the combined synthetic sleeves finished relative to where they started, before any story about what to do next.

**Call.** `metrics.equity_curve`

metrics.equity_curve on the blended sleeves starts at `equity[0]=1.0` and ends at `equity[503]=1.2031008249864532`. The curve compounds one plus each return. An ending value of 1.10 would mean the series grew 10 percent over the whole window, before any separate dollar withdrawal the driver applies outside this call.

## 13. How reserves moved with input costs

**Why.** The business in the scenario is exposed to an input-cost index and also holds investment reserves. A Kalman hedge regression estimates how the log reserve index moved with the log input-cost index, bar by bar.

**Call.** `streaming.kalman_hedge`

streaming.kalman_hedge estimated y = beta * x + alpha, with y the log of the reserve index and x the log of the input-cost index. The innovation is the one-bar forecast error using the prior beta and alpha, and variance is the variance of that error.

Halfway through the sample, `beta=0.5080133862640602` and `alpha=1.9904895413300143`. On the last bar, `beta=0.3697684018639632`, `alpha=2.884618534075328`, `innovation=-0.001998247069304071`, and `variance=0.004661930423485866`. A beta near 1 would mean the two log indexes had been moving by similar amounts. A beta near 0 would mean the reserve log index had little estimated co-movement with the input-cost log index over the recent bars. This is a description of two synthetic series. It is not an instruction to hedge, to buy, or to sell.

## 14. Trend of the reserve sleeve

**Why.** A causal Kalman local-linear trend separates a slow level from a per-bar slope. The sign of the slope is a plain description of whether the log reserve index was rising or falling at that bar.

**Call.** `streaming.kalman_trend`

streaming.kalman_trend on the log reserve closes returned a level and a slope per bar. The last bar, 2023-12-07, has `level=4.83731419408069` and `slope=0.0021344903497859673`. The slope is negative on 218 bars after the first 20, out of 484, and the sign of the slope changes 12 times in that span. The last slope is rising. If that per-bar log slope persisted for 252 bars it would be about 53.79% in log terms. That annualisation is arithmetic on the CLI slope, not a separate metric, and the slope will not actually stay constant. A sign change is a change in the filter's estimated direction, which this report calls a regime shift of the synthetic reserve index. It is not a forecast that the next regime will match the last one.

## 15. Unusual reserve moves

**Why.** A rolling z-score marks reserve returns that sit far from their own recent window. It is a description of the synthetic path, not a trading signal by itself.

**Call.** `streaming.rolling_zscore`

streaming.rolling_zscore used a window of 40 bars on reserve returns. Early bars are null until the window is full. 22 bars reached an absolute z-score of 2.0 or more. The largest absolute readings were: 2022-05-30 had z `z=-3.0729340697209033` on a reserve return of `return=-0.034283709678673446` (-3.43%); 2023-06-05 had z `z=-2.8152224117149824` on a reserve return of `return=-0.028886333689298382` (-2.89%); 2022-10-11 had z `z=-2.7160841953752666` on a reserve return of `return=-0.026140056722523064` (-2.61%). A large z-score means that bar's return was far from the recent window's own mean, in units of that window's standard deviation. It does not say what the owner should trade.

## 16. EMA cross on the reserves

**Why.** An EMA cross compares a faster and a slower causal average of the reserve closes. The score is the fast average divided by the slow average, minus one. Direction flips when that score crosses zero, after the slow window has filled.

**Call.** `signals.compute`

signals.compute returned a direction, a score, and the two EMA levels on every bar. Counts of direction values: up 221, flat 80, down 203. The last finite score is `score=0.0432642226529385` with `direction=1.0`, `ema_fast=123.78049687103312`, and `ema_slow=118.64731309990589`. Direction is the sign of the score after the slow EMA has warmed up, and zero before that. A positive score means the fast average sat above the slow average on that bar.

## 17. Alerts when the EMA direction changed

**Why.** explain.alerts writes one record each time the signal's direction changes. The record stores the score, the threshold, the filter values, and a hash of the config. It does not send an order.

**Call.** `explain.alerts`

explain.alerts returned 5 direction changes on symbol RESERVES. 3 crossed up and 2 crossed down. A change is recorded when today's direction differs from yesterday's. The score is the fast EMA divided by the slow EMA, minus one, and the threshold on this signal is zero, so an up-cross means that ratio moved from at or below 1 to above 1 (or left the warm-up flat state). A down-cross means the opposite. The filter values are stored on the alert so a reader can see the two averages that produced the score.

On 2022-04-25T00:00:00+00:00 the ema_cross(20, 80) alert for RESERVES recorded `event="direction_change"`, `from=0`, `to=1`, `crossed="up"`, `score=0.003307836368319439`, `threshold=0.0`. Features at that bar: `ema_fast=105.61066664616402`, `ema_slow=105.2624756011512`. The config hash on the alert is `config_hash="de00d6025676685ad5c08218a6b778194d717a3a6e24b265a6d34e471fa04362"`. The alert's own disclaimer is: "Research alert. Not investment advice. No order was placed."

On 2022-06-21T00:00:00+00:00 the ema_cross(20, 80) alert for RESERVES recorded `event="direction_change"`, `from=1`, `to=-1`, `crossed="down"`, `score=-0.001098475130020704`, `threshold=0.0`. Features at that bar: `ema_fast=106.56456218249676`, `ema_slow=106.6817494310739`. The config hash on the alert is `config_hash="de00d6025676685ad5c08218a6b778194d717a3a6e24b265a6d34e471fa04362"`. The alert's own disclaimer is: "Research alert. Not investment advice. No order was placed."

On 2023-04-04T00:00:00+00:00 the ema_cross(20, 80) alert for RESERVES recorded `event="direction_change"`, `from=-1`, `to=1`, `crossed="up"`, `score=2.3302387944124092e-05`, `threshold=0.0`. Features at that bar: `ema_fast=82.5742564506527`, `ema_slow=82.57233231813157`. The config hash on the alert is `config_hash="de00d6025676685ad5c08218a6b778194d717a3a6e24b265a6d34e471fa04362"`. The alert's own disclaimer is: "Research alert. Not investment advice. No order was placed."

## 18. Hash of the alert config

**Why.** The same config can be hashed on its own. If the hash matches the alerts, the records belong to this request and not to some other parameter set.

**Call.** `explain.config_hash`

explain.config_hash returned `config_hash="de00d6025676685ad5c08218a6b778194d717a3a6e24b265a6d34e471fa04362"` for the EMA config (name, params, threshold 0, kind dsp). The first alert's config_hash is `alert_config_hash="de00d6025676685ad5c08218a6b778194d717a3a6e24b265a6d34e471fa04362"`. They match, so the alerts were produced from that config.

## 19. Hypothetical long-flat overlay on the reserves

**Why.** engine.run simulates holding the EMA direction when it is positive and holding nothing when it is not, with a one-bar delay and the scenario's cost model. The position is hypothetical. Nothing is sent to a broker.

**Call.** `engine.run`

engine.run for the long-flat EMA overlay is named `strategy="ema_cross(20, 80)"`. It reported `CAGR=0.18626049651437793` (18.63%), `vol=0.12561834747002762` (12.56%), `Sharpe=1.4229003005945462`, `Sortino=2.126917573018509`, `Calmar=1.2805080316555086`, `maxDD=-0.14545828054945542` (-14.55%), `maxDD_bars=256`, `hit_rate=0.5727272727272728`, `exposure=0.4365079365079365`, `turnover=2.5`, and `cost_drag_bps_yr=10.0`. Exposure is the average absolute position. Turnover is the annualised sum of absolute position changes. cost_drag_bps_yr is the average simulated cost, scaled to basis points per year. The equity path is hypothetical research output. The engine does not place orders.

## 20. Hypothetical buy-and-hold on the same reserves

**Why.** The same engine, costs, and delay, with a buy-and-hold signal, is the comparison path: stay invested in the synthetic reserve index the whole time.

**Call.** `engine.run`

engine.run for the buy-and-hold is named `strategy="buy_and_hold"`. It reported `CAGR=0.11751064496291708` (11.75%), `vol=0.17740207842969175` (17.74%), `Sharpe=0.7150327470010663`, `Sortino=1.0250686785398293`, `Calmar=0.37315454124120234`, `maxDD=-0.3149114695805342` (-31.49%), `maxDD_bars=325`, `hit_rate=0.5188866799204771`, `exposure=0.998015873015873`, `turnover=0.5`, and `cost_drag_bps_yr=2.0`. Exposure is the average absolute position. Turnover is the annualised sum of absolute position changes. cost_drag_bps_yr is the average simulated cost, scaled to basis points per year. The equity path is hypothetical research output. The engine does not place orders.

## 21. Costs charged on the overlay's position changes

**Why.** costs.apply itemises the per-side cost and the hypothetical cost of each position change the overlay made. It does not submit those changes.

**Call.** `costs.apply`

costs.apply reported `per_side_bps=4.0`. That is commission plus half-spread plus slippage, in basis points of traded notional. Adding the trade_cost values the CLI returned gives 0.002000. Adding the holding_cost values gives 0.000000. Those sums are arithmetic on the CLI arrays. Holding cost is zero when the cost model has no borrow charge and the overlay does not go short. A cost figure is a research charge on a simulated position change, not a bill and not an order.

## 22. Dominant cycle in the input-cost index

**Why.** The input-cost series was generated with a planted cycle plus noise. dominant_period reads the whole sample with Welch's method and reports the strongest period inside the requested band. It describes the finished sample. It is not a causal forecast.

**Call.** `spectral.dominant_period`

spectral.dominant_period returned `value=64.0` bars. The generator planted a cycle of 48 bars with amplitude 0.03, plus Gaussian noise, so the estimated peak does not have to land on the planted period exactly. The estimate uses the whole sample. A reader looking at this number has already seen the future bars of this synthetic window. It is a description, not a live signal.

## 23. Design a causal low-pass for that cycle

**Why.** butter_lowpass returns the coefficients of a Butterworth filter that keeps cycles longer than the cutoff and attenuates faster ones. The simulation then runs those coefficients through a causal IIR, which uses only current and past samples.

**Call.** `spectral.butter_lowpass`

spectral.butter_lowpass with cutoff_period 48 and order 2 returned b = [0.003916126660547369, 0.007832253321094738, 0.003916126660547369] and a = [1.0, -1.815341082704568, 0.8310055893467575]. These coefficients pass cycles longer than 48 bars more readily than shorter ones. They are filter weights, not prices and not position sizes.

## 24. Filter the input-cost index causally

**Why.** streaming.iir applies the Butterworth coefficients one bar at a time. The last filtered value is a smoothed log level, not a price to trade.

**Call.** `streaming.iir`

streaming.iir ran the Butterworth coefficients on the log input-cost index. The last raw log close is `log_close=5.268934376796269` and the last filtered value is `filtered=5.210801387071845`. The filter is causal: each output uses the current sample and earlier samples only. This simulation does not use the non-causal zero-phase smoother for any alert or hypothetical position.

## 25. Confirm the model explainer is off

**Why.** The numeric alerts already carry their inputs. This call checks that the optional AI layer was not used to draft extra text.

**Call.** `ai.status`

ai.status reported `enabled=false` and `engine="python"`. The driver forces RIAGUARD_AI off for the subprocess, so the model explainer stays disabled and this write-up uses the numeric alerts only. Analysis calls do not depend on that switch.

## What to consider next

1. The scenario's planning note asks whether the cash sleeve covers 6 months of a $22,000.00 operating outflow. Scaling the CLI cash index to the starting notional leaves $197,145.84, about 8.96 months of that outflow. That is at least the figure written in the note. The comparison is against the note in this file, not a rule about how much cash a business should hold.

2. The reserve summary maxDD is `maxDD=-0.3149114695805335` (-31.49%). The planning note uses `reserve_drawdown_review=-0.15` as the drawdown at which this fictional owner wanted to re-read the reserve sleeve. The synthetic path reached that mark. Re-reading is not the same as selling. This tool will not turn the comparison into an order.

3. The last Kalman beta of reserves on input costs is `beta=0.3697684018639632`. That sits between zero and one, so the estimated co-movement at the end of this sample was partial rather than one-for-one. The number describes these two synthetic series only. A real business would bring its own books to an adviser rather than treat this beta as a hedge ratio to implement.

4. On this path the hypothetical long-flat overlay reported maxDD `maxDD=-0.14545828054945542` and CAGR `CAGR=0.18626049651437793`, against buy-and-hold maxDD `maxDD=-0.3149114695805342` and CAGR `CAGR=0.11751064496291708`. Overlay exposure was `exposure=0.4365079365079365` and cost drag was `cost_drag_bps_yr=10.0`. On this path the overlay's drawdown is milder and its CAGR is not lower. A single synthetic seed can come out either way. It is not evidence that the overlay should be adopted, and it is not a recommendation to change the reserve sleeve.

5. There were 5 EMA direction alerts. The first moved from `from=0` to `to=1` (`crossed="up"`) with `score=0.003307836368319439` against `threshold=0.0`. Each alert is a change in a research filter. The next step a person might take is to read the score, the two averages, and the config hash, and to ignore any urge to treat the word "crossed" as an instruction. No order was placed.

6. The input-cost dominant period came back as `value=64.0` bars. Someone planning purchases might use a cycle estimate as context for how lumpy a synthetic cost index looked. This estimate looked at the whole sample, so it is hindsight on fictional data. It does not say when to buy inputs.

These considerations are educational notes on a synthetic scenario. They are not orders, not instructions to buy or sell, and not financial advice.
