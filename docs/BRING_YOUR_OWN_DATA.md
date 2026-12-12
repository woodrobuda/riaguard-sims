# Bring your own data

Copyright 2026 Roy Woods

**Simulation only. Not financial advice. Analysis only; it never places trades.**

The prices shipped in this repository are synthetic. This page is how to point the same comparison at a file you license yourself, for your own internal use. Nothing here downloads a feed, and nothing here grants you a right to someone else's prices.

## What you are replacing

The bundled business and retiree stories, and the 1,000-path holdout, call riaguard's `data.synthetic_prices`. Your file replaces that risky-price series for one path. Alerts are still computed by the riaguard CLI from the closes you supply. The driver still does not import riaguard.

## The file

CSV, UTF-8, with a header. Required columns:

| Column | Meaning |
|---|---|
| `date` | `YYYY-MM-DD` |
| `close` | The bar's level, not a return |

An optional `symbol` column is ignored. Rows must be oldest first. Dates must be strictly increasing. There is no gap filling: a missing day is a missing row, and the next row is the next bar.

A tiny synthetic example is [examples/userdata/tiny_prices.csv](../examples/userdata/tiny_prices.csv):

```csv
date,close,symbol
2016-01-04,100.00,EXAMPLE
2016-01-05,101.50,EXAMPLE
2016-01-06,99.25,EXAMPLE
2016-01-07,100.10,EXAMPLE
```

### Frequency and calendar

Each row is one bar. The published study uses weekday bars and `periods_per_year` 252, so a 20/80 moving-average cross is 20 and 80 weekdays. There is no exchange-holiday calendar in the loader. If your file is weekly or monthly, say so in your own pre-registration and set `periods_per_year` in `config/response_rule.json` before you score anything. A 20-bar average on monthly rows is 20 months. That is a different rule from the one published here, and it has to be written down before you look at results.

The published cash yield, trading cost, and retiree withdrawal are all scaled by `periods_per_year`. Change that number only as part of the pre-registration, not after you see an ending gap.

## Where it plugs in

Two functions, both in this repository:

- `riaguard_sims.userdata.load_price_csv` reads the CSV and returns `index` and `close`.
- `riaguard_sims.userdata.user_price_spec` builds the spec dict.
- `riaguard_sims.study.load_market` is the loader. If the spec has `price_csv`, it calls `load_price_csv` and does not ask riaguard for synthetic risky prices. An optional `input_csv` on the same spec loads the business input-cost overlay the same way. The rules do not read that overlay.

`riaguard_sims.study.evaluate` then asks the CLI for `explain.alerts` on those closes and scores the baseline against the rule in `config/response_rule.json`.

```python
from riaguard_sims.config import load_config
from riaguard_sims.rule import load_rule
from riaguard_sims.study import evaluate, load_market
from riaguard_sims.userdata import user_price_spec

client = load_config(engine="python").client()
spec = user_price_spec("my_licensed_prices.csv", "business")
loaded = load_market(client, [spec], workers=1)
records = evaluate(client, load_rule(), "business", loaded, workers=1)
print(records[0]["summary"]["ending_gap"], records[0]["summary"]["helped"])
```

Use `"retiree"` instead of `"business"` for Jordan Hale's withdrawal rule. The narrative commands below stay on synthetic prices. They do not read `price_csv`.

## Run the synthetic sims and the study

These commands are the published synthetic runs. They do not read your CSV.

```bash
python -m riaguard_sims run business --engine python --out output
python -m riaguard_sims run retiree --engine python --out output
python -m riaguard_sims holdout --compare --out examples/study
```

`run business` and `run retiree` are the scripted walkthroughs in `riaguard_sims.scenarios.business.run` and `riaguard_sims.scenarios.retiree.run`. `holdout` scores every frozen rule on the 1,000 held-out synthetic paths and on the three synthetic stress windows.

To score your file, use the Python snippet above once for `"business"` and once for `"retiree"`. That is one path each, not a new 1,000-path sample. A holdout of many paths is a set of files, or synthetic paths, that you name before you look at the scores.

## Starting cash, spending, and the stock share

The comparison reads `config/response_rule.json`.

| Setting | Field |
|---|---|
| Business starting wealth | `business.starting_wealth` (600000 in the published file) |
| Business risky share | `business.starting_risky_weight` (0.7) |
| Business monthly outflow, for the runway display only | `business.monthly_outflow` (22000). It is not withdrawn from wealth each bar. |
| Retiree starting wealth | `retiree.starting_wealth` (800000) |
| Retiree risky share | `retiree.starting_risky_weight` (1.0) |
| Retiree yearly withdrawal | `retiree.annual_withdrawal` (36000), taken as that amount divided by `periods_per_year` after every bar |

Cash earns `cash_annual_rate` (0.02) divided by `periods_per_year`. A change in the risky weight costs `costs.commission_bps` + `costs.half_spread_bps` + `costs.slippage_bps` (1 + 1 + 2) basis points of the size of the change.

The narrative specs, which the `run` commands use, are separate files: `src/riaguard_sims/specs/business.json` (`planning.cash_notional`, `planning.reserve_notional`, `planning.monthly_operating_outflow`) and `src/riaguard_sims/specs/retiree.json` (`planning.start_value`, `planning.annual_withdrawal`).

If you change any of these for a study you intend to trust, write the new numbers down before you generate results. The published files were frozen that way. Do not edit them to chase a better ending wealth. Copies you make for your own feed can use your own numbers, as long as those numbers are fixed first.

## Keep the test fair

The published comparison treated the rule like a pre-registration.

1. Write the rule, the signal, the delay, the costs, and the starting balances in a file, and commit that file, before any score exists.
2. If a rule has a grid of choices, pick the choice on a selection sample with one seed. Freeze that choice in its own commit.
3. Report the headline on a holdout sample with a different seed. Do not use the holdout seed while you are still choosing.
4. Do not add a grid point, change a threshold, or drop a losing rule after you have seen the holdout or your own file's result.
5. Keep the losers in the table. Helped means ending wealth was higher. A milder worst drop does not cancel a lower ending.

`docs/RESPONSE_RULE.md`, `docs/rules/`, `docs/RULE_SELECTION.md`, and `config/rules_frozen.json` are the published record. Your feed should get its own note. Do not retune those published files against your data.

## Licensing

No market history is included. The synthetic stand-ins are generated in `src/riaguard_sims/stress.py` from published dates and decline percentages, not from index levels. Your vendor's terms decide whether you may store, share, or run a model on their series. Read those terms yourself. A file that is fine on your desk may not be fine in a git repository, a slide, or a website. This Apache-2.0 license covers the code. It does not cover your data, and it does not cover riaguard's own sample files.

## AI in riaguard

riaguard's optional writing layer is off unless `RIAGUARD_AI` is `on`. This driver forces `RIAGUARD_AI` to an empty value before every CLI call (`riaguard_sims.client.EngineClient.call`), and it removes `POLYGON_API_KEY` from that process. Analysis and alerts still run.

When someone turns the layer on in riaguard itself, it is advisory and read-only. Drafts are marked for a person to approve and are not applied. Tools that would mutate state or place an order are refused. Set `RIAGUARD_AI=off` to keep it disabled. Do not point it at a remote model unless you mean to, and do not commit an API key.

## Not financial advice

These runs compare a pre-registered illustration with a baseline that ignores alerts. They do not place orders and do not recommend a security or a transaction. A result on your file is still a simulation of a rule you wrote down. It is not a reason, by itself, to buy, sell, or hold anything.
