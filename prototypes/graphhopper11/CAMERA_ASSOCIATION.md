# Milestone 4: bounded directional enforcement-relation association

This describes the standalone association helper after the registered crossing
preview. The helper grants no routing authority. Its subsequent explicitly
registered consumer is documented in [Registered camera preview](REGISTERED_CAMERA_PREVIEW.md). PR #541 remains unmerged pending approval.

## Source semantics checked

Primary sources consulted 28 November 2026:

- [OSM enforcement relations, revision 3105039](https://wiki.openstreetmap.org/w/index.php?title=Relation:enforcement&oldid=3105039):
  explicit `from`, `to` and `device` roles disambiguate an approach, including
  off-road devices; the `from` point may be a warning/sign location. Different
  enforcement categories and multi-role/multi-direction arrangements exist.
- [OSM speed-camera mapping](https://wiki.openstreetmap.org/wiki/Tag:highway%3Dspeed_camera):
  a camera's bearing describes facing orientation, not by itself an enforced
  driving approach. Roadside placement can use an enforcement relation.

Implementation deliberately supports a strict subset: exactly one distinct node
for each of `from`, `to` and `device`, with both anchors on exactly one supported
source road way. Closed/repeated/ambiguous geometry, turn-specific multi-way
approaches, internal junctions, grade/conditional contexts, optional roles,
average-speed/combined/unknown categories and incomplete relations are not guessed.
They remain visible as UNVERIFIED observations, with no candidate keys.

`enforcement=maxspeed` requires a speed-camera device node. Explicit
`enforcement=traffic_signals` distinguishes a red-light enforcement relation from
an ordinary signal, and accepts its documented signal-device representation.
Signal nodes without that relation are listed separately; this does not prove
physical absence of a camera. Standalone speed-camera/bearing-only nodes stay
UNVERIFIED. Numeric/cardinal device bearings never select a road or invert the
explicit relation approach. Surveillance camera bearings are not treated as
traffic-enforcement direction evidence.

## Observed native evidence

`camera_association.py:source_relations` reuses bounded source object/ID/history
validation, verifies every read against the immutable source hash, and preserves
unsupported observations. The module's loaded code identity is checked too.

`associate_inventory` requires the actual local bridge, its matching source/graph
context, observed fresh-import receipt and retained independently validated native
inventory digest. It rechecks current manifest/graph/config/runtime/source/log
identities and the complete source-to-edge geometry proof. Missing, truncated,
relabelled, duplicate, displaced, unprimed, stale or cross-graph evidence refuses.

Exact rational positions on the source's quantized polyline locate the relation
interval and its overlapping observed edges. Coverage must have neither gaps nor
overlap. Each candidate key uses actual native geometry orientation relative to
`from` -> `to`, independently of source way order or device location. Opposite
relations yield opposite directed keys. Camera coordinates are never projected
onto a nearby road, carriageway or bridge; there is no radius or polygon rule.

Keys are graph-local **candidates**, not active exclusions. An original edge can
extend beyond the relation interval, and that interval is not certified physical
measurement coverage. Turning/partial/virtual-route semantics and any future
restriction need separate validation before activation. This report does not
certify car access, turn legality, live enforcement, source completeness or freshness.

The report always disables routing, navigation and automatic selection; mandatory
avoidance, route traversal, coverage and freshness remain UNVERIFIED, and production
migration is NO_GO. The helper alone enables no camera category; the separate registered preview
requires current proof and independent traversal validation. Existing general
warning, camera alert, voice, notification, GPS, simulation and debounce paths are
untouched. Ordinary signals are not globally classified as cameras by this helper;
this is not a claim to repair every legacy frontend warning path.

## Deterministic checks and remaining gates

The focused file uses actual checksum-pinned GH11.1 imports in both source way
orders, explicit opposite approaches, a device located at the parallel road's
coordinates, a separate bridge, a red-light relation, an ordinary signal and an
unlinked bearing-only camera. Native baseline trajectories confirm the matching
and opposite directed keys. Negative controls verify source/graph/code/import/
inventory bindings, unsupported role/category/junction contexts and refusal of
all three mandatory camera categories before further engine work.

Run `tests/test_gh11_camera_association.py` with `GH11_PROTOTYPE_JAR` set to the
pinned JAR. Without it, source checks run and native checks explicitly skip. The
backend file selection and native CI workflow include this file. No additional
browser feature or endpoint is introduced.

Existing limits remain: 8 MiB XML, 4,096 source nodes/references, 64 ways/relations,
4,096 relation members, 64 reported observations and 512 native edges/4,096 points.
PBF/country data, real camera direction, junction/turn enforcement, general source
coverage and freshness remain unverified. The [registered camera-exclusion/traversal path](REGISTERED_CAMERA_PREVIEW.md)
consumes this evidence separately; these observations alone cannot enable it.
Milestone 3 stays PARTIAL; Milestone 4 and later performance/phone/rollback gates
remain open. No production/VPS access, deployment or private location-history
access is involved.
