# Preserve source geometry in bounded proof imports

The owner's real-source bypass experiment imported five public ways and 53 nodes
from the checksum-pinned UK source, then refused during bridge inventory validation
with `surface_edge_association_unverified`. The read-only diagnostic found eight
native edges, of which six had the expected source endpoints but fewer intermediate
vertices than the corresponding source segments. No bypass acceptance was issued.

GH11.1 has separate import and response simplification controls:

- [`GraphHopper.init`](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/GraphHopper.java#L587)
  passes `Routing.INIT_WAY_POINT_MAX_DISTANCE` into the OSM reader config.
- [`Parameters.Routing`](https://github.com/graphhopper/graphhopper/blob/11.1/web-api/src/main/java/com/graphhopper/util/Parameters.java#L115)
  resolves that key to `routing.way_point_max_distance`.
- [`OSMReaderConfig`](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/routing/OSMReaderConfig.java#L28)
  initializes the import tolerance to **0.5 metres**. Its setter's Javadoc mentions
  a different default; the executable initializer is the evidence for this value.
- [`OSMReader`](https://github.com/graphhopper/graphhopper/blob/11.1/core/src/main/java/com/graphhopper/reader/osm/OSMReader.java#L346)
  simplifies stored edge geometry only when this tolerance is greater than zero.
- The prototype's `ReadOnlyRouteRegression.java` already sends the separate
  `way_point_max_distance: 0` request hint. That cannot recover vertices previously
  removed during import. Its inventory uses base-graph `FetchMode.ALL` geometry.

`surface_routing.prepare_observed_import` now explicitly sets
`routing.way_point_max_distance: 0` in newly generated bounded import configs.
The exact quantized source-polyline validator, independent exclusions, point/edge
limits, source tags, unknown paving and navigation prohibition are unchanged.
This applies only to the small XML proof-import path, not production or existing
UK graphs. More retained vertices can reach the existing geometry budget sooner;
that still refuses rather than truncating evidence.

## Regression evidence

A fresh synthetic road includes a roughly 0.11-metre non-collinear bend. Before
the config change, actual GH11.1 import followed by bridge initialization reproduced
`surface_edge_association_unverified`. With the fix, inventory retains that vertex
and source bytes remain unchanged. Forward/reverse previews preserve exact geometry,
camera exclusions, unknown paving and strict refusal of unsupported mandatory
unpaved avoidance. Removing the retained vertex from native inventory still refuses.
Operator-file acceptance separately tests a shallow curve through import and saved
plan restoration. These tests use synthetic source, not copies of the real UK data.

The native crossing regression now explicitly requires the source crossing vertex
to remain in stored geometry while retaining its shared-road, reverse-key, parallel
road, bridge and footpath isolation assertions. A separate synthetic control removes
only the collinear crossing vertex: equivalent geometry can still match the source,
but it cannot replace the bridge's already-bound native inventory. Crossing evidence
must refuse that changed observation with `crossing_native_inventory_changed`.

Run with the checksum-pinned `GH11_PROTOTYPE_JAR`:

```bash
python -m pytest -q tests/test_gh11_independent_source_observation.py \
  tests/test_gh11_operator_source_preview.py tests/test_gh11_surface_policy.py \
  tests/test_gh11_camera_preview.py
```

## Operational boundary and next step

Existing prepared bundles are not upgraded. The builder/config identities change,
so a separately approved fresh import with matching code and receipts is required.
Do not edit retained config/graphs, reuse old receipts, relax exact matching or
increase proximity tolerance. Preserve the failed real-source attempt for review.

The real five-way bypass has **not** been rebuilt or verified with this fix. Its
read-only source observations and diagnostic results are operator-provided evidence.
Country-scale storage/performance effects, full restriction and hazard coverage,
multi-stop/alternative-route parity and phone behavior remain unverified. Navigation
stays disabled; production migration remains **NO_GO**. No VPS changes are included.
