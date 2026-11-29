# Ordinary mapped traffic signals — registered GH11 preview

This extends the original Milestone 4 hazard-enforcement work. It does not change
production warnings, camera settings, GPS handling or navigation permissions.
Ordinary `highway=traffic_signals` nodes remain distinct from explicit red-light
enforcement relations and speed cameras. The feature avoids mapped signal road
edges; it does not know whether a signal is red, green, operational or present today.

## Supported bounded contract

An operator case explicitly sets `no_traffic_lights: true` with `observe_source:
true` or `no_unpaved: true`. Observation alone does not select surface avoidance;
see [independent source observation](INDEPENDENT_SOURCE_OBSERVATION.md).
The registry names a separate `signal_inventory_case` with no signal, camera or
crossing exclusions. That fixed public probe retains complete independently
validated native inventory from an observed fresh import. Current graph/source,
config/runtime/code/import identities must match before use. Ordinary cases without
opt-in retain the prior mandatory traffic-light refusal.

Source association supports every source road way explicitly sharing the signal
node, including a split road and a plain shared-node junction. Complete observed
geometry must account for every supported source road membership; a missing arm
cannot yield a partial proof. It never projects a nearby device onto a road.
Off-road nodes, unknown road types, relation contexts,
directional/classification metadata, conditional access and grade context remain
unverified. A selected signal case with any unresolved signal observation, no
observations or no matching keys refuses. The parser reuses the bounded source
object/history/reference checks; source and native inventory must remain unchanged.
Source classification is deliberately conservative; this is not general OSM support.

Both directions of every original edge containing the supported node on every
connected supported road are excluded. This deliberately treats all mapped arms
conservatively; source topology does not prove which physical movements a signal
controls. Shared coordinates without shared source node IDs do not create arms.
This can overavoid beyond the physical signal, including short partial journeys;
it is not a precise approach-zone model. No reverse direction is silently exempted.
Explicit camera direction rules remain independent and compose with crossing,
surface, signal and manual exclusions. Camera Off is not consulted by this path.

## Enforcement and failure behavior

Only registered current proof compiles the selected `traffic_lights` rule. Internal
source-derived keys enter request-local native weighting; clients cannot supply
keys or custom Java rules. Java checks integral key bounds, complete direction pairs
and every candidate's traversals after routing. Python independently recomputes the
source associations from complete native inventory, checks flags and the exact block
set, then validates every alternative, QueryGraph interval, geometry, instruction
and leg boundary. A malformed final alternative refuses the whole response before
publication. Corrupted cached proof refuses without weaker fallback.

Complete settings, ordered continuous vias/zero-dwell stops, saved restoration and
fresh reroutes retain policy/version bindings. Navigation and automatic selection
remain false. Bounded search refusal does not establish global route impossibility.
No production deployment or physical-phone acceptance is included.

## Regression checks

`tests/test_gh11_signal_preview.py` covers source classification/refusals, parallel
roads and a colocated bridge, actual native imports, both travel directions,
three/two/one alternatives, refusal, virtual points, complete legs, composition with
speed/red-light/crossing rules, cached/fresh corruption, settings/restore/reroute,
invalid registration and unresolved proof. Split-way and junction fixtures cover
all native road memberships, both travel directions, a second crossroad traversal,
missing-membership refusal, and an unsupported single arm preventing partial proof. An independent actual-Java postcheck
runs with exclusion search weighting bypassed and must reject both baseline
signal traversals. Real Chromium checks the HTTP calculation, rendered alternatives,
restored policy, retained synthetic storage and disabled Start.

```sh
GH11_PROTOTYPE_JAR=/path/to/graphhopper-web-11.1.jar \
GH11_BROWSER_ACCEPTANCE=1 CHROMIUM_BINARY=/usr/bin/chromium \
.venv/bin/python -m pytest -q tests/test_gh11_signal_preview.py
```

Source checks run without a JAR; native/browser checks explicitly skip unless their
requirements are supplied. General junction/approach association, source coverage
and freshness, legal/turn correctness, arbitrary journeys, real UK/US performance,
phone behavior and rollback remain open. Milestone 3 stays PARTIAL; production
migration remains NO_GO.
