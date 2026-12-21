# Does stronger lift reduce downwind drift?

**Chelan, Washington, USA · June 2024–2026 · Six paragliding competitions**

We analysed 3,255 IGC files from the [Outclimb competition archive](https://github.com/BarlowR/igc-comp-analysis-web/blob/07b2319741488b37aec524799429277b432e2ebe/src/archive-manifest.json). The study measures how the centres of pilots’ turns move downwind. Its purpose is to improve retrospective estimates of where usable lift may have originated.

## What changes with climb rate?

A pilot climbing faster spends less time gaining 100 m. We also tested whether the pilot's horizontal drift **per second** decreases. Across 1,147 matched pairs of groups on 26 days, the mean wind estimate rounded to 3.67 m/s on both sides.

| Daily averages across matched groups | Weaker climbs | Stronger climbs |
|---|---:|---:|
| Net climb rate | 1.45 m/s | 2.89 m/s |
| Downwind speed of turn centres | 3.12 m/s | 3.17 m/s |
| Downwind displacement per 100 m gained | 276 m | 122 m |

The 56% reduction in displacement per 100 m is consistent with the shorter time spent climbing. Displacements were calculated per sequence before averaging. Matched groups came from the same day and differed by at least 1 m/s in climb rate. Maximum differences were 0.5 m/s in wind speed, 30° in wind direction, 250 m in altitude, 90 minutes and 10 km. Each day carried equal weight.

## Main test and replication

After removing 12 exact duplicates, 38,304 climbing sequences contained at least four coherent turns. For 22,073 sequences, at least three other tracks provided a local wind estimate of at least 2 m/s. We used the median slope of turn centres over time along each horizontal axis and projected the result onto the estimated wind direction. Nearby sequences shared weight within 5,383 groups.

Within days, an additional 1 m/s of net climb corresponded to **−0.006 m/s** of downwind speed after adjusting for wind speed, direction, time, altitude and location. The 95% bootstrap interval across days and groups spanned −0.065 to +0.059 m/s. Daily slopes were negative on 14 days and positive on 12. Excluding 37 more records with shared turns gave −0.003 m/s.

On the seven 2026 dates, adding climb rate and its interaction with wind speed to a model fitted on 2024–2025 reduced mean absolute error from 0.9121 to 0.9114 m/s. This small improvement provides little support for a general climb-dependent correction to drift speed.

## Why more observations would help

Other pilots may circle in the same air. Restricting reference tracks to 250–1,000 m away yielded a more negative slope of −0.062 m/s, with a 95% interval of −0.121 to +0.006. The subset changed as well. This warrants a test with wind estimated independently of the observed climbs. Net pilot climb also depends on glider sink and centring. Terrain and ground sources were outside this study.

A useful extension would compare different sites, seasons and flight densities with permission to process pseudonymised tracks. We would separate training and test sites, compare against independent wind estimates, add terrain and evaluate backtracking against lower-altitude observations from other pilots. A ground-source accuracy claim would require its own validation. Published outputs would remain aggregate, with no pilot identifiers or individual tracks.

[Daily statistics](../resultats/derive/journees.csv) · [Adjusted estimates](../resultats/derive/effets.csv) · [2026 predictions](../resultats/derive/prediction-2026.csv) · [Methods in French](methode.md)
