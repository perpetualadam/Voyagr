# Registered country-graph camera preview bridge

4 December 2026. This isolated bridge connects selected relation proof on an existing
graph to the existing full app-request adapter and guarded handler. It is a separate
mechanism from the small-source import bridge: the 512-edge source inventory limit
is unchanged. Production defaults, listeners and navigation are unchanged.

The [owner-reported UK evidence](UK_COUNTRY_CAMERA_EVIDENCE.md) establishes selected
engine observations/traversals on the retained country graph. The original bridge
at commit `87a5f921` also passed the owner's selected in-process
Flask/restore/refusal acceptance, recorded in that evidence document. Updated UK
browser/phone acceptance remains unperformed.

## Explicit operator construction

`RegisteredCountryCameraBridge(manifest, expected=..., isolated=True).app_bridge()`
returns an actual `RegisteredAppRequestBridge`, which can be installed only through
the existing `install_registered_preview(..., isolated=True, case_id=...)` factory.
Constructing it installs no endpoint or service. No request/header/environment flag
can install it. The expected source/config/graph identities must match the supplied
standard bridge manifest; the checksum-pinned JAR and all existing code/source/
config/registry/graph checks remain in force.

The registry has exactly `cases`, `associations` and `country_camera_relations`.
The last field maps association names to explicit source relation IDs. Up to four
source associations and four fixed two-point public cases are supported. Every
case lists all those association names as `blocked_associations`, with a one-metre
snap bound and explicit boolean `alternatives`. Associations contain only `id`,
`points`, one `expected_osm_way_ids` entry and `max_snap_distance_m: 1`.
Extra flags, duplicate JSON keys, malformed visits and partial exclusion lists refuse.
The operator must retain and review the registry; client-selected coordinates,
relation lists, edge keys and custom models cannot alter it.

At construction, a selected-way scan checks every registered relation is an explicit
matched speed-camera relation on the declared source way. Source observations that
are not selected remain visible in the proof; selection is not complete coverage.
This initial adapter supports selected speed-camera relations only. Red-light,
other-camera, surface, toll and other mandatory categories remain unavailable here.
The request must explicitly retain speed-camera avoidance as mandatory; disabling
it does not silently receive a differently constrained route.

## Fresh engine execution and shared result validation

Every calculation checks the exact registered request, all supplied settings and
current graph/source/policy versions through the existing adapter. Unsupported
mandatory rules refuse before route execution. Private/raw evidence caches are
not enabled, including on repeated requests, reroutes and saved restoration.

A fresh selected-way scan must reproduce the initial proof and bindings. Each
native association trajectory must also reproduce the scan's directed keys; a
native response cannot relabel a different road or direction as the camera proof.
The bridge runs an unblocked primary baseline for the same endpoints and requires
it to exercise a selected exclusion. A baseline already avoiding the camera does
not establish an exclusion test. It then runs the requested primary/alternative
calculation with the registered association keys blocked.

The existing `LocalJavaBridge.validate` independently checks the complete native
result: every candidate, original/virtual request-graph intervals, connected traces,
forbidden keys, geometry, instructions, metrics and registered visit bounds. Its
structural call uses an empty category policy because the raw mechanism is the
existing directed-association exclusion; the country bridge separately compiles
and preserves the complete selected policy before execution and rebinds it to the
validated result. No original route or empty-policy preview is published on failure.
The existing app adapter builds the final full-request identity and saved reference.

The country policy version adds the country adapter/scan/association code, relation
selection and expected input identities to the original manifest policy version.
Saved references therefore cannot alias the small-import bridge or another selected
relation registry. Changes to registry/proof/runtime refuse; stale saved identities
refuse before execution. Restores recalculate rather than trusting saved geometry.

## Scope and operational limits

Successful previews explicitly retain camera coverage/freshness/import lineage as
UNVERIFIED. Selected policy compilation means registered preview eligibility, never
SATISFIED general camera avoidance. Every app assessment keeps enabled requirements
UNVERIFIED. Navigation, automatic selection and production migration stay disabled.
General journeys, stops/vias, private avoid points, optimization and unsupported
profiles remain refused by the registered app contract. No fallback engine runs.

This conservative bridge repeatedly hashes the graph and refreshes selected native
proof. It also runs separate baseline/excluded Java queries; it has no country-scale
latency/concurrency acceptance or service capacity claim. The owner accepted one
selected in-process run at `87a5f921`. A browser/socket service is separate from
that result; the new factory and tests activate no owner service automatically.
Later performance/phone/rollback milestones remain open.

The normal legacy `avoid_cameras` switch can select speed, red-light and other
camera categories together. This bridge must refuse that combined mandatory policy;
it cannot silently narrow it to speed cameras. Only a complete request explicitly
selecting the supported speed-camera category, with unsupported categories disabled
or unresolved as preferences, is eligible for this isolated preview.
