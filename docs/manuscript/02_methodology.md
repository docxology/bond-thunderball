# Methodology {#sec:methodology}

## Dive planning

Dive planning in `src/thunderball/dive_planner.py` rests on two pieces of
physics. First, absolute ambient pressure rises by one bar every ten metres:
`P(d) = P_surf + d/10`. Breathing demand at depth scales with this pressure,
so a diver with a surface air consumption (SAC) rate of
{{CONFIG_SAC_LMIN}} L/min uses `SAC * P(d)` litres per minute at depth. A
cylinder of {{CONFIG_CYLINDER_CAPACITY_L}} L filled to
{{CONFIG_FILL_PRESSURE_BAR}} bar therefore holds
`{{CONFIG_CYLINDER_CAPACITY_L}} * {{CONFIG_FILL_PRESSURE_BAR}}` litres of
free gas, and the bottom time follows by dividing usable volume by the
at-depth demand.

Second, inert-gas loading is modelled with the **Bühlmann ZH-L16A** tissue
model: sixteen compartments, each with a nitrogen half-time and a pair of
coefficients `(a, b)`. Bühlmann states the constraint as a tolerated *ambient*
pressure, `P_amb_tol = (P_tissue - a) * b`; inverted for the tolerated tissue
tension at a given ambient pressure this is the M-value line

```
M(P) = P / b + a
```

which puts the fastest compartment's surfacing ceiling at 3.27 bar and the
slowest at 1.28 bar. A compartment's inert-gas pressure approaches the
alveolar pressure `P_alv = f_N2 (P - pH2O)` exponentially on its half-time.

The **no-decompression limit** is the largest bottom time after which a
*direct ascent to the surface* remains legal, so every compartment is tested
against its M-value at **surface** ambient pressure — the ceiling the diver
must clear on the way up — and not against the inflated M-value at working
depth (@fig:ndl). The distinction is not cosmetic: at
{{CONFIG_RECOVERY_DEPTH_M}} m the ambient pressure is roughly five times the
surface value, so evaluating the ceiling at depth admits almost any bottom
time and overstates the limit by more than an order of magnitude. The limit is
located by bisection on bottom minutes; when a dive exceeds it,
`plan_decompression` emits ascending stop holds that discharge the controlling
tissue.

`plan_dive` is the single entry point that combines the two: it takes the
cylinder, SAC rate, and depth, flies `min(air_limit, NDL)` unless an explicit
bottom time is requested, plans the decompression schedule for the profile
actually flown, and reports which limit bound. Gas for each decompression stop
is charged at that stop's own ambient pressure — a 6 m hold costs about 1.6x
the surface SAC volume — so the reported gas requirement is a real budget
rather than a surface-rate approximation. Both the mission adapter and this
manuscript's token generator call `plan_dive`, so the two cannot disagree.

## Convoy integrity

Convoy analysis in `src/thunderball/convoy_integrity.py` treats the escort
screen as a set of bearing angles around the protected formation. Two angular
quantities are reported and they are not the same thing. The **angular gap**
is the *spacing* between consecutive escort bearings; the largest gap measures
how thinly the screen is spread and is computed from bearings alone, with no
knowledge of any detection half-angle. The **largest uncovered sector** is the
widest arc no escort watches, which does read the half-angle: each escort
defends an arc of `2 * half_angle` around its bearing, and a screen whose arcs
overlap has a positive largest spacing and a zero uncovered sector. Reporting
the spacing as though it were an unwatched arc would overstate the screen's
exposure, so the two are computed and reported separately
(`largest_gap` and `largest_uncovered_sector`). **Coverage fraction** is the
unioned defended arc divided by 360°. Its pointwise companion
`is_bearing_covered` answers whether one specific bearing falls inside any
escort's arc, measuring separation on the circle so the 0/360° seam needs no
special case; sweeping it around the compass draws the screen's actual
coverage rosette (@fig:convoy).

The **integrity score** combines a sigmoid gap penalty with coverage:

```
score = 1 / (1 + exp((gap - 60) / 12))  *  (0.5 + 0.5 * coverage)
```

Scores above 0.7 are rated `ok`, between 0.4 and 0.7 `marginal`, and below
0.4 `breached`. Layered over the continuous score is a hard **sector ceiling**
(`marginal_under_deg`): a screen whose largest gap reaches it is downgraded
from `ok` to `marginal` even when the score would have passed it, which lets a
mission impose a sector width narrower than the score's nominal 60° knee
without retuning the score. The ceiling can only downgrade, never upgrade.
`min_escorts_for_coverage` returns the smallest uniform screen that reaches a
coverage target.

## Submersible logistics

Submersible logistics in `src/thunderball/submersible_logistics.py` models
underwater propulsion with a cubic speed-power law plus a constant hotel
load: `P(v) = k v^3 + H`. Endurance is `E / P(v)`, and range is
`v * E / P(v)` (@fig:range). The speed that maximises range balances the
cubic drag term against the hotel load; because `R(v)` rises then falls, the
optimum is found from the derivative vanishing at `k v^3 = H/2`. The inverse
problem — energy required to transit a given range — inverts the cubic via a
bounded root-find on the imbalance `f(v) = R k v^3 - E v + R H`.

## Passive sonar detection

Detection modelling in `src/thunderball/sonar_detection.py` uses the passive
sonar equation. **Thorp absorption** gives the frequency-dependent seawater
attenuation (`alpha(f) = 0.11 f²/(1+f²) + 44 f²/(4100+f²) + 2.75e-4 f² + 0.003`
dB/km), and **transmission loss** combines spherical spreading with
absorption: `TL(R) = 20 log10(R_m / 1 m) + alpha(f) R_km`, with
`R_km = 1.852 R_nm` and `R_m = 1000 R_km` (@fig:sonar). The **signal
excess** `SE = SL - TL - (NL - DI) - DT` is the detection margin; the
**detection range** is where `SE` crosses zero, located by bounded bisection.

## Set-and-drift navigation

Navigation in `src/thunderball/current_navigation.py` works in the
east/north plane with the current expressed as a set/drift vector. Own
velocity and current are vector-added to give ground velocity, and dead
reckoning integrates it over time. **Course to steer** solves the classic
vector triangle: the current's component perpendicular to the desired track
is cancelled by a component of own velocity, `theta = asin(-c_perp / v)`,
giving the heading that makes good the track. **Cross-track error** is the
signed perpendicular distance off the track line, and the drift distance over
the dive's *planned* bottom time — `min(air limit, NDL)` as reported by
`plan_dive`, which is the time the team is in the water, not the longer air
budget it never flies — is checked against the recovery radius (@fig:drift).

## Convoy interdiction

Interdiction in `src/thunderball/interdiction_analysis.py` layers relative
motion over the static screen. The **closest point of approach** between a
threat track and the convoy follows from relative position and velocity:
`t_cpa = max(0, -dot(rel_pos, rel_vel) / |rel_vel|²)` and
`d_cpa = |rel_pos + rel_vel t_cpa|`, with closing speed derived from the same
dot product. The **screen penetration time** is the chord across the largest
inter-escort spacing (`2 r sin(gap/2)`) divided by the interceptor's speed.

**Time to minimum separation** comes from the constant-velocity range profile
`range(t)² = d_cpa² + |rel_vel|² (t - t_cpa)²`, so the range first falls to a
limit `R` at `t = t_cpa - sqrt(R² - d_cpa²) / |rel_vel|`. When `d_cpa >= R`
that root does not exist and the time is infinite: the CPA is by definition
the smallest range the threat ever achieves, so a CPA outside the limit means
the limit is never reached at all. The **interdiction status** is then a race
between three times: `breached` when the threat reaches minimum separation
before the escorts' reaction time, `penetrated` when the gap chord is crossed
before it, and `held` otherwise — including a diverging threat.
