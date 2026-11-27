# Exploratory OrderRelay runs

Simulator and summary code: commit bafe46fe31caa3c09471ae4aa4be38347a4b0d1d,
run with Python 3.12.10 on Windows. Each scenario uses seeds 1000–1009
and an arrival rate of 3 orders per virtual second.

| File prefix | Runs | Dispatcher | Duration per run | Shipper rejection |
| --- | ---: | --- | ---: | ---: |
| exploratory_baseline | 10 | asyncio | 2,000 s | 0% |
| exploratory_screening | 160 (16 × 10) | sequential | 1,000 s | 0% |
| exploratory_fine | 270 (27 × 10) | sequential | 1,000 s | 0% |
| exploratory_shipper_p20 | 10 | sequential | 1,000 s | 20% assumed |

Each raw gzip file contains the settings, per-run metrics and seed. The
matching CSV contains the mean across seeds, sample standard deviation
and two-sided 95% Student-t interval. The screening CSV also reports
paired differences against screen_n43_c55_w53_k63. The fine grid fixes
n4=5, so it has no paired columns against the original n4=3 baseline.
Rates in CSV are fractions.

## Reproduce

From the repository root:

    python -m orderrelay.experiments.run --design baseline --dispatcher async --end-time 2000 --output results/exploratory_baseline_raw.json.gz
    python -m orderrelay.experiments.run --design screening --dispatcher sequential --output results/exploratory_screening_raw.json.gz
    python -m orderrelay.experiments.run --design fine --dispatcher sequential --output results/exploratory_fine_raw.json.gz
    python -m orderrelay.experiments.run --design baseline --dispatcher sequential --shipper-reject-probability 0.2 --output results/exploratory_shipper_p20_raw.json.gz
    python -m orderrelay.experiments.summarize results/exploratory_screening_raw.json.gz --output results/exploratory_screening_summary.csv

Use the last command with each other raw/summary filename pair. Measured
wall time varies between runs. The summary uses simulation outcomes.

## Observed tradeoffs

| Screening configuration (n4, c5, w5, K6) | Order cancellation | S4 admission blocking | S5 admission blocking | S6 notification loss |
| --- | ---: | ---: | ---: | ---: |
| (3, 5, 3, 3) | 33.28% | 67.18% | 7.91% | 28.85% |
| (5, 5, 3, 3) | 25.03% | 30.92% | 20.13% | 27.57% |
| (5, 7, 5, 5) | 9.34% | 30.92% | 3.37% | 20.38% |

Increasing only payment capacity from 3 to 5 reduces cancellations by
8.25 percentage points (paired 95% CI −9.03 to −7.48). S5 admission blocking
increases by 12.22 points (11.39 to 13.05) as more orders reach that station.
The largest configuration in the table reduces cancellations by 23.94 points
(−24.56 to −23.33) versus baseline. It uses more servers and waiting places.
The study has no cost constraint or target for choosing a configuration.

At the original capacity and the same 1,000 s horizon, assuming 20% shipper
rejection raises the cancellation rate from 33.28% to 40.39% (paired
change +7.11 points, 95% CI +6.23 to +7.99). The differences and intervals
use seed-matched records from the screening baseline and the sensitivity run.

## Interpretation limits

The observations span virtual time zero through the horizon. Startup
effects and orders still in flight at the horizon can affect the estimates.
The inputs are model assumptions. There are no production measurements to
validate them against. Compare configurations only at matching horizons,
workloads, and seed sets. For the shipper-rejection sensitivity, the
matching 0% reference is the screening baseline at 1,000 s. The 2,000 s
async baseline is a separate run set.

The two dispatchers produced identical simulation outcomes and event
counts for seed 1000 at 1,000 s on the baseline, the
n4=5/c5=7/w5=5/K6=5 configuration, and the baseline with shipper rejection
set to 20%. This checks parity for selected configurations. The run sets
were not designed as a wall-time benchmark. See
[the evaluation plan](../PHASE2_EVALUATION_PLAN.md) for the study factors,
metric definitions and validation steps.
