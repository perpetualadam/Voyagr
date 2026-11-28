# Milestone 4: bounded source-to-imported-edge railway crossing association

PR #540's default-off application connection was squash-merged into main at
`9c845ec7c7d3bef71c50fd905cd839f4362c4b04`. No deployment accompanied that merge.
This is the first crossing-association slice of existing Milestone 4, not a new
milestone, live avoidance capability or general-data coverage certificate.

## Implemented evidence path

`crossing_association.py:source_memberships` reads a hash-bound, bounded operator
OSM XML snapshot. An ordinary road crossing requires the same **node ID** in the
road way and a supported railway way. An equal coordinate with a different node,
a nearby road, geometric intersection, bridge or parallel carriageway does not
establish membership. Supported source road/rail types are explicit. Split source
roads retain every member way. Pedestrian-only crossings are distinguished from
road crossings; motor-access overrides and unknown contexts remain unverified.

Conditional/namespaced classification, shared grade/bridge/tunnel context,
relations touching the node/parent ways, absent rail or road parents and unknown
road types do not get guessed associations. Duplicate/deleted/missing/malformed
objects and bounded-budget violations refuse. Every read is checked against the
source hash before parsing, including a changed read followed by file restoration.

`associate_inventory` accepts an actual local bridge with the existing observed
fresh-import context and independently validated native inventory digest. A cold
bridge cannot adopt a caller's inventory as proof. The complete inventory checker
revalidates source-way IDs and unique exact geometry; a changed digest, graph,
source, import log or code refuses. The existing pinned engine/config/registry/
runtime manifest and graph files are checked before and after association.

The crossing's source membership must also lie exactly on the matching imported
edge's quantized polyline. GH11.1 can simplify a collinear crossing out of its
stored vertices: exact rational position on that source-matched segment is valid
supporting evidence. No radius, nearest-road lookup or hazard polygon is used.
All matching road arms must be observed, or the crossing remains UNVERIFIED with
no partial directed-key list. Both directed keys are listed for a matched road
crossing. This does not interpret directional camera semantics or certify road
access, turn legality or live barrier state.

The result binds source, graph, validator, import receipt and inventory identities.
It always reports routing/navigation/automatic-selection false, mandatory
avoidance and hazard coverage UNVERIFIED, route traversal UNVERIFIED and production
migration NO_GO. This is operator-owned observed evidence, not a signed certificate
or an HTTP input contract. There is no endpoint, policy flag, route mutation,
production import or network lookup. The mandatory crossing rule still refuses
before engine work; the existing compiler is deliberately unchanged.

## Verification and bounds

The focused test file includes source controls and an actual checksum-pinned
GH11.1 fresh synthetic import. The native fixture contains a road/rail shared-node
crossing, a collinear simplified road edge, a nearby parallel road, a same-coordinate
bridge node with a different ID and a pedestrian-only rail crossing. Native
inventory checks reject missing, duplicate, relabelled, displaced and truncated
observations. A simulated missing road-member control verifies no partial result
is published; it is not presented as native graph-coverage evidence.

Run:

```
GH11_PROTOTYPE_JAR=/path/to/pinned/graphhopper-web-11.1.jar \
  .venv/bin/python -m pytest -q tests/test_gh11_crossing_association.py
```

Limits: 8 MiB source XML through the existing loader; 4,096 nodes/way references,
64 ways, 64 relations/4,096 relation members, 64 crossings, and the existing
512-edge/4,096-point inventory limit. PBF, country graphs, closed/repeated source
ways, ambiguous/compressed geometry and inherited unsupported import contexts
remain outside this bounded implementation. Empty results do not establish that
no physical crossings exist. Source timestamps do not establish current freshness.

## Remaining original gates

Milestone 4 remains pending. Next is to connect independently established crossing
associations to registered mandatory edge exclusion and independently validate
every route/alternative/leg/reroute/cache result. This report alone must not enable
that rule. General crossing completeness/freshness, camera direction/carriageway
association, junctions, general turn/stop legality and real UK/US data remain open.
Milestone 3 remains PARTIAL; performance, phone acceptance and rollback/deployment
remain pending. No production or physical-phone result follows from these tests.
