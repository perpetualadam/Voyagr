# Dynamic previews on a bounded pinned OSM snapshot

Milestones 3/4 implementation slice. The owner selected pinned OSM camera records,
with unresolved associations causing refusal. This implementation is a trusted
Python adapter for new two-point journeys on an observed small snapshot graph;
an explicit authenticated HTTP factory is provided, without changing the running UK/country viewer.

## Execution contract

`RegionalSnapshotPreview` requires an explicit isolated factory, an actual
`LocalJavaBridge` with the existing observed-import receipt and complete retained
native/source inventory, a longitude/latitude bounding rectangle, and an operator
validity interval. The validity interval is an operator policy declaration checked
on every preflight, calculation and restore, not proof of real-world data freshness.

Every native base edge must be present with contiguous keys and exact source
polyline association under the pinned graph/source/config/import identities. All
native edge and source-way geometry must lie inside the declared rectangle.
A box around request endpoints cannot allow an unverified detour outside it.
The existing full-inventory camera associator evaluates all records in the pinned
snapshot; any unresolved record refuses the entire regional adapter, including
standalone camera nodes with no supported directional relation. Ordinary traffic
signals are not reclassified as cameras. Camera-free/empty-category snapshots
remain unsupported rather than inferring absence from an empty observation list.

Supported requests are car-profile, two distinct endpoints within the rectangle,
with mandatory speed-camera and/or red-light-camera rules. Settings use the existing
application normalizer and policy compiler. Unsupported categories/profiles, visits,
stops, time-sensitive planning and optimization retain their refusal behavior.
Supplemental preferences stay explicitly unverified. Primary routing only is
implemented; there is no promise of multiple alternatives.

After eligibility, the adapter writes a server-generated registry into a new
process-private temporary directory. It creates a fresh native bridge, primes a
fresh complete inventory/camera proof and calculates the requested new points
through the existing complete-request adapter and every candidate validator.
The original registry and native bridge are never modified. There is no shared
route cache or fallback. Temporary request files are removed on success/failure;
a failed query, invalid geometry, expired scope or changed graph/context cannot
publish a partial route. Concurrent requests to one adapter receive the existing
busy refusal instead of racing shared state.

References bind the complete request and regional graph/source/policy identity.
Restore recalculates and validates freshly; a reference is not execution authority.
Changed versions, malformed binding, expiry and requests outside scope refuse.
The exported planning preview is rebuilt after applying regional identities.
Navigation, automatic selection and production migration remain disabled.

`create_regional_app(region, password=...)` adds isolated `/api/prototype/regional/`
context, policy, route and restore endpoints. Context supplies the regional version
triple; policy/route accept exactly that triple plus `app_request`, and restore
accepts the returned reference. Existing Basic authentication, same-origin checks,
no-store/CSP headers and 4KiB request bounds remain in force. The regional decoder
rejects duplicate JSON keys at every nesting level. No endpoint enables or replaces
the trusted region factory. It starts no listener and installs no production route.
The existing registered viewer remains separate; no new browser UI is claimed.

## What the scope actually means

`PINNED_OSM_SNAPSHOT_RECORDS_ONLY` covers records in that exact input file and the
observed graph built from it. It does not prove that a selected extract contains
every OSM database record in a geographic area, every physical camera, correct
legal access or all turn restrictions. The output explicitly leaves physical
coverage and completeness beyond the input UNVERIFIED. No client-supplied complete
flag, declaration envelope, bounding box or hash alone grants this capability.
The optional HTTP boundary bounds bytes and rejects duplicate JSON keys. Its trusted
factory inputs cannot be supplied through requests. No public country service or
new VPS listener is introduced here.

The retained UK country graph lacks this complete small-region observed import
and inventory. Its two selected relation proofs cannot be promoted to regional
coverage, so the running v3 viewer remains registered-only. The new adapter is
verified using separate observed synthetic snapshot imports in both source orders.
This is working authenticated dynamic execution beyond fixed visits within that bounded scope,
not completion of broad Milestone 3 or a real-region rollout.

## Acceptance and next real-data dependency

Native tests calculate multiple endpoint pairs absent from the seed registry,
including the distinct parallel road, check excluded directed keys and retained
instructions/geometry, and freshly restore a bound request. Tests also cover
speed/red-light distinction, unresolved records, full-graph containment, out-of-
scope requests, unsupported policies/visits, expiry at the half-open boundary and
during a query, stale references, context mutation, malformed engine geometry,
engine failure, busy refusal and temporary-file cleanup. In-process Flask HTTP acceptance adds
authentication, cross-origin/duplicate-key/oversize refusal and fresh route/restore.

The next owner-data step requires a new, separately retained bounded OSM extract
with parent-PBF/export provenance, an observed isolated import and complete
native/source inventory within the declared search region. Unknown associations
must remain refusals. Do not adopt or edit the existing country graph, start a
service, or imply fresh physical-camera coverage from the synthetic acceptance.
No VPS import command or new-region deployment is part of this change.

## Separate extract and permitted route bounds

The explicit Python factory also accepts `route_bounds`, `export_receipt` and
`export_receipt_sha256`. With these supplied, `bounds` identifies the original
export selection rectangle; `route_bounds` must be strictly inside it. The receipt
is operator-pinned local evidence from the retained exporter, not a signed
third-party certificate. Its exact digest, original bounds, source hash,
parent hash and completed parent/reference closure are checked. The file is
rechecked for each context verification, and both rectangles and receipt identity
are bound into policy versions and saved references.

Complete source ways and observed base edges may extend outside the selection
rectangle. They are retained and validated; no edge or camera is filtered by
the inner box. Any unresolved camera record still refuses the context.
The original one-box factory behavior remains available when no receipt or
inner box is provided.

Requested endpoints must lie inside the permitted box. After the existing native,
source, exclusion and query-graph checks, every candidate's full geometry must
remain inside it. Query traversal intervals are rebound to that geometry, and
the two snapped endpoint indices must cover its first and last points. One
outside candidate refuses the whole result, including a route which leaves and
re-enters with both endpoints inside. Restore repeats calculation and these
checks. A refusal does not prove there is no possible inside route.

The common bounded crossing/geometry readers now share a 128-way ceiling.
Source nodes, way-node references and observed geometry points remain capped at
4096; native edges remain capped at 512. Other relation/camera and export limits
are unchanged. This is a finite small-region budget, not general country support.

The bounded Ecclesfield source, observed import and native camera association
passed owner checks below. Broader regional coverage remains unverified. No production or navigation authority
is introduced.

### Closed-way edge association

The complete base-edge matcher enumerates every occurrence of both endpoints
in each source way. It accepts only one exact ordered source interval across all
ways, in either direction. A closing endpoint shared by source indices 0 and N
can therefore match the segment ending at N. Multiple exact intervals on the
same way, overlapping way candidates, wrong way identifiers and altered
geometry still refuse.

Owner evidence isolated edge 148 on source way 900717810 among 88 base edges.
Its endpoint occurs at indices 0 and 16; the closing interval starts at 15.
The earlier first-occurrence lookup missed this interval. No other inventory
edge was unmatched in that diagnostic.

Retained import receipts keep their original builder identity. A separate
read-only diagnostic may run the new inventory matcher on a freshly captured
report from that original bridge/context. It must verify the original graph
and source before and after, preserve the original receipt and report the
candidate matcher hash separately. This diagnostic alone does not approve a
new serving context, camera association, routing or navigation.


## Owner VPS acceptance — 6 December 2026

Code 21af96470c2ea8b9ff2e596ecddc721fd1dac410; pinned OSM snapshot scope only.
Source SHA256: 4f17e16f34b5899e8b6364170150112015deff9791dfba9a292713fd54af7567.
Export receipt SHA256: e41cc4dd316fd10d29be9b693437b7afd7edc1a031eac75a5853cb71e269fc00.
Graph version: d91fa04cca0f557a78c9d67f8232aa2fd4048353da73163d778e260b05c51fca.
Inventory identity: 001d2c01446da3e1b099bda5639d065145a8e55e5c9e69ebde6bc7081036f569.

The fresh disposable import/context check passed in 15.414 s:
all 88 base edges matched source geometry. Speed-camera relations 15486512
and 15486513 matched directed keys 93 and 92 respectively, using explicit
relation roles. The new import receipt binds the corrected builder; previous
graphs and receipts were preserved.

Retained artifacts:
- /opt/voyagr-gh11-region-camera-check-7yWJlgV2/outputs/result.json
- /opt/voyagr-gh11-route-restore-check-GO3VoiP1/outputs/result.json

The subsequent retained-graph check passed in 60.124 s. Forward calculation
took 16.552 s, fresh restoration 17.088 s, and reverse calculation 17.301 s.
Each returned one 0.310156 km candidate with zero forbidden traversals.
Restored candidate keys were equivalent. Both camera keys were excluded.
An outside-area request was refused. Source/graph and original validity were
rechecked, with no import, listener or running service replacement.

Selection bounds: [-1.4685, 53.4500, -1.4590, 53.4600].
Permitted route bounds: [-1.4655, 53.4530, -1.4625, 53.4570].
The tested endpoints were [53.4536255, -1.4640162] and
[53.4561249, -1.4640314] in latitude/longitude order.

These are bounded in-container checks on one endpoint pair, not broad regional
journey, phone, TLS, capacity or production acceptance. The recorded context
validity was 1796521046 through (exclusive) 1796524646; this document does not
extend it or establish present freshness. Physical camera coverage and
completeness beyond the pinned input remain unverified. Navigation, automatic
selection and production migration remain disabled.

## Shared camera-marker inventory

Source screening and regional serving now use the same bounded source inventory
from camera_association.source_relations. Unsupported way markers, node-level
enforcement objects and otherwise unsupported camera-marked relations become
UNVERIFIED rows. A valid camera relation elsewhere in the snapshot does not hide
them; the regional factory refuses any unresolved row, including records outside
the inner permitted route rectangle.

Each unsupported source object is counted once even when it carries several
marker tags. The 64-observation limit remains enforced. Ordinary traffic signals
remain separate, and supported relation-role/directed-edge association is unchanged.

This closes the serving-factory marker-enumeration gap identified by the
post-merge audit. Nine regressions reproduced the omission on main before the
fix, including six native factory cases. It does not expand physical coverage,
navigation authority, permitted bounds or source freshness. The owner acceptance
above remains evidence for its original tested revision. Updated runtime code
requires a fresh version-bound manifest and revalidation; old evidence or saved
references must not be silently rebound.
