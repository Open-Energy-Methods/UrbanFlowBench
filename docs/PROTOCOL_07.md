# v0.7 · Can a wind rose alone determine comfort?

Freeze these [inputs](../experiments/protocol_07.json) before analysis. Use three synthetic distributions and the eight [matched v0.6 runs](RESULTS_06.md). Stop after arithmetic verification and a coverage audit. No additional solves, site selection or design ranking.

## Criterion and conventions

Use the hourly mean speed screen described by [Janssen et al. (2013), Table 1 and Fig. 3](https://www.iawe.org/Proceedings/EACWE2013/W.Janssen2.pdf#page=4). This exercise illustrates the NEN 8100 comfort concept. It cannot establish compliance, gust safety or site suitability.

Count hours strictly above 5 m/s. For this implementation the exceedance percentages map to A below 2.5, B from 2.5 to below 5, C from 5 to below 10, D from 10 through 20 inclusive and E above 20. These endpoint choices are explicit project conventions. Apply grades only to complete synthetic examples. The activity matters. For example, grade C is favourable for walking through, intermediate for strolling and unfavourable for sitting.

Define a bin by flow direction d, reference speed u in m/s and nonnegative integer hours n. Directions follow Case D, counterclockwise from +x towards +y, describing where air flows. They are not meteorological bearings. Use 16 equally spaced headings starting at zero as a test grid. Use discrete speeds without interpolation. Calms have no heading and stay in the denominator N. Reject invalid bins, negative or nonfinite gains and zero total hours.

At each location, count H hours for which K(d) u > 5. Treat M non-calm hours with absent K as unresolved. Retain the interval [H/N, (H+M)/N]. Withhold the point estimate and grade whenever M > 0. Never redistribute hours over available angles.

## Fixed checks

1. Give each 1,000-hour fixture 60 calms. Give 14 headings 50 hours each at 2 m/s. Assign 120 hours each to 22.5° and 45°, together containing 120 hours at 4 m/s and 120 at 2 m/s. Pair 10, 60 or 110 fast hours with 22.5° and the remaining fast hours with 45°. Set K to 1.5 at 22.5° and 1 elsewhere. Only fast hours at 22.5° qualify. Require exactly 10, 60 and 110 exceedances and grades A, C and D. Test equality at 5 m/s, grade boundaries, calm hours and missing responses separately.
2. Use only the middle fixture for the coverage audit. Verify sample hashes, coordinates and numerical checks for four layouts × two angles × 66 probes. Use K = magnitude of the iteration-600 mean velocity divided by the 5 mm approach speed of 3.833 m/s. Record critical reference speed 5/K, undefined for zero gain. Require 528 factors and 264 intervals, each retaining 700 unresolved hours. Exclude the earlier 0° run on a different grid.
3. Withhold all annual outputs. The climate is invented, coverage is sparse and the incident flow remains unqualified. The 5 mm probes represent 2 m at full scale, whereas the paper illustrates 1.75 m. There is no site exposure transfer. Steady vector magnitude also differs from hourly mean scalar speed. The interval quantifies missing directions alone under assumed gains.
