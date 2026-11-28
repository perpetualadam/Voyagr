# Source-aware paved-surface validation — Milestone 3

This implements the validation layer identified by the unpaved-surface audit on
PR #540. It is deliberately separate from routing activation. No production code,
existing graph, VPS, settings, authentication or device data changes. General
mandatory unpaved avoidance remains unsupported; navigation remains disabled.
The bounded registered route integration now has separate checks in
[SOURCE_SURFACE_ROUTING.md](SOURCE_SURFACE_ROUTING.md).

## Implemented

`surface_policy.py` reads an operator-selected, SHA256-pinned UTF-8 OSM XML snapshot
of at most 8 MiB / 4,096 ways. It preserves all raw way tags in an immutable
in-process snapshot. It checks the file and validator implementation identities
before and after comparing evidence. Changed files/validator code, missing ways,
duplicate IDs/tags, deleted ways, malformed structures, XML entities/DTDs and
unsupported surface-bearing node/relation contexts refuse. This is a bounded
source reader, not a PBF/history/general import reader. There is no network client,
endpoint, import command or graph mutation.

The explicit mapped-paving allow-list is:

| Exact raw tag | Expected GH11.1 surface |
| --- | --- |
| paved | PAVED |
| asphalt | ASPHALT |
| concrete | CONCRETE |
| paving_stones | PAVING_STONES |
| cobblestone, sett, unhewn_cobblestone | COBBLESTONE |
| metal | PAVED |

This is a paving policy, not a comfort, smoothness, legal-access or vehicle-size
policy. Cobblestones can be rough. Wood and compacted material are conservatively
excluded from this allow-list without asserting that every such road is physically
unpaved. Track/primary road class does not override the raw surface classification.

The other recognized surface values/aliases are classified EXCLUDED_SURFACE.
Missing/empty, unknown, differently cased, mixed, colon-suffixed and whitespace
values remain UNVERIFIED. No case folding, trimming, ordinal comparison or fallback
to road class promotes them to paved. All namespaced surface keys, including
forward/backward, conditional, lanes and source:surface, are conservatively
unsupported pending explicit semantics. A valid base asphalt tag cannot override
one of those contexts. Surface-bearing node/relation contexts refuse the snapshot
instead of being silently omitted.

`validate_observed_surfaces` compares every supplied original directed-edge
observation against an exact source way and its allow-listed expected enum. It
requires matching source and expected graph identities, refuses invalid/empty/
oversized batches, malformed or conflicting edge/way mappings and enum mismatches.
One unknown/excluded observation refuses the whole batch. It checks up to 20,000
observations and classifies each source way once per call; no cross-call result
cache bypasses source verification. Reports retain every observation and content
identities, without returning raw tags or operator paths.

## Authority boundary — still NO-GO

A report says PASS_SOURCE_SURFACE_CHECKS_ONLY. It always retains:

- routing_allowed and navigation_allowed: false
- mandatory_avoidance, graph_association, route_traversal and surface_coverage:
  UNVERIFIED
- production_migration: NO_GO

This API compares scalar observations; a matching edge key/OSM-way ID or graph
version supplied by a caller is **not** proof that a real imported edge or route
has that identity. The operator snapshot and hashes are not signed certificates.
Nothing accepts this report as a public routing capability. The standalone report cannot enable the settings compiler. The registered
source-aware integration additionally requires an observed import and independent
native edge/geometry/traversal evidence; see SOURCE_SURFACE_ROUTING.md. Other cases
continue refusing mandatory unpaved rules before routing/cache access.

## Independent runtime evidence

`SurfaceClassificationAudit.java` exercises the actual GH11.1 OSMSurfaceParser and
OSMRoadClassParser on 27 in-memory public synthetic cases. It imports no graph and
makes no routing request. The JAR SHA256 must match the existing pinned 11.1 value.
The native regression demonstrates that:

- A paved track is penalized by the legacy TRACK/PATH proxy, while a gravel primary
  road is missed by it.
- The native parser reports ASPHALT in both directions for a base asphalt tag plus
  a backward gravel override; this validator refuses that raw source context.
- The parser normalizes asphalt:lanes to ASPHALT; this validator refuses that syntax.
- Eight observations pass only the source-surface checks; nineteen are refused.
  Even the eight retain negative routing/navigation permissions.

The authoritative release-tagged sources remain
[Surface.java](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/routing/ev/Surface.java),
[OSMSurfaceParser.java](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/routing/util/parsers/OSMSurfaceParser.java)
and [OSMRoadClassParser.java](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/routing/util/parsers/OSMRoadClassParser.java).
The legacy application proxy remains unchanged at
`voyagr/services/routing/costing.py:130–131`.

## Required next integration

This completes the source-validator slice, not full unpaved avoidance or
Milestone 3. The bounded registered XML adapter now implements the checks described in
SOURCE_SURFACE_ROUTING.md. General PBF/complex-geometry coverage remains unsupported.
Any broader adapter must independently establish graph-import
lineage and exact original edge-to-source-way membership, import surface into a
new separately approved graph, and attest actual QueryGraph traversals. It must
apply a strict surface model together with source-context exclusions and run this
validation on every returned primary/alternative, complete multi-stop leg, virtual
segment and fresh reroute. Cache and saved restoration must bind and revalidate
source, graph, validator, rule and traversal evidence. Client claims, graph bounds,
nearest geometry, a successful hash comparison or a previous preview cannot grant
those facts. Unknown compliance must refuse; no fallback may discard the rule.

No existing UK/US graph import, capacity benchmark, physical-phone acceptance or
production deployment is performed or established here. Those migration gates
remain open. Do not resume unrelated index/import research as an automatic new
milestone; the next work is this concrete surface-to-route integration contract.

## Checks

```sh
GH11_PROTOTYPE_JAR=/path/to/pinned/graphhopper-web-11.1.jar \
  .venv/bin/python -m pytest -q tests/test_gh11_surface_policy.py \
  tests/test_gh11_policy_compiler.py tests/test_gh11_app_settings_adapter.py \
  tests/test_gh11_app_request_bridge.py
npm run lint:tests
npm run test:ci -- --maxWorkers=2
```

The workflow includes the new tests and the real Java 17 parser probe. Exact-head
results are recorded on PR #540; no unperformed phone or production check is claimed.
