# Registered mapped railway-crossing exclusion — preview only

This extends PR #541's bounded association work. Application defaults and production
configuration stay unchanged. General coverage, legal correctness and physical
barrier state remain unverified; navigation and automatic selection stay disabled.

A case explicitly sets `no_railway_crossings: true` and source observation through
`observe_source: true` or `no_unpaved: true`. Only the latter excludes surfaces.
The registry must name a separate `crossing_inventory_case`, an existing source-observing
case without hazard exclusions. This retains the bounded observed-import and
source/inventory proof path, with paving restrictions only when explicitly selected. Missing,
cyclic or invalid registration refuses before engine work.

An opted-in bridge performs the fixed public inventory probe during construction,
before serving requests. Ordinary factories do not perform it. The independently
validated native inventory establishes the retained in-process digest; current
source/graph/config/runtime/import identities and exact shared-node associations
are required. Unknown associations or an empty road-crossing key set refuse
startup. Supported foot-only crossings are not converted into road exclusions.

Only this registered path allows COMPILED for the selected railway-crossing rule.
The standalone association report grants no authority. Unregistered or unresolved
mandatory requests still refuse. No client case, model, receipt or edge list can
install the capability; existing unsupported-rule and profile checks remain active.

Before routing, associations are recomputed against the retained native inventory.
Internal keys are passed to the Java runner, which requires valid integral keys in
both directions and combines them with existing mandatory exclusions. Request-local
weighting and QueryGraph/original-edge mapping exclude them during search. Native
post-validation independently rejects forbidden traversals on every candidate.
There is no unsafe padding, independent-leg splicing or alternate-engine fallback.

Python recomputes associations from the returned complete inventory, checks the
exact block set and validates every candidate's edge intervals, actual QueryGraph
traversal, geometry, instructions and visit/leg boundaries. One malformed final
candidate refuses the whole response before publication. Complete multi-stop
alternative search retains every ordered visit. Candidate evidence reaches the
app preview with general coverage/freshness/legal/access claims still UNVERIFIED.

Cached raw evidence takes the same validation path; corrupt or stale proof refuses
without weaker retries. Full settings, via or zero-minute stop semantics survive
fresh reroutes and saved-reference restoration. Routing never mutates the graph.

## Verification

The focused tests use actual checksum-pinned GH11.1 fresh synthetic imports:

- Primary/reverse routes and safe virtual endpoints.
- Three/two/one alternatives; zero-route and blocked-destination refusal.
- Complete multi-stop alternatives and every leg, preserving continuous turn history.
- A crossing-bearing final candidate injected after calculation is refused atomically.
- Cached block corruption refuses without native or legacy fallback.
- An independent Java harness computes paths with exclusion weighting absent, then
  verifies native post-validation rejects the crossing in both directions.
- Full settings, fresh rerouting and saved restoration with via and zero-dwell stops.
- Invalid inventory registration and ambiguous proof refuse startup.
- Disposable authenticated loopback Chromium renders three routes, restores the
  policy, retains synthetic storage, refuses unsupported replacement and keeps
  Start disabled. No real GPS, production origin or private device data is used.

Run `tests/test_gh11_crossing_association.py` with `GH11_PROTOTYPE_JAR` set to the
pinned JAR and `GH11_BROWSER_ACCEPTANCE=1`; locally set `CHROMIUM_BINARY` as needed.
The full isolated/browser suite and the project's backend/Jest/lint selection
remain required. CI's collection budget is 25 minutes to accommodate the expanded
native coverage; individual request, browser and transport limits are unchanged.

The earlier source bounds remain: 8 MiB XML, 64 ways/crossings, 512 imported edges
and 4,096 geometry points. Unsupported/ambiguous source contexts still refuse.
No live UK/US data, PBF coverage or freshness proof is added. General turn/stop
legality, camera direction/carriageways, capacity, updated phone acceptance and
migration/rollback remain open. Milestone 3 stays PARTIAL; Milestone 4 is not
complete. Production migration remains NO_GO. No deployment or VPS operation is
included; PR #541 remains unmerged pending separate approval.
