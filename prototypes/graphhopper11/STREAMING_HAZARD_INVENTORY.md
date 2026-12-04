# Streaming source hazard inventory

Milestone 4 source-producer slice, 1 December 2026. The source inventory reads a
checksum-pinned regular OSM 0.6 XML snapshot and returns aggregate observations.
It does not import a graph, serve routes, associate roads, activate exclusions or
write any files. It is separate from the registered preview importer and does not
increase that importer's limits.

The reader handles objects incrementally, retaining only the current object's tags
and role counts. Completed objects are discarded. It does not build an in-memory
XML tree or retain a country-sized ID set. Parser callbacks limit depth, attributes,
tag counts and object child counts; DTDs, entities, deleted objects and malformed
XML refuse. These limits are not a measured peak-memory/capacity guarantee.

Input must be an existing XML snapshot. A PBF must first be exported by a separately
reviewed operator process, retaining the original PBF identity and export provenance.
This module neither invokes osmium nor downloads or converts a PBF. It hashes the
bytes while parsing, rereads the same descriptor to recheck the digest and checks
file metadata before returning a result. Symlink final components and nonregular
files refuse. Failure emits no partial inventory or source path.

Counts distinguish speed-camera nodes, traffic-signal nodes, maxspeed enforcement
relations, traffic-signal enforcement relations and other enforcement relations.
Traffic signals are not classified as cameras. Node and relation counts are separate
observations, never a deduplicated hazard total. Unsupported from/to/device role
layouts remain counted. A three-role layout alone does not prove valid member types,
reference closure, road membership, direction or compatibility with the association
helper. Duplicate object IDs and reference closure are explicitly UNVERIFIED;
this is not an OSM integrity validator or a camera-association validator.

The result records the XML byte digest, reader-code digest, bytes and counts. It
contains no coordinates or device/object IDs. Freshness, completeness, issuer trust,
graph and road-direction association remain UNVERIFIED, including for an empty map.
All routing permissions remain false and production migration stays NO_GO.

## Use and integration boundary

The module exposes `inventory_source(path, expected_sha256)` and an optional CLI:
`python -m prototypes.graphhopper11.hazard_inventory --source PATH --source-sha256 SHA256`.
Only use an approved existing public snapshot; no VPS command or execution is part
of this change. The CLI prints a summary to stdout and exits nonzero on refusal.

This supplies the source-observation stage of a future country-scale producer.
It is not yet a trusted country-scale evidence producer: the export provenance,
trusted issuer, spatial coverage artifact and current graph association still need
verification. In particular, its observations cannot populate directed-edge evidence
or a complete-coverage claim in the separate coverage envelope. No compiler or
request eligibility gate consumes these counts.

Acceptance here covers streaming many objects without leaking tags, separate node/
relation semantics, malformed/hostile XML refusal, checksum and regular-file checks,
changed-source refusal and failure redaction. No real UK/US inventory, PBF export,
VPS capacity or mandatory-avoidance acceptance is claimed. General adapter integration
and the original Milestone 4 direction/junction/rebuild/leg matrix remain open.
