# Registered mapped ferry exclusion — Milestone 3

This extends the existing selected-settings milestone within PR #540. Only
operator-registered previews are eligible. GH8, UK production, authentication,
existing graph imports and device data are unchanged. Navigation remains false;
production migration remains NO-GO.

## Classification and enforcement

The operator must opt a case in with literal `no_ferries: true`. Client flags or
an encoded-value inventory alone cannot confer the capability. The compiler then
preserves the selected ferry requirement and compiles it for that registered
case. Unsupported mandatory categories still refuse before routing or cache reuse.

The runner requires `road_environment` on the actual loaded graph. Flexible-mode
requests combine `road_environment == FERRY` priority zero with existing toll and
motorway exclusions. Every original directed edge in every returned candidate is
independently checked against the loaded graph. Virtual segments retain their
original-edge trace; whole-journey alternatives and intermediate visits receive
the same checks. No independent-leg splicing or fallback is introduced.

The native report exports ordered road-environment observations. Python verifies
flag identity, exact trace coverage, valid enum values and absence of FERRY before
publication or cache reuse. Bad evidence refuses the entire response. Case/settings,
policy, source and graph identities remain bound into caches and references. Full
application request and restoration paths preserve the mandatory selection.

## Exact GH11.1 meaning and limitations

Authoritative release-tagged sources:

- [OSMRoadEnvironmentParser.java](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/routing/util/parsers/OSMRoadEnvironmentParser.java)
- [FerrySpeedCalculator.java](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/routing/util/FerrySpeedCalculator.java)
- [GraphHopper.java](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/GraphHopper.java)
- [RoadEnvironment.java](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/routing/ev/RoadEnvironment.java)

GH11.1 assigns FERRY for `route=ferry` unless `ferry=no`, and for
`route=shuttle_train` unless `shuttle_train=no`. This setting therefore excludes
both mapped ferries and mapped vehicle shuttle trains, preserving the existing
Voyagr `road_environment == FERRY` preference semantics. It does not independently
exclude bridges, tunnels or fords. Those still face ordinary access/turn checks.
The production helper's 0.01 preference penalty is unchanged; the isolated
mandatory model uses zero.

Imported OTHER/ROAD/BRIDGE/TUNNEL/FORD values are observations, not proof that OSM
coverage is complete. Missing or mistagged ferries, relation-only classification,
conditional access, vehicle eligibility, current timetables/prices and physical
phone behaviour remain unverified. No timetable-aware routing or universal
ferry-free claim is made. Ferry coverage and legal restrictions remain UNVERIFIED.
GH11.1 automatically imports `road_environment` for instructions/snap prevention,
even if omitted from `graph.encoded_values`. Runtime enum lookup remains required;
missing/corrupt evidence refuses. This patch does not rebuild
or activate an existing UK/US graph.

## Acceptance

Generated public synthetic fixtures exercise a ferry and a shuttle train, a road
bypass, primary/alternative/whole multi-stop and virtual-endpoint paths, combined
motorway/toll/ferry settings, no compliant preview, GH11.1 default-imported attributes,
corrupted cached observations, full settings and saved-reference restoration.
A direct native-validator harness bypasses the request model to prove that actual
ferry/shuttle paths are rejected independently. A fresh loopback-only browser
context checks the retained rule, route drawing, reference restoration, refusal
of unsupported unpaved avoidance, disabled Start and retained synthetic storage.
No physical-phone acceptance is claimed.

Commands (the JAR must match the repository's pinned SHA256):

```sh
GH11_PROTOTYPE_JAR=/path/to/graphhopper-web-11.1.jar .venv/bin/python -m pytest -q tests/test_gh11_policy_compiler.py tests/test_gh11_isolated_app.py -k mapped_ferry
GH11_PROTOTYPE_JAR=/path/to/graphhopper-web-11.1.jar GH11_BROWSER_ACCEPTANCE=1 .venv/bin/python -m pytest -q tests/test_gh11_isolated_app.py
npm run lint:tests
npm run test:ci -- --maxWorkers=2
```

Exact-head results are recorded on PR #540. The preceding combined CI job took
14m15s against a 15-minute outer limit; this revision gives setup and added
fixture coverage a 20-minute job allowance. Per-request, process-output, node,
browser and search budgets and assertions are unchanged. A longer outer CI
allowance is not performance or production capacity evidence.

Next settings gap: mapped unpaved-surface avoidance needs its own classification
and validation audit; the legacy TRACK/PATH proxy must not be promoted to complete
surface coverage. General hazard association/coverage, capacity, updated phone
acceptance and migration/rollback remain separate open milestones.
