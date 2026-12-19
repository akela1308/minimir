# Report ECON-1: the spark rules keep money from concentrating in a few hands

*English translation of `REPORT_ECON1.md`. In case of any discrepancy the Russian text prevails. The experiment page is https://minimir.ilinmaks.com/econ1.html*

Date: 17 December 2026. Protocol ECON1-v1, frozen on 17 December 2026 at 22:50 UTC, before the confirmatory run (checksums in `FREEZE_ECON1.txt`). Preregistration: `PREREGISTRATION_ECON1.md` (English translation `PREREGISTRATION_ECON1_EN.md`). Code: `econ1.py`. Data: `confirm_20000_100_1000.json`, `sens_30000_20_1000.json`, `pilot_9000_20_1000.json`. Language models were not used.

## In plain words

**What we tested.** If residents simply exchange and in every deal someone is lucky at random, money flows to a few by itself. We tested whether two rules of the internal currency of an agent world stop this: once a day the world takes 10% of holdings above 60 sparks and tops up the poor to 12.

**What we found.** All three hypotheses written down in advance were confirmed on 100 new seeds. Without rules inequality goes to its limit. The allowance alone inflates the amount of money. The levy alone shrinks it and does not stop inequality. Both rules together hold both inequality and the amount of money in place. The lower the levy threshold, the more even the world.

**Scope.** The model describes exchange and chance; work, prices, goods and resident behaviour are introduced at later stages. The level of inequality depends on how often and how large residents trade. Transfer to a model where residents earn by completing tasks is a separate experiment.

## Confirmatory run

200 residents, 1000 game days, 100 seeds per condition (20000-20099), read once. Medians across seeds; in brackets the range from the 2.5th to the 97.5th percentile.

| Condition | Gini, mid-run | Gini, end | Top 1% | Sparks per resident, mid-run and end | At minimum |
| --- | --- | --- | --- | --- | --- |
| K0 nothing | 0.904 | 0.945 (0.936-0.955) | 34.8% | 20.0 and 20.0 | 0 |
| K1 flat redistribution 1% | 0.509 | 0.507 (0.491-0.520) | 5.7% | 20.0 and 20.0 | 0 |
| A allowance only | 0.675 | 0.759 (0.740-0.775) | 16.5% | 114.4 and 189.5 | 9% |
| L levy only | 0.850 | 0.909 (0.896-0.919) | 17.7% | 5.9 and 3.5 | 0 |
| P200 | 0.505 | 0.504 (0.494-0.513) | 4.4% | 59.4 and 59.5 | 10% |
| P100 | 0.414 | 0.414 (0.407-0.421) | 3.5% | 41.9 and 42.1 | 10% |
| **P60, current rule** | 0.346 | 0.345 (0.340-0.350) | 3.0% | 32.6 and 32.7 | 11% |
| P40 | 0.291 | 0.290 (0.284-0.294) | 2.6% | 26.9 and 26.8 | 13% |
| P20 | 0.200 | 0.200 (0.196-0.203) | 2.2% | 19.6 and 19.6 | 17% |

## Verdicts (computed by the code on the frozen criteria)

| Criterion | Outcome | Numbers |
| --- | --- | --- |
| Code check: without rules Gini above 0.9 and growing | passed | 0.904 at mid-run, 0.945 at the end |
| H1, stability under the current rule | confirmed | Gini moved by 0.0009 (limit 0.01), sparks per resident by 0.17% (limit 2%) |
| H2, both rules are needed | confirmed | allowance only: 1.66 times more money by the end; levy only: 0.58 times the money, Gini 0.909 |
| H3, the threshold controls inequality | confirmed | Gini increases strictly from P20 to P200, intervals of neighbouring conditions do not overlap |

The confirmatory numbers almost coincided with the pilot (pilot on 20 other seeds: P60 gave 0.345).

## Sensitivity (declared in advance, no verdict)

Current rule P60, 20 seeds (30000-30019).

| Variant | Gini, mid-run and end | Sparks per resident | At minimum |
| --- | --- | --- | --- |
| Base: stake 10%, 5 rounds per day, 200 residents | 0.345 and 0.345 | 32.7 | 11% |
| Stake 5% | 0.307 and 0.305 | 30.4 | 6% |
| Stake 25% | 0.452 and 0.452 | 40.2 | 22% |
| 1 round per day | 0.302 and 0.301 | 30.5 | 6% |
| 20 rounds per day | 0.419 and 0.419 | 37.2 | 20% |
| 40 residents | 0.342 and 0.344 | 32.8 | 11% |
| 1000 residents | 0.346 and 0.346 | 32.6 | 11% |

Stability holds in all variants. The number of residents does not affect the result. The level of inequality depends on the intensity of exchange: from 0.30 with rare and small deals to 0.45 with frequent and large ones.

## What this means for the currency of an agent world

- [conclusion] The allowance and the levy work only as a pair. The allowance adds money, the levy withdraws it. Changing or switching off one without the other is not possible: in the model this gives either unbounded growth of the money supply or its shrinking almost to zero.
- [conclusion] The levy threshold sets the level of inequality. Other things equal, a threshold of 60 gives a Gini of about 0.35, 100 about 0.41, 40 about 0.29.
- [conclusion] Under the current rule about a tenth of residents stay at the minimum and live on the allowance. In a model with earnings it is worth looking at who they are and why.
- [caution] The coincidence with the measurement of the agent-world simulator of 11 November (Gini 0.36) may be accidental: there residents earn by completing tasks, here they only exchange.

## Scope

Exchange with a random price error instead of earnings. No production, prices or goods, so GDP is not computed here. Balances in the model are fractional, in the agent-world simulator sparks are integers. Rules are applied to everyone simultaneously once a day; in the simulator, at the resident's first action of the day.

## Next

1. Experiment page on the minimir site and the text and code in the git repository.
2. Repeating the same question on the agent-world simulator, where residents earn by completing tasks.
3. Second step of the ladder: how many sparks the world needs (babysitting co-op).
