# How often would the wind exceed 5 m/s?

**The pairing of speed and direction changes the answer.** In three synthetic climates the fraction of hours above 5 m/s rose from 1% to 6% to 11%. All three had identical speed totals and identical direction totals. Each put a different share of the faster winds in the direction where local flow accelerates.

[Protocol commit](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/3286ad15d7ab505ff71dc4e363fbfe73c859aadd) · [Criterion and conventions](PROTOCOL_07.md) · [Joint distributions](../results/climate/joint.csv) · [Machine-readable results](../results/climate/summary.json)

![The three synthetic examples produce grades A, C and D. With the two Case D directions, 700 of 1,000 synthetic hours remain unresolved.](../results/climate/pairing.svg)

## A calculation you can check by hand

Each example contains 60 calm hours, 820 hours at 2 m/s and 120 hours at 4 m/s. Both 22.5° and 45° occur for 120 hours apiece. The other 14 directions each occur for 50 hours. The assumed local speed multiplier is 1.5 at 22.5° and 1 everywhere else.

Only a 4 m/s wind at 22.5° yields a speed above 5 m/s. Its local speed is 6 m/s. Count those hours and divide by all 1,000 hours, including calms. We use the illustrative [hourly comfort criterion](PROTOCOL_07.md#criterion-and-conventions) with a strict threshold.

| Fast hours at 22.5° | Fast hours at 45° | Hours above threshold | Fraction | Synthetic grade |
|---:|---:|---:|---:|:---:|
| 10 | 110 | 10 | 1% | A |
| 60 | 60 | 60 | 6% | C |
| 110 | 10 | 110 | 11% | D |

Multiplying the two separate frequencies would give 12% × 12% = 1.44% for all three examples. That shortcut assumes independence. The joint counts retain the association.

## What the district simulations can tell us

Replace the invented gains with the [528 directional gains](../results/climate/critical_speeds.csv) from the eight [matched simulations](RESULTS_06.md). Keep the middle synthetic climate. All eight sample files passed the hash, probe and numerical checks. The two simulated angles account for 240 hours. Another 60 are calm. For every one of the 264 layout and probe pairs, 700 hours have no corresponding simulation.

Take target probe **35**. The baseline gains are 1.428 at 22.5° and 1.466 at 45°. A reference speed above 3.501 or 3.411 m/s respectively crosses the local threshold. Both groups of 60 fast hours therefore count. With the podium, the corresponding thresholds rise to 4.903 and 4.925 m/s. Neither group counts.

| Probe 35 | Known hours above 5 m/s | Missing hours | Possible fraction in this example |
|---|---:|---:|---:|
| Matched baseline | 120 | 700 | 12–82% |
| Podium | 0 | 700 | 0–70% |

The lower endpoint counts only known exceedances. The upper endpoint assumes every unresolved hour exceeds the threshold. Both use all 1,000 hours. Dividing 120 by the 240 matched hours would give 50%, which answers a different question. These [bounds](../results/climate/coverage.csv) describe missing directions only. They are conditional on the assumed speed scaling and carry no statistical confidence level.

## Decision

**Withhold annual comfort estimates for all four layouts.** Even zero known exceedances at the podium leave 70 percentage points unresolved in this example. There is no measured site climate, bearing alignment or transfer between a weather station and the tunnel reference. The 2 m equivalent sampling height differs from the 1.75 m example in [Janssen et al.](https://www.iawe.org/Proceedings/EACWE2013/W.Janssen2.pdf#page=4). The steady velocity magnitude is a proxy for scalar speed and the approach flow remains unqualified. The synthetic grades establish only that the arithmetic works.

Close v0.7 here. The [next stage](PLAN.md) examines which comparisons survive the documented uncertainties.

## Reproduce the results

From the repository root with Python 3.12 and the standard library, run the following commands. The first pair rechecks the full v0.6 archive. No solver or external downloads are needed.

~~~sh
python intervention_report.py
python intervention_plot.py
python -m unittest discover -s tests -p test_climate.py -v
python climate_report.py
python climate_plot.py
git diff --exit-code -- results/interventions/ results/climate/
~~~

The [tests](../tests/test_climate.py) expand the input bins into individual hours, check grade boundaries and missing sectors, reject changed samples and independently recount exceedances from the archived speeds. The coverage table intentionally contains no grade column.
