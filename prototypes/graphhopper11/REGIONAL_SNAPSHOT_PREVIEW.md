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

Real retained source eligibility, complete observed import and native camera
association remain pending owner evidence. No production or navigation authority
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
