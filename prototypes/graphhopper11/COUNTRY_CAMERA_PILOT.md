# Read-only selected-camera country-graph pilot

Milestone 4, 4 December 2026. This pilot observes selected public camera relations
against an existing graph. It does not import a graph, calculate a route, start a
listener, enable exclusions or change app eligibility. No owner VPS run is included.

## Native scan and bounded source comparison

`ReadOnlyRouteRegression.java` adds a separate `audit_selected_ways` fixture mode.
It requires empty routing cases and exactly one `way_ids` option. It loads the
existing graph with writes disabled and no import fallback, scans all base edges,
and retains geometry only for the selected OSM way IDs. It requires the imported
`osm_way_id` encoded value. Absence of that value refuses rather than substituting
nearest-road matching. CH/LM preparation is not used for this scan.

Limits: 64 positive signed-32-bit way IDs, 20 million base edges, 512 retained edges
and 4,096 geometry points. Duplicate IDs and exceeded limits refuse the whole scan;
there is no truncated-success result. The scan observes geometry and encoded OSM
IDs, not the historical correctness of the importer. Full-graph scanning is bounded
but not indexed; country-scale runtime and memory remain unmeasured.

`country_camera_pilot.run_pilot` accepts a pinned GH11.1 JAR, existing config and
graph, a separately supplied bounded XML source extract, and externally expected
`source_sha256`, `config_sha256` and `graph_version`. The graph version is the
existing bridge's canonical digest of all graph-file hashes. It hashes those inputs
before and after native work, uses a temporary fixture directory, and applies a
120-second subprocess / 2 MiB capture limit and 1 GiB Java heap. Budget exhaustion
refuses; it never proves absence of a match or route. Source XML keeps the existing
8 MiB / 64-way / 4,096-point validation limits. This does not load the country PBF
into Python or relax the bounded source importer.

Only explicit supported enforcement relations select scan ways. The comparator
requires exact source-vertex endpoints and matching quantized source geometry,
allowing only the existing collinear reduction. It checks unique geometry-to-way
membership and gap-free, nonoverlapping interval coverage. Candidate direction
comes from relation from/to roles and native geometry orientation, never camera
bearings, nearby-road distance or source way order. Opposite relations therefore
produce opposite graph-local keys. Missing, simplified, displaced, overlapping or
ambiguous evidence cannot supply candidate keys. Other unsupported observations
and standalone cameras stay visible as UNVERIFIED.

A match is named `MATCHED_SELECTED_SOURCE_AND_NATIVE_DIRECTION`; it is deliberately
not the existing import-receipt-backed association status. The report records source,
config, graph, JAR, runner, producer and observed-inventory identities. Parent-PBF
extraction provenance, import lineage, coverage, freshness and route traversal remain
UNVERIFIED. All routing/navigation/automatic-selection permissions remain false.
`match_selected_inventory` is a pure diagnostic comparator; caller-supplied rows do
not grant native evidence or routing authority.

## Operator boundary and acceptance

No executable VPS script is issued by this change. An owner run requires separately
reviewed public XML extraction/parent provenance, the expected config and graph
identities and a container command mounting graph/config/source/JAR read-only.
Hashing a country graph twice may be I/O intensive; review the resource window first.
The existing source graph must never be deleted, rebuilt or made writable to get a
match. Graph simplification may cause an honest UNVERIFIED result; record that gap
rather than loosening geometry checks. The pilot writes only disposable scratch.

Native regression uses a small actual checksum-pinned GH11.1 graph in both source
way orders, not a UK country graph. It checks selected scanning, opposite relation
directions, unchanged graph hashes and refusal of stale expected graph identity
before Java. Pure controls cover incomplete/malformed reports, wrong way IDs,
duplicate keys, absent/displaced geometry and overlapping intervals. Existing native
provenance checks run alongside it to protect the original receipt-backed path.

Next acceptance is an approved read-only owner run against the retained UK graph.
Its outcomes should be matched/unsupported/ambiguous observations with identity
bindings and an explicit gap report. Even a successful selected pilot does not close
country-wide coverage, general request eligibility or the original Milestone 4
turn/leg/rebuild matrix. Navigation and production migration remain NO_GO.
