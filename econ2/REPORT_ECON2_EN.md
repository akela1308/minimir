# Report ECON-2: the levy threshold must be close to the allowance

*English translation of `REPORT_ECON2.md`. In case of any discrepancy the Russian text prevails. The experiment page is https://minimir.ilinmaks.com/econ2.html*

Date: 18 December 2026. Protocol ECON2-v1, frozen on 18 December 2026 at 16:57 UTC, before the confirmatory run (checksums in `FREEZE_ECON2.txt`). Preregistration: `PREREGISTRATION_ECON2.md` (English translation `PREREGISTRATION_ECON2_EN.md`). Program: `econ2.py`. Data: `confirm_20000_100.json`, pilot `pilot_9000_20.json`. Language models were not used. The owner read the results and approved publication on 18 December 2026.

## In plain words

**What we tested.** In a world where residents buy services from one another, exchange stops both when money is scarce and when it is abundant. We tested which sizes of the allowance and the levy threshold let the world reach a working state by itself.

**What we found.** All three hypotheses written down in advance were confirmed on 100 new seeds. With a threshold 1.5 or 2 times the allowance the outcome does not depend on the starting amount of money. With a threshold 5 times the allowance the world does not leave a state of abundant money. In the best combinations at least 99% of requests are fulfilled, and between 5% and 20% of turnover is redistributed through the levy.

**What this means for the currency of an agent world.** In the starting rules the levy threshold (60) is five times the allowance (12). In the model this ratio is fragile. What should be transferred is the rule: the levy threshold must lie below the level at which residents stop earning. The model's numbers should not be transferred.

## Result (100 seeds per condition, days 500-999)

Without rules exchange is at zero from both starts. Allowance 4 only: 0.22 from start 1 and 0.00 from start 40. Levy above 8 only: 0.00 and 0.34.

Share of fulfilled requests, start 1 and start 40 separated by a slash:

| Allowance | Ratio 1.5 | Ratio 2 | Ratio 3 | Ratio 5 |
| --- | --- | --- | --- | --- |
| 2 | 0.28 / 0.28 | 0.38 / 0.37 | 0.67 / 0.67 | 0.87 / 0.87 |
| 3 | 0.64 / 0.64 | 0.79 / 0.79 | 0.91 / 0.91 | 0.67 / 0.00 |
| 4 | 0.87 / 0.87 | 0.93 / 0.93 | 0.99 / 0.99 | 0.22 / 0.00 |
| 5 | 0.96 / 0.97 | 0.99 / 0.99 | 0.00 / 0.00 | 0.00 / 0.00 |
| 6 | 1.00 / 1.00 | 0.75 / 0.75 | 0.00 / 0.00 | 0.00 / 0.00 |

## Verdicts (computed by the program on the frozen criteria)

| Criterion | Outcome | Numbers |
| --- | --- | --- |
| Code check: without rules exchange stops | passed | 0.00 from both starts |
| H1, a close threshold removes dependence on the start | confirmed | largest difference between starts 0.0015 (limit 0.02) |
| H2, ratio 5 is fragile | confirmed | from start 40 at allowances 3-6 the share fulfilled is 0.00; at allowance 3 the gap between starts is 0.67 |
| H3, the working zone and its cost | confirmed | at least 0.989; levy per service from 0.046 to 0.199 |

## Beyond the hypotheses (descriptive)

- The working zone is narrow and runs diagonally: the higher the allowance, the lower the ratio of threshold to allowance must be. All three best combinations give a levy threshold between 9 and 12, that is, around the mean saturation of residents (10).
- An allowance that is too low stifles exchange by itself: at allowance 2 with a close threshold only 28% of requests are fulfilled.
- A threshold that is too close at a high allowance is also harmful: allowance 6 at ratio 2 gives 0.75.
- At ratio 5 and allowance 2 the world works (0.87): the threshold of 10 falls on the saturation level. So what matters is the position of the threshold relative to residents' saturation; the ratio itself is secondary.

## Scope

Saturation (a resident stops working once well off) is an assumption of the model. The price of a service is constant. Reserves and saturation are drawn from ranges; with other ranges the working zone shifts. A test on the agent-world simulator, where residents earn by completing tasks, remains a separate experiment.

## Deviation from rule P1

The owner did not read the "In plain words" section of the preregistration before the freeze: the freeze was made under his instruction to proceed through the steps autonomously. Publication followed his "yes".
