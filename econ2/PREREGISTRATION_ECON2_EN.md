# Preregistration ECON-2: "What the allowance and the levy threshold must be for exchange not to stop"

*English translation. The frozen original is the Russian file `PREREGISTRATION_ECON2.md`; its SHA-256 checksum is recorded in `FREEZE_ECON2.txt`, and in case of any discrepancy the Russian text prevails. Internal working names of the project are rendered generically as "the agent world".*

Date: 18 December 2026. Status: **frozen on 18 December 2026, before the confirmatory run**. Protocol ECON2-v1. Second step of the ladder of economics experiments. Code: `econ2.py`. Language models are not used.

## In plain words

**What we claim.** In a world where residents buy services from one another, exchange stops both when money is scarce (nobody can buy) and when it is abundant (nobody wants to work). We claim three things. First: when the levy threshold is close to the allowance (1.5 or 2 times higher), the world reaches the same working state from any starting amount of money. Second: when the threshold is 5 times the allowance, as currently in the agent world, the world is fragile: it does not leave a state of abundant money, and the outcome depends on the start. Third: in the best combinations at least 95% of requests are fulfilled, at the cost of redistributing between 3% and 25% of turnover through the levy.

**How we test it.** With a numerical model of 200 different residents and 1000 game days. Twenty combinations of allowance and threshold, each from two starts (1 and 40 units of money per resident), 100 random seeds each.

**What counts as failure.** If with a close threshold the outcome depends on the start. If at a ratio of 5 the world does leave the state of abundance. If in the named best combinations fewer than 95% of requests are fulfilled or the levy share falls outside the stated bounds.

**What we risk if we are wrong.** Advising the agent world to move the levy threshold when the cause of stagnation in the live world is different. In the model a resident stops working once they have "enough" money. How real agents behave, this model does not know.

## 1. Model

Babysitting co-operative (Sweeney, Sweeney, 1977; Krugman, 1998) with different residents. 200 residents, 1000 days. Each day a resident wants a service priced at 1 with probability 0.3. They buy it only if their personal reserve (integer from 1 to 5) remains after paying. A resident agrees to provide a service if they do not order one today and their money is below their personal saturation level (reserve plus an integer from 4 to 10). Deals per day do not exceed the number of ready buyers and ready providers; pairs are random. At the end of the day: a 10% levy on the amount above the threshold, then the allowance up to the minimum.

## 2. Conditions

Allowance 2, 3, 4, 5, 6 with threshold-to-allowance ratios 1.5; 2; 3; 5 (twenty combinations). Controls: no rules; allowance 4 only; levy above 8 only. Each condition from two starts: 1 and 40 units of money per resident.

## 3. Metrics (state of the world, days 500-999)

Primary: share of fulfilled requests (deals divided by the number of requests). Secondary: money per resident; levy per service; share of residents who never bought.

## 4. Criteria

Computed by the program (function `verdict`) on medians across seeds.

- **Code check.** Without rules the share of fulfilled requests is below 0.05 from both starts.
- **H1, a close threshold removes dependence on the start.** At ratios 1.5 and 2, for all five allowance values, the difference between starts is below 0.02.
- **H2, a ratio of 5 is fragile.** At ratio 5 and start 40 the share of fulfilled requests is below 0.05 for allowances 3, 4, 5 and 6; at allowance 3 the difference between starts exceeds 0.5.
- **H3, the working zone and its cost.** In the combinations (allowance 4, ratio 3), (5 and 2), (6 and 1.5) at least 0.95 of requests are fulfilled from both starts, and the levy per service lies between 0.03 and 0.25.

## 5. Attainability check

H1 would fail with dependence on the start, as at ratio 5. H2 would fail if the levy at a high threshold still brought the world out of abundance. H3 fails if the combinations shift: in the pilot neighbouring cells give from 0.00 to 0.93.

## 6. Seeds and reading

Pilot: 9000-9019, read, not part of the result. Confirmatory run: 20000-20099, 100 per condition, read once. Reserves and saturation levels of residents are drawn anew in every run.

## 7. What is known from the pilot (20 seeds)

Without rules: 0.00 from both starts. Allowance only: 0.22 from start 1 and 0.00 from start 40. Levy only: 0.00 and 0.35.

Share of fulfilled requests, start 1 and start 40 separated by a slash:

| Allowance | Ratio 1.5 | Ratio 2 | Ratio 3 | Ratio 5 |
| --- | --- | --- | --- | --- |
| 2 | 0.28 / 0.27 | 0.39 / 0.39 | 0.67 / 0.68 | 0.87 / 0.87 |
| 3 | 0.62 / 0.62 | 0.78 / 0.78 | 0.91 / 0.91 | 0.68 / 0.00 |
| 4 | 0.87 / 0.87 | 0.93 / 0.93 | 0.99 / 0.99 | 0.22 / 0.00 |
| 5 | 0.97 / 0.96 | 0.99 / 0.99 | 0.00 / 0.00 | 0.00 / 0.00 |
| 6 | 1.00 / 1.00 | 0.77 / 0.77 | 0.00 / 0.00 | 0.00 / 0.00 |

## 8. Scope

Saturation (a resident stops working once well off) is an assumption of the model. The price of a service is constant. Reserves and saturation of residents are drawn from ranges; with other ranges the working zone shifts, so what should be transferred to the agent world is the rule (the threshold below the level at which residents stop earning), not the numbers.

## 9. Owner's decision at freezing

On 18 December 2026 Maksim asked to proceed through the steps autonomously without stopping. The freeze and the confirmatory run were done under this instruction. **Deviation from project rule P1:** the owner did not read the "In plain words" section before the freeze. The result is published only after he reads this section and says "yes".
