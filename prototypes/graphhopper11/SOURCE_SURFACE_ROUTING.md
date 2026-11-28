# Registered source-aware surface routing — Milestone 3

This connects the source validator to the isolated application/native route path.
Only explicitly registered `no_unpaved: true` cases with matching observed import
execution evidence are eligible. General UK/US unpaved avoidance, physical road
condition/coverage and legal completeness remain unverified. Navigation and
production migration remain disabled. No existing graph, VPS or production setting
is changed.

## Preparation and association evidence

`surface_routing.prepare_observed_import` validates bounded operator-selected OSM
XML, creates a fresh temporary graph directory, and observes the checksum-pinned
GH11.1 JAR import under fixed car/flexible configuration. It records source,
configuration, engine, builder-code, import-log and resulting graph hashes. Import
failure, input changes or invalid source refuse. No download, PBF reader or
existing-graph import fallback is provided. The receipt is operator-owned local
execution evidence, not a signed certificate or a client routing capability.

The service only reads the resulting graph. Its pinned native runner exports the
complete base-edge inventory: original edge keys, OSM-way IDs, surface enums and
full geometry. Python independently checks every native edge against the pinned
source way and requires a unique matching source polyline after quantization to
GH's 1e-7-degree coordinate grid and removal of exact collinear intermediate points.
It never infers association from nearest geometry or a supplied way ID alone.
Duplicate/ambiguous source geometries, wrong/missing way IDs, displaced geometry,
repeated/closed source geometry, incomplete inventories and unprovable compressed
geometry refuse. Direction can reverse the source polyline; it cannot change way
identity or justify an unsupported surface context.

This bounded proof supports at most 64 source ways / 4,096 source vertices and
512 graph edges / 4,096 native geometry points. These are fixture validation limits,
not regional partitions or a nationwide capacity claim. Ordinary PBF and general
complex geometry remain outside the implemented adapter.

The import receipt must match the manifest's actual source/config/graph and engine
identities and current builder code. The import log is rechecked during use. These
checks add observed execution lineage to the independent geometry/attribute checks;
a caller-supplied matching hash by itself is not accepted as an attestation.
Nothing accepts a receipt, allowed-way list, edge inventory or custom model from
an HTTP route request.

## Enforcement and publication

The compiler can mark the registered unpaved rule COMPILED only through the
operator case's explicit source-capable bridge context. This is preflight
eligibility; actual routing/validation may still refuse. Source changes also
refuse during preflight. Other cases continue to refuse mandatory unpaved rules.

The native request uses CH/LM-disabled flexible routing. A zero-priority surface
allow-list combines with existing motorway/toll/ferry models. Both original
traversal directions of every non-allowlisted or ambiguous-context source way are
also excluded by exact edge keys. Thus an asphalt enum produced from a source way
with a backward-gravel override cannot slip through the model. The existing
native post-check independently rejects non-paved enums and any traversal whose
source way is not allow-listed, even if the request model were bypassed.

The independent Python validator checks every published candidate, complete
multi-stop path and original directed interval. It matches the actual native
QueryGraph traversal to inventory edges and checks each partial/virtual geometry
as an exact directed subcurve. Unknown or displaced virtual geometry refuses;
no coordinate/heading/GPS evidence is manufactured. All requested visits and
existing car-access/turn-weight checks remain active. Unexpected provider errors
and no compliant preview return refusal, never a weaker route or fallback. A
bounded search refusal does not prove global route absence.

Cache identity and saved references bind registry/receipt, source, graph, model/
runner, compiler and both surface-module versions. Every cache hit reruns source,
receipt, inventory, geometry and candidate validation. A process also retains an
independent digest of its freshly observed native inventory; a coordinated
truncation/relabeling of cached evidence cannot create a different graph proof.
A cold process refuses an unprimed raw cache rather than trusting another process's
self-report; a fresh calculation can establish the proof. Restoration and rerouting
revalidate the same selected mandatory rule. Source/code/log changes refuse before
stale evidence use. These protections do not create a persistent signed certificate.

Responses report MATCHED_EXACT_QUANTIZED_SOURCE_POLYLINE only within this registered
source/graph observation scope. General surface coverage, road condition, legality,
GPS uncertainty, phone behaviour and production readiness remain UNVERIFIED; all
navigation/automatic-selection restrictions remain in force. The standalone
source-validator report still grants no routing capability by itself.

## Regression evidence

Fresh public synthetic fixtures include a gravel primary, a paved track, concrete
and paved alternatives, missing/unknown tags and an asphalt way with a gravel
reverse-direction override. Tests exercise:

- Three, two, one and no compliant alternatives; every returned candidate is checked.
- Complete intermediate visits and forward/reverse virtual endpoints.
- Combined motorway/toll/ferry/surface selections.
- Independent native post-checks with the request model bypassed.
- Incorrect way IDs, duplicate source geometry, changed surface/geometry, missing
  or truncated inventories and a bad final candidate.
- Wrong import/source/graph/builder identity, changed source/log, cold-cache proof,
  cache corruption, selected-rule retention, restoration and fresh rerouting.
- A fresh loopback-only Chromium flow with mandatory unpaved selection, route
  drawing, reference restoration, retained synthetic storage, disabled Start and
  refusal of unsupported CAZ avoidance.

```sh
GH11_PROTOTYPE_JAR=/path/to/pinned/graphhopper-web-11.1.jar \
  .venv/bin/python -m pytest -q tests/test_gh11_isolated_app.py -k source_surface
GH11_PROTOTYPE_JAR=/path/to/pinned/graphhopper-web-11.1.jar \
GH11_BROWSER_ACCEPTANCE=1 .venv/bin/python -m pytest -q tests/test_gh11_isolated_app.py
```

Exact-head local/CI results are recorded on PR #540. No existing device data was
cleared and no physical-phone result is inferred from Chromium. Milestone 3 remains
PARTIAL: registered XML evidence is not general UK/US graph/source coverage. The
next work must address the original remaining general-data/route coverage gates,
not automatically grow standalone index/import diagnostics into new milestones.
A reviewed deployment/rollback proposal and explicit approval remain necessary
before any VPS update.
