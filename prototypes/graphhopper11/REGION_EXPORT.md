# Observed bounded OSM region export

Operator-only source stage for the pinned-record regional preview. It accepts an
existing local parent OSM/PBF with an expected SHA256, not a URL or request body.
It writes a new mode-0700 directory and does not import a graph, start a listener,
change a service or grant routing authority. The parent and tool are read only.
The owner VPS artifact selects a fixed public Ecclesfield box around the existing
test journey; it does not use private GPS or silently expand that box.

## Retained parentage and closure

The exporter hashes the regular parent before work, before each fixed Osmium
command and after completion, checking inode/size/mtime/ctime as well. Final-
component symlinks/nonregular files refuse. Tool bytes and observer code are
similarly checked; version output, code identities, timings and stdout/stderr
hashes enter `export.json`. These are operator-observed provenance, not a signed
issuer attestation or a seal on every shared library/kernel component.

1. Run `osmium extract --strategy=simple` for a one-pass initial selection.
   This intermediate is not reference-complete and cannot be used as a snapshot.
2. Retain all extracted nodes, highway/railway ways, enforcement/restriction
   contexts and unsupported camera markers. Unrelated building ways and ordinary
   route/multipolygon relations are not interpreted as car hazards.
3. Query the pinned parent for direct parents of all retained objects and visited
   relation ancestors. Track otherwise ignored relation ancestors by bounded IDs,
   so an unsupported enforcement parent cannot hide behind a route relation. Retain
   enforcement/restriction relations, including unsupported layouts.
4. Retrieve relation definitions, including nested members, then way and node
   definitions through separate nonrecursive `getid` calls. Keep full tags, require
   agreement for existing objects, and verify every reference is present. Repeat
   the parent fixed point at most three rounds. Newly referenced objects retain
   their tags/members outside the box. Nothing is clipped or invented. Each object
   is fetched from the parent at least once; checked definitions may be reused
   only within this export while parent/tool checks remain in force.

A missing reference, changed parent/tool/observer, budget overrun or nonconvergent
closure refuses and retains `failure.json`, not a success receipt. Commands have
separate bounded stdout/stderr, process-group cleanup, 120-second wall/CPU limits
and a 2GiB child address-space cap; the overall command budget is 600 seconds.
The source/output cap is 2MiB, retained objects 8,192, requested spans at most
0.05 degrees each. These are explicit operator-test limits, not country capacity
claims. Raw bounded diagnostics stay in private `.stderr` files; CLI failure
output does not disclose source paths or raw logs. CLI progress uses stderr and
its structured final result uses stdout.

## Source readiness is a separate result

`RETAINED_REGION_EXPORT` means export provenance/closure was observed. It always
reports `routing_allowed:false`, `native_association_verified:false`,
`graph_import_performed:false` and production `NO_GO`.

The source assessment uses the existing bounded XML/source geometry and explicit
camera-relation parser and records their code hashes. Standalone or otherwise
unresolved camera records, unsupported way-level markers, absent camera categories,
source-parser/geometry budgets and incompatible native way IDs remain blocked.
Ordinary signal nodes are not counted as cameras. No unresolved record is removed
merely to make the assessment pass.

Complete ways or relation closure can introduce geometry outside the requested
box. The exporter records that as blocked; it does not inflate the claimed region
or assume that a box around endpoints covers the searched graph. A subsequent
import would still need the regional adapter's independent complete native/source
inventory and graph-containment checks. Source-only success is not graph or turn/
legal/freshness/physical-camera proof, and an extract is not a guarantee that every
OSM database or physical hazard relevant to a geographic area was captured.

The retained `source.osm` is read-only after successful export. Do not change it
and reuse its receipt. Real-region adoption requires a separately observed import
bound to that child digest and the parent/export receipt; the existing country
graph cannot substitute its two selected camera proofs. No import command or
service deployment is included in this change.

## Verification and use

Tests use real synthetic PBFs through Osmium 1.18.0, including off-box referenced
camera devices, unresolved standalone records and way escape. Process/contract
checks cover timeout/output bounds, input/child changes, duplicate objects/tags,
nonconvergent closure, missing references and failure redaction. A dedicated CI
job installs Osmium and runs these fixtures without any map download.

The owner command needs the already-installed `osmium` and standard Python only.
It hashes the pinned UK parent, runs the bounded export in a new directory and
prints the source assessment. Send that result before considering any import.
A BLOCKED assessment is retained evidence of a specific dependency, not a request
to weaken the regional gate or start another unrelated topology investigation.

## Empty-stderr failure diagnostics

The owner's first UK attempt at `/opt/voyagr-gh11-region-source-PV8uyjvr` failed
during extraction with `osmium_failed_or_resource_limit`; stderr was empty. That
attempt did not retain the return code, so it establishes neither OOM nor a tool
bug. No graph import or source assessment occurred.

Each subprocess now retains `last-process.json` even when stderr is empty, with
PID, wall timestamps/duration, observed/final return code, terminating signal,
controller timeout/output/start failure reason, cleanup action and output sizes.
CPU deltas and cumulative child max RSS are recorded with their units/scope; max
RSS is not misreported as a per-command peak. The sanitized diagnostic is also
included in the failure receipt and CLI result. Signal termination alone never
sets `oom_verified` true; kernel evidence would be needed to establish OOM.

The retry keeps the 2GiB address-space, CPU, time, output, region and closure limits.
Core dumps are disabled to prevent an additional unbounded diagnostic artifact.
It creates a new private export directory and leaves the first attempt intact.

## CPU-budget observation and bounded retry

The diagnostic attempt at `/opt/voyagr-gh11-region-diagnostic-pcictvpE` observed
SIGKILL before controller cleanup, no stderr/output, 114.288231s user plus
6.453555s system CPU (120.741786s total), and only 18.118360s elapsed. This is
strongly consistent with the 120-second hard CPU limit being consumed by multiple
threads/cores. It is not kernel-confirmed OOM; RSS is cumulative and does not
measure the address-space cap. Source extraction/assessment still did not finish.

The child now inherits a verified single CPU selected from the parent's allowed
affinity set, while the parent affinity stays unchanged. Its clean environment
fixes documented `OSMIUM_POOL_THREADS=1`. Missing affinity support refuses before
launch; there is no unrestricted fallback. Diagnostics record the selected CPU
and verification at exec. The exporter is Linux-only for this bounded mode.

Initial spatial selection now uses Osmium's one-pass `simple` strategy instead
of completing ways in an initial two-pass command. Existing full-tag getid/reference
completion and parent/ancestry fixed-point checks remain mandatory before a retained
snapshot is accepted. Real PBF fixtures compare completed source bytes with the
old strategy, including off-box geometry and nested unsupported enforcement.
No missing reference, camera record or boundary escape is waived. Relation ancestry
IDs have the existing object-count bound and enter the retained provenance.

Address space (2GiB), CPU/wall time (120s per command), overall command budget,
output/object/closure bounds and the geographic box are unchanged. This controls
CPU concurrency and splits redundant scanning work; it does not demonstrate that
the full UK input will fit those budgets. A new private retry is required. No
existing graph, viewer, package or service is changed.

Osmium runtime configuration: https://osmcode.org/libosmium/manual.html#run-time-configuration
Extraction strategies: https://docs.osmcode.org/osmium/latest/osmium-extract.html

## Split reference completion after the UK getid timeout

The one-CPU owner attempt at `/opt/voyagr-gh11-region-onecpu-GjLxtiyw` passed
extraction and parent lookup, then its recursive getid hit the controller timeout
at 120.032483s (120.000076s combined CPU). The controller sent SIGKILL; no matching
process remained when the owner checked. This is an incomplete source, not an
import-ready artifact or evidence of OOM. The SSH drop did not determine the result.

The replacement performs bounded single-type, nonrecursive lookups: relations
until nested references are present, then ways, then nodes. Every requested
object must be returned exactly, with matching full definitions. Missing or extra
objects and changed definitions refuse. Cycles terminate through already-known
IDs. The existing 8,192-object/2MiB limits still apply; an additional 12-pass cap
bounds reference work across the whole export. The outer three-round/600-second
budget, per-command 120-second CPU/wall caps, one CPU/pool worker and 2GiB limit
are unchanged. No recursive command is hidden inside one oversized timeout.

A private per-export definition cache avoids fetching the same verified object
again in later parent rounds. It cannot be loaded from files or prior attempts
and is discarded on exit. Parent bytes/metadata and tool/observer are still checked
before every external command and at completion. Progress and diagnostics identify
the reference type. Final closure and source readiness checks are unchanged.

OSM XML formatting differs across type-specific tool calls. Export serialization
therefore removes formatting whitespace and sorts attributes, preserving every
attribute value and ordered child/member/node list. Non-whitespace object text
is refused. Real PBF tests compare completed snapshot bytes with recursive getid
under this shared serialization, rather than relaxing the equality assertion.

The pinned retry is one bounded background job under nohup, with stdin closed,
retained progress/result files, a job PID and an exit-status marker. It survives
an SSH disconnect, has no restart loop and starts no service/listener. An existing
export stops a second launch. Run it once and use the printed file paths after
reconnecting. Earlier failed directories and all graphs/previews remain untouched.
UK-scale success remains pending; splitting commands does not guarantee that the
source fits the unchanged overall budget or passes source assessment.

### Closed source ways

The retained VPS source `5cf187410a9da4b68f1076945a0866cc51486cff676a438f88d0103de94e46f3`
contains closed service way 900717810. Membership and source geometry readers accept
one terminal repeat of the first node/point with at least three distinct vertices.
Other repeated references/points and degenerate loops still refuse. Ordered geometry
is preserved; ambiguous downstream interval associations still refuse.

Reassessment reads this retained file with its exact checksum and original bounds;
it does not repeat extraction, expand bounds, import a graph or activate routing.
Nine ways were observed outside the original box, so closure support alone does not
establish an eligible regional source.

### Two-boundary retained-source reassessment

`screen(path, selection_bounds, route_bounds=inner,
export_receipt=receipt_path, export_receipt_sha256=pinned_digest)` can reassess a
retained export without extraction or import. The original source and export
receipt must match. Complete ways can extend beyond the original selection;
the report preserves the false geometry-containment observation rather than
relabeling it. All camera records are still assessed, including outside records.
`PASS_SOURCE_ONLY` under this contract means eligible for separately reviewed
observed-import preparation, not native camera association or routing authority.
