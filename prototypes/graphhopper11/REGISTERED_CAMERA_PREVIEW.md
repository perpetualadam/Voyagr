# Registered directional camera exclusions — isolated preview

This connects bounded camera association to explicitly registered GH11.1 preview
cases. Production and normal application defaults are unchanged. Navigation and
automatic selection remain disabled; production migration remains NO_GO.

## Registration and capability

Cases opt into `no_speed_cameras: true` and/or `no_red_light_cameras: true`.
The registry names a separate `camera_inventory_case` without camera or crossing
exclusions. All camera cases and the primer require observed source proof through
`observe_source: true` or `no_unpaved: true`. Only the latter applies surface
exclusion; see [independent source observation](INDEPENDENT_SOURCE_OBSERVATION.md). Missing,
cyclic or invalid registration refuses before engine execution.

Construction runs the fixed public inventory probe. Current source, graph,
configuration, runtime and import identities bind its complete independently
validated native inventory. Every relevant source observation must have an explicit
supported enforcement relation and observed directional association; unclassified
observations refuse registration. Selected categories must have nonempty evidence.
General source coverage and freshness remain UNVERIFIED.

Only this registered path compiles the corresponding selected camera rules.
The standalone association helper remains non-authoritative. Ordinary signals do
not become cameras; mandatory ordinary-signal avoidance requires its separate
[registered signal proof](REGISTERED_SIGNAL_PREVIEW.md), while unsupported
ordinary-signal and other-camera avoidance still refuse. Existing warning settings and production warning code are
untouched.

## Enforcement and independent validation

Before each route, the bridge recomputes selected associations. Server-generated
keys enter request-local Java exclusion weighting, preserving direction rather
than automatically blocking the reverse key. Camera, crossing, surface and manual
exclusions compose. There is no alternate-engine fallback or unsafe route padding.

Java independently checks every candidate after routing. Python independently
recomputes associations from the returned complete inventory, verifies the exact
block set and native flags, and checks every candidate's original directed-edge
intervals, QueryGraph traversal, geometry, instructions and complete leg boundaries.
Malformed fresh or cached evidence refuses the whole response before publication.
Full settings, restored plans and provider reroutes retain their policy bindings.

Exclusion conservatively blocks a whole original directed edge overlapping the
source relation interval. It does not certify a physical camera measurement zone.
A partial-edge journey can still have a compliant detour approaching in the
permitted direction. A bounded refusal does not prove global route impossibility.

## Regression evidence and commands

`tests/test_gh11_camera_preview.py` uses fresh synthetic GH11.1 imports, explicit
speed and red-light relations in opposite directions, ordinary signals, parallel
roads and paved bypasses. It covers three/two/one returned alternatives, refusal,
partial virtual endpoints, continuous multi-stop routing, settings/restore/reroute,
cache corruption, a malformed final candidate, independent native post-validation,
missing proof, unresolved source observations, and camera/crossing composition.
The real Chromium case checks HTTP policy preservation, rendered geometry,
restoration, retained local storage, unsupported-rule refusal and disabled Start.

Run with the checksum-pinned GH11.1 JAR:

```sh
GH11_PROTOTYPE_JAR=/path/to/graphhopper-web-11.1.jar \
GH11_BROWSER_ACCEPTANCE=1 CHROMIUM_BINARY=/usr/bin/chromium \
.venv/bin/python -m pytest -q tests/test_gh11_camera_preview.py
```

Also run camera/crossing association, existing isolated-app and backend CI file
selections, Jest and test lint. Native/browser cases explicitly skip without their
required opt-ins; skipped checks are not passes. General association, legal/turn
correctness, hazard completeness/freshness, real UK/US capacity, phone navigation
and operational rollback remain open gates. No deployment is implied.
