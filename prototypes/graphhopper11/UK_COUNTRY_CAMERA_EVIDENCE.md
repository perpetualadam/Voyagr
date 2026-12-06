# Owner-reported UK country-graph camera evidence

Recorded 4 December 2026 from the owner's VPS2 terminal output, with a selected
Pixel 6 browser checkpoint added 5 December 2026. This is a transcript
of selected diagnostics, not independent retrieval or certification of the retained
report files. The operator has not supplied checksums for the complete report files.
No private journey/GPS data or live navigation was used.

## Pinned inputs and code

- Original pilot/traversal runner commit: `8e4adbd8141c02eda22a2c50a6ded3fc5f213e9a`.
- Graph version: `993a1b0c79ec5a2addfa84afc27363cb7f4d618cb64ce0005bfbad7b60e5af7d`.
- Bounded source XML: `fd0276b0223ccbf94b1350edd7123cd457cfc60ebe18f914d02d1eb1dc552a0d`.
- Config: `2195adb2c153e33b3aa14e4d36b01503d1125794c2a7ced5e4fbb1812c8daf75`.
- GH11.1 JAR: `8462f758d9ea49edaded557cec5c687a0a24f004ec371cd4daaeb0534824ea33`.

Source/config/graph/JAR identities were checked by the owner commands. The traversal
summary reports `inputs_revalidated: true`; the pilot checks those inputs before
and after its native scan. This is identity checking, not proof of source freshness,
parent-PBF extraction completeness or historical import lineage.

## Selected association result

The retained graph scan observed 10,879,324 edges. Both relations matched selected
source geometry and native direction on OSM way `1146841914`, with no unmatched
geometry way IDs:

| Relation | Camera device | Directed key |
| --- | --- | --- |
| 15486512 | 314037901 | 5375353 |
| 15486513 | 9210340813 | 5375352 |

The keys are opposite directions and apply only to the recorded graph. The observed
selected inventory digest was
`390f149c9eae4e1f60497eb5132317f3d7525ee2cd6e5833547486258448dcbd`.
The owner-retained pilot report is
`/opt/voyagr-gh11-country-pilot-HxJuyWvs/report.json`.

## Selected traversal result

The separate engine-level run reported `PASS_BOUNDED_COUNTRY_CAMERA_TRAVERSALS`:

| Check | Baseline exercises exclusion | Candidates | Avoidance distance |
| --- | --- | --- | --- |
| Forward primary | true | 1 | 0.310148 km |
| Forward alternatives | true | 1 | 0.310148 km |
| Reverse primary | true | 1 | 0.310148 km |
| Reverse alternatives | true | 1 | 0.310148 km |

All four native cases reported `PASS_AVAILABLE_GRAPH_CHECKS`, with zero forbidden
traversals overall and unchanged input identities. Alternatives returning one route
is valid; no real two/three-candidate outcome or route-absence proof is established.
The owner-retained report is
`/opt/voyagr-gh11-country-traversal-1EcY7yLG/report.json`.

## Remaining permissions and integration

Coverage, freshness, import lineage and application integration remain UNVERIFIED.
Navigation and automatic selection remain disabled; production migration is NO_GO.
The subsequent [registered country bridge](REGISTERED_COUNTRY_CAMERA_BRIDGE.md)
connects this mechanism to the guarded app adapter for registered previews.
The original bridge subsequently passed the owner in-process checks recorded below;
physical-phone/browser acceptance remains unverified.
This evidence does not close broad Milestone 3, the Milestone 4 matrix or later
performance, phone and rollback milestones. No deployment/service change occurred.


## Owner registered app-adapter result at merged commit 87a5f921

The owner reported `PASS_REGISTERED_COUNTRY_APP_ADAPTER` for the same source/config/
graph identities above, using merged code
`87a5f921e105c84878009ec5f6d493ff456553c1`. The retained report is
`/opt/voyagr-gh11-country-app-check-55MbEvC3/retry-import-path-cKJFYjDy/report.json`.

| Check | Owner result |
| --- | --- |
| Guarded HTTP preview | 200; 0.310148 km |
| Fresh saved-reference restoration | PASS; 0.310148 km |
| Unsupported mandatory unpaved rule | 422; zero native work |
| Unregistered origin | 422; zero native work |
| Stale saved graph | `version_changed`; zero native work |

The report counted four Java route batches and two selected-way scans, excluding
the initial construction scan, and reported input identities revalidated. Its policy
version was `b3cdbffde934e6f55c5e9a6f47985d9f4b79211dc4cd5da81bd9ff6a0b0d18bc`;
registry SHA256 was `3c9ab73e926c82b09347f872070551008267139373a4504faeb27d9b59632750`;
acceptor SHA256 was `b293e7afb26c26c83db0e59348032290e378db3f5451e8b1983c0f3ce9142da6`.
These are transcribed report fields, not independently retrieved attestations.

Two earlier wrappers failed during imports. The successful retry supplied
`PYTHONPATH=/app` because `/accept.py` was mounted outside the package directory.
The retry preserved the prior reports and mounted all existing inputs read-only.

Scope: one fixed public journey, in-process Flask guarded handler, no listener or
browser; restoration used a process-local reference retained in the public report,
not device storage. Evidence caching was disabled. Coverage, freshness, import
lineage, general app integration and browser/phone acceptance remain UNVERIFIED.
Navigation and automatic selection remained false; production migration was NO_GO.
The later [country browser factory/checks](COUNTRY_BROWSER_ACCEPTANCE.md) need their
own owner acceptance; this result does not authorize a service deployment.


## Selected Pixel 6 preview and reference restoration — 5 December 2026

Owner-provided terminal output and Chrome screenshots show the updated isolated
country viewer at main commit `c278992078a205998f0f6baeb8b409e616b3557b` working for
`uk_country_forward` on the Pixel 6. The separately staged preflight reported the
same source/config/graph identities above, `viewer_request_budget_ms: 90000`,
`service_started: false`, navigation disabled and production migration NO_GO. The
owner then started the separate `voyagr-gh11-country-browser-v2` container and
reported authenticated readiness passing. This records owner execution, not a
production deployment or independent inspection of that VPS.

Chrome screenshots on the separate loopback origin port 18513 show:

- Complete-request mode enabled with the registered public coordinates and an
  explicit mandatory `speed_cameras` requirement.
- One returned route, displayed as 0.310 km, rendered geometry and instructions
  using Ecclesfield Road and Cowley View Road.
- The status “1 route(s) passed selected fixture checks” with unresolved
  preferences disclosed and navigation unavailable.
- After the owner pressed reference restore, “Restoring and checking…” with the
  restore button disabled, followed by the success status, the same 0.310 km
  rendered route, and the restore button enabled again. Start stayed disabled.

This is owner-observed successful calculation and reference-restoration UI for one
selected country-graph journey. It is not independent instrumentation of the phone's
HTTP/native calls or a timing measurement. Identical route geometry is expected for
an unchanged request and is not by itself proof of fresh native work. The existing
adapter and automated checks enforce the fresh-restore contract; the phone evidence
confirms the observed UI completed. Screenshots are supplied in the conversation,
not retained or checksum-attested as repository artifacts. Credentials are excluded.

The subsequent device save/reload/restore and unsupported-mandatory-rule
checkpoint is recorded below. General camera coverage/freshness/import lineage, arbitrary routes,
GPS, offline use and navigation remain unverified. Broad Milestones 3, 4 and 6 are
not closed, and GH8 production has not been replaced by this preview.


## Selected device persistence and mandatory-rule refusal — 5 December 2026

The owner supplied a screenshot with one device-only saved `uk_country_forward`
entry under local preview owner `guest`, timestamped `2026-12-05T12:17:33.090Z`,
and the successful 0.310 km rendered inspection. The owner explicitly confirmed
the save/reload/fresh-restoration sequence after it was distinguished from what
a screenshot alone can establish. This records that selected owner-reported
sequence, not independent browser instrumentation or an offline/restart benchmark.

Subsequent phone screenshots show the complete request with top-level
`avoid_unpaved: true`, `avoidance_mode: mandatory` and the explicit mandatory
speed-camera requirement unchanged. The status reads “Selected rules could not be
compiled or verified. Current preview retained; see Rule check details.” The prior
0.310 km geometry/instructions remain visible as inspection; saving the modified
request is disabled. It is not presented as a successful newly compliant route.
The screenshot does not expose the exact HTTP status or native-work counters;
those remain separately established by the earlier in-process refusal checks.

The finite selected Pixel 6 checklist is therefore owner-observed complete:
calculation, reference restore, explicit save/reload/fresh restore, and refusal of
the unsupported mandatory rule without replacing the prior inspection. This is
one fixed journey and selected relations, not all of Milestone 6 or general
production acceptance. Navigation remains disabled and production migration NO_GO.

Next work is performance profiling. The earlier 36.664s policy-plus-route sample
is too slow to accept as routine interactive performance. No phase cost or first
optimization is established until measured on the retained country graph; the
90s browser budget is a bounded usability correction, not an engine speedup.


## First retained-country performance profile — 5 December 2026

The owner ran profiler commit `24d65a07eb377eb84a3e80cdfaa3914961e93495` in a separate
network-disabled, read-only-input container with 1 CPU and 2 GiB memory. The retained
report is `/opt/voyagr-gh11-country-profile-k8OpNnwu/profile.json`. The terminal
summary reported `PASS_SELECTED_COUNTRY_PROFILE`; no whole-report checksum was
provided, and this is a transcription rather than independent retrieval.

| Measured phase | Seconds |
| --- | ---: |
| Manifest/factory startup (separate) | 14.974863 |
| Case inventory | 0.885047 |
| Versions | 0.000748 |
| Policy | 3.974648 |
| Route | 35.189118 |
| Policy plus route | 39.163766 |

Exclusive policy-plus-route hotspots: Java route batches 16.041088s, native identity
revalidation 11.994532s and selected-way scan 11.110804s. Other exclusive work was
small. The native reports showed graph loads of 623.108551ms and 604.063725ms, with
case queries of 73.209402ms and 7.742912ms. Native query times alone therefore do
not explain request wall time. The profile does not independently split Java
compilation from process startup or all costs inside the selected-way scan.

Two fresh route batches, one selected-way scan and two independent validations
completed. One 0.310148 km candidate had zero forbidden traversals. Navigation
remained disabled and production migration NO_GO. This single observation is not
representative latency/capacity, and the difference from the earlier 36.664s sample
is not by itself a regression or speedup proof.

The first experiment is explicit reuse of verified compiled runner bytecode, with
fresh JVMs, scans, identity checks and validators retained. It is not yet enabled
on the running viewer or measured on the retained country graph. See
[performance work](COUNTRY_CAMERA_PERFORMANCE.md).

## Retained-country compiled-runner comparison — 5 December 2026

Owner command pinned `522a92b10f64c41e36137edd150d658259571ddb`; retained report:
`/opt/voyagr-gh11-compiled-profile-6eev6k78/profile.json`. The terminal summary
reported `PASS_SOURCE_COMPILED_COMPARISON` and equivalent selected routes. This is
transcribed owner evidence without independent retrieval or a whole-report checksum.

| Metric | Source | Compiled |
| --- | ---: | ---: |
| Manifest/factory startup (seconds) | 17.888796 | 8.608099 |
| Policy (seconds) | 3.871363 | 3.979467 |
| Route (seconds) | 36.413021 | 20.405603 |
| Policy plus route (seconds) | 40.284384 | 24.385070 |
| Exclusive Java batches (seconds) | 17.845965 | 6.406232 |
| Exclusive native identity checks (seconds) | 11.245788 | 11.941993 |
| Exclusive selected-way scan (seconds) | 11.175912 | 6.018907 |

Compilation took 6.176722s and complete artifact preparation 6.278046s, separately
from the compiled factory/request times. Observed request saving was 15.899314s
(about 39%). Each mode ran two fresh route batches, one selected-way scan and two
independent validations, returning one 0.310148 km candidate with zero forbidden
traversals. Navigation stayed disabled; production migration remained NO_GO.
The source-first/compiled-second order and uncontrolled host/cache effects were
explicitly reported. This is one selected observation, not representative latency,
capacity or a guaranteed improvement, and it did not change the running viewer.

Repeated identity checking became the largest compiled-mode hotspot at 11.941993s.
The next explicit experiment is request-local duplicate hashing reduction, retaining
full before/after hashes and drift checks. No country result for that experiment
has been observed yet; see the performance protocol.


## Retained-country request-identity comparison — 5 December 2026

Owner command pinned `a43deaedb3140837406a7c8a4e370e85359395c9`; retained report:
`/opt/voyagr-gh11-identity-profile-PyC8Afxd/profile.json`. The terminal summary
reported `PASS_REQUEST_IDENTITY_COMPARISON`, verified read-only input mounts and
equivalent selected routes. As with prior runs, this is an owner transcript without
independent retrieval or a full-report checksum.

| Metric | Compiled strict | Compiled request-local |
| --- | ---: | ---: |
| Policy (seconds) | 3.907775 | 1.996268 |
| Route (seconds) | 19.728095 | 14.499432 |
| Policy plus route (seconds) | 23.635870 | 16.495700 |
| Full native checks for policy/route | 12 | 4 |
| Request metadata checks | 0 | 20 |
| Exclusive full native hashing (seconds) | 11.415266 | 3.771157 |
| Exclusive Java batches (seconds) | 6.717375 | 6.349887 |
| Exclusive selected-way scan (seconds) | 5.486839 | 5.625176 |

Observed request saving was 7.140170s (about 30%). Compilation took 6.360956s;
complete compiled preparation was 6.590912s, separately from request time. Both
modes retained two fresh route batches, one selected-way scan and two independent
validations, returning the same 0.310148 km candidate with zero forbidden traversals.
Navigation stayed disabled and production migration NO_GO. The comparison explicitly
disclosed order/cache/load bias and does not establish representative latency,
capacity, all mutation threats or an update to the running viewer.

The remaining largest measured phases were Java batches (6.349887s) and the
selected-way scan (5.625176s). The prior `case_query_ms` observations cover final
route cases, not association-control queries or all startup/setup. The next
breakdown adds those controls, native initialization and scan substeps; it does not
yet establish an additional speedup or justify removing any checks.

### Owner phase diagnostic, 89eb9a41

Owner-retained report: `/opt/voyagr-gh11-native-phases-uBCzUnpq/profile.json`.
`PASS_REQUEST_IDENTITY_COMPARISON`, equivalent selected routes, verified read-only
input mounts and complete native phase timings. Strict compiled policy-plus-route
was 23.250450s; request-scoped was 16.969768s (6.280682s observed reduction).
Each returned one 0.310148km candidate, zero forbidden traversals, two fresh route
batches, one selected scan and two independent validations. Scoped full/metadata
check counts remained 4/20. Order/cache/host-load bias was uncontrolled.

Scoped exclusive hotspots: route batches 6.221460s, full identity checks
4.099956s, scan process 4.061429s, scan graph hashing 1.764543s. Final route
queries were 9.055083ms and 9.664178ms. Association controls together consumed
roughly 0.49s including their surrounding setup across the two batches; they
were not the main cost. Repeated configuration, initialization and graph loading
were substantial. No general camera coverage, freshness, import lineage,
concurrency capacity or navigation acceptance follows from this observation.

### Owner fresh route-pair comparison, 5b7f3627

Retained owner report: `/opt/voyagr-gh11-route-batch-lXjQkS4A/profile.json`.
`PASS_ROUTE_BATCH_COMPARISON`: separate policy-plus-route 16.460154s, batched
13.576301s, observed saving 2.883853s (about 17.5%). Both modes returned the same
one 0.310148km route with zero forbidden traversals. Route batches changed from
two to one; the fresh scan and both independent validations remained. Each mode
retained four full identity checks and twenty metadata checks. Read-only mounts
and detailed native phase timings were verified. Compilation/preparation were
6.533333s/6.824278s; factory startup was separate from these request timings.

The separate mode ran first in this single paired sample. This supports the
optimization for the selected journey but does not establish a stable latency
saving, capacity, broader camera coverage or production readiness. The next
bounded diagnostic alternates first mode across fresh pairs; the running viewer
has not been replaced.

### Owner alternating comparison, 759a3450

Retained report: `/opt/voyagr-gh11-alternating-batch-gY558Wau/profile.json`.
`PASS_ALTERNATING_ROUTE_BATCH_COMPARISON`, four pairs with alternating first
mode, read-only input mounts verified, all selected routes equivalent. Separate
request min/median/max: 14.941596/16.008695/16.535855s. Batched request
min/median/max: 12.395582/12.818835/13.067962s. Paired saving
min/median/max: 2.437953/3.003286/3.949104s; batching was faster in all four pairs.

Every sample returned one 0.310148km candidate with zero forbidden traversals.
Both modes retained a fresh selected scan, two independent validations, four
full identity checks and twenty metadata checks. Route batches were two separate
versus one batched. Compilation/preparation (5.898061/6.130023s) and per-factory
startup were excluded from those request distributions and reported separately.
This strengthens the selected-journey performance evidence, with cache/host-load
bias uncontrolled and representative latency/capacity explicitly unproven. The
next separate optimized preview requires its own phone acceptance; no current
viewer or production service was changed by the diagnostic.

### Optimized v3 owner phone acceptance, fcb27b8a

Owner preflight at `/opt/voyagr-gh11-country-optimized-0JfZNCHI` reported
`PASS_OPTIMIZED_COUNTRY_BROWSER_PREFLIGHT`, 13.120251s policy-plus-route, one
0.310148km candidate and zero forbidden traversals. It retained one route batch,
one selected scan, both independent validations and four full/twenty metadata
identity checks. The owner started the separate v3 viewer and confirmed readiness.

Owner screenshots on Chrome at `127.0.0.1:18514`, 5 December 2026, support this
finite checklist for `uk_country_forward`:

- Calculation completed with one 0.310km route and the expected preview shape.
- Following the instructed save/reload/restore sequence, the route was displayed
  again; the saved entry timestamp shown was `2026-12-05T16:59:28.176...`.
- Complete-request mode was checked, `avoid_unpaved:true` was added, and the
  existing mandatory speed-camera rule remained visible.
- The final message refused the changed rules while retaining the previous route
  and Ecclesfield Road/Cowley View Road instructions for inspection.
- Saving the changed request was visibly disabled. Navigation remained disabled.

The initial generic 422 was followed by successful calculation after enabling
complete-request mode. An intermediate “Settings unavailable” message alone was
not accepted as proof; later screenshots showed the expected rule refusal and
disabled saving. This records owner-observed screenshots and sequence, not a
captured network trace, measured phone latency, restart compatibility or general
camera/legal compliance. Screenshot originals remain in the conversation.
All eight PR checks passed on fcb27b8a when reviewed after this acceptance.
