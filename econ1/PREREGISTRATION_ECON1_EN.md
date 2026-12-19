# Preregistration ECON-1: "Do the spark rules keep money from concentrating in a few hands"

*English translation. The frozen original is the Russian file `PREREGISTRATION_ECON1.md`; its SHA-256 checksum is recorded in `FREEZE_ECON1.txt`, and in case of any discrepancy the Russian text prevails. Internal working names and paths of the project are rendered generically as "the agent world".*

Date: 17 December 2026. Status: **frozen on 17 December 2026, before the confirmatory run**. Protocol ECON1-v1. First step of the ladder of economics experiments. Code: `econ1.py` in this folder. Language models are not used.

## In plain words

**What we claim.** If residents simply exchange and in every deal someone is lucky at random, money gradually flows to a few. We claim that the two rules of the agent world acting together (once a day the world takes 10% of holdings above a threshold and tops up the poor to a minimum) stop this concentration while keeping the total amount of money constant. Neither rule does this on its own.

**How we test it.** With a numerical model of 200 residents and 1000 game days. The same world is computed nine times with different rules, on 100 random seeds each. First the code must reproduce a known scientific result: without rules inequality grows towards its limit.

**What counts as failure.** If under the current rule (threshold 60, minimum 12) inequality keeps growing or the amount of money drifts. Or if one rule succeeds without the other.

**What we risk if we are wrong.** Transferring to the agent world a rule that behaves differently in the live world. The model is a simplification: it has no work, prices or goods, only exchange and chance. The result is therefore a first check of the rule, not proof for the live world.

## 1. Model

200 residents, each starting with 20 sparks. A game day has 5 rounds. In each round residents are paired at random; the stake equals 10% of the balance of the poorer member of the pair; a fair coin decides who receives it (yard-sale exchange, Chakraborti 2002; Boghosian 2014). The world rule is applied at the end of the day. The levy goes to the world account and the allowance comes from it, as in the ledger of the agent world.

## 2. Conditions (one factor at a time)

| Condition | Daily rule |
| --- | --- |
| K0 | nothing (code check) |
| K1 | Boghosian's flat redistribution, 1% per day towards the mean (calibration) |
| A | allowance up to 12 only |
| L | 10% levy above 60 only |
| P200, P100, **P60**, P40, P20 | 10% levy above the threshold and allowance up to 12; P60 is the current rule of the agent world |

## 3. Metrics (all describe the state of the world)

Primary: Gini coefficient, mean over the last 10% of days. Secondary: share of money held by the top 1%, sparks per resident, share of residents at the minimum. "Mid-run" means days 450-550.

## 4. Criteria

All criteria are computed by the code (function `verdict` in `econ1.py`) on medians across seeds. "95% interval" is the range from the 2.5th to the 97.5th percentile across seeds.

- **Code check (not a hypothesis).** In K0 the median Gini at the end is above 0.9 and higher than at mid-run. If not, the run is not read and the code is fixed.
- **H1, stability.** In P60 the median Gini at the end differs from mid-run by less than 0.01, and sparks per resident by less than 2%. Failure: either condition is not met.
- **H2, both rules are needed.** In A sparks per resident at the end exceed mid-run by more than 20%. In L sparks per resident at the end are below mid-run by more than 20%, and Gini is above 0.8. Failure: at least one of the three is not met.
- **H3, the threshold controls inequality.** The median Gini increases strictly along P20, P40, P60, P100, P200, and the 95% intervals of neighbouring conditions do not overlap. Failure: the order is broken or intervals overlap.

## 5. Attainability check

Each criterion can both pass and fail: H1 fails in a world with one rule (in the pilot A and L drift), H2 would fail if the allowance and the levy balanced separately, H3 would fail if the dependence on the threshold were weak. The code check fails for K1 by construction.

## 6. Seeds and reading

Pilot: seeds 9000-9019, already read, not part of the confirmatory data. Confirmatory run: seeds 20000-20099, 100 per condition, read once, no additional runs. Sensitivity (section 8): seeds 30000-30019.

## 7. What is already known from the pilot (20 seeds, 1000 days)

| Condition | Gini, mid-run | Gini, end | Top 1% | Sparks per resident, mid-run and end | At minimum |
| --- | --- | --- | --- | --- | --- |
| K0 nothing | 0.902 | 0.944 | 32.5% | 20.0 and 20.0 | 0 |
| K1 flat | 0.507 | 0.508 | 5.6% | 20.0 and 20.0 | 0 |
| A allowance only | 0.675 | 0.758 | 16.6% | 114.4 and 188.7 | 9% |
| L levy only | 0.849 | 0.907 | 17.4% | 5.9 and 3.5 | 0 |
| P200 | 0.504 | 0.505 | 4.4% | 59.5 and 59.6 | 10% |
| P100 | 0.415 | 0.415 | 3.4% | 42.1 and 42.3 | 10% |
| **P60, current rule** | 0.345 | 0.345 | 2.9% | 32.6 and 32.7 | 11% |
| P40 | 0.291 | 0.290 | 2.6% | 26.9 and 26.8 | 13% |
| P20 | 0.200 | 0.199 | 2.2% | 19.6 and 19.6 | 17% |

The pilot is descriptive. It shows that the criteria are attainable; only the confirmatory run gives a verdict.

## 8. Declared descriptive analyses (no verdict)

Sensitivity of P60 to model assumptions: stake 5% and 25% instead of 10%; 1 and 20 rounds per day instead of 5; 40 and 1000 residents instead of 200. These are the main free parameters, and the result may depend on them. Computed on 20 seeds, no verdict. One more simplification: balances in the model are fractional, while sparks in the agent world are integers.

## 9. Scope

The model describes exchange with a random price error, not earning by completing tasks. It has no production, prices, goods or resident behaviour, so GDP is not computed here. The coincidence of the P60 Gini with the measurement of the agent-world simulator of 11 November (0.36) may be accidental. Transfer to the agent world is done as a separate experiment on its simulator.

## 10. Owner's decision at freezing

On 17 December 2026 Maksim read the "In plain words" section, said "yes" and asked to complete the first step. This text and the file `econ1.py` are frozen; their checksums were recorded in `FREEZE_ECON1.txt` before the confirmatory run. The text and code enter the git repository of minimir when the result is published.
