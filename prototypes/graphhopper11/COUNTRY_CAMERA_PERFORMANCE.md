# Registered country-camera preview performance

The selected Pixel 6 checklist is complete in the
[owner evidence](UK_COUNTRY_CAMERA_EVIDENCE.md). The measured policy-plus-route
sample remains 36.664 seconds: policy 3.491s, route 33.172s. The isolated country
viewer's bounded 90s timeout lets that sample finish, but does not improve latency.
Performance/capacity acceptance and production migration remain open.

## First measurement

`python -m prototypes.graphhopper11.country_camera_profile` runs one complete
registered request using the existing authenticated factory and Flask test client.
It starts no listener, imports no graph and uses no evidence cache. Operator paths
and expected source/config/graph identities are required CLI arguments. A separate
process and read-only Docker mounts are the intended country execution boundary.
There is no production route or environment flag enabling profiling.

Factory/manifest construction is timed separately. After construction the profiler
wraps instance methods, forwards their original arguments and returns the exact
original results. It restores those methods even on failure. It records:

- Case inventory, version lookup, policy preflight and route wall times.
- Calls and inclusive/exclusive wall time for native identity revalidation,
  country verification/policy/binding, selected-way scanning, Java route batches,
  and independent result validation. Nested inclusive times must not be added.
- Graph-load and query times reported by each native route batch, separately
  labelled as engine observations. They do not replace independent wall timings.
- The final input revalidation phase, profiler/config/registry identity, selected
  candidate distances, zero forbidden traversals and disabled permissions.

Success requires the ordinary full-request handler/validators to return HTTP 200,
non-navigable preview evidence and zero forbidden traversals, with exactly two
fresh Java route batches, one selected-way scan and two independent validations.
Initial factory inventory priming is excluded from those request counters. A scan
span includes that scan's own identity checks and native startup; it is not a pure
edge-iteration timer. Route-batch wall time includes process startup/compilation,
graph loading, execution and transport; the smaller engine query time alone is
not user latency. Individual JVM startup/compilation costs are not independently
isolated by this first profiler.

## Deciding the first optimization

Do not remove validations, stop rechecking inputs or add evidence caching to make
this measurement faster. After the retained UK run:

- If repeated native identity revalidation dominates exclusive time, evaluate a
  request-scoped verified snapshot with explicit before/after mutation rejection.
  This is a proposed design, not an implemented or accepted weakening of checks.
- If Java batches dominate while engine query time is small, investigate avoiding
  repeated process/graph startup while preserving request isolation and fresh
  validation. A persistent worker requires separate lifecycle/fault acceptance.
- If selected-way scanning dominates, profile its inventory traversal and identity
  substeps before changing selected-camera association production.
- If query/independent-validation work dominates, investigate that measured phase
  instead. Do not change alternative-route filters or relax mandatory avoidance.

These are mutually evidence-dependent choices, not new serial milestones. The
first deliverable is attribution, not a promised latency improvement. One sample
under a 1-CPU/2-GiB diagnostic budget is not p95, concurrency, capacity or a target
for production hardware. Host caches/load and profiler overhead can affect times.

## Validation and boundaries

Accounting tests cover nested inclusive/exclusive time, original arguments/result
identity, method restoration on success/failure and safe CLI refusal output. Native
tests run the real registered handler on small synthetic graphs in both source
orders and assert the fresh-work counts and original methods afterward. They do
not establish retained-country performance. The first owner country profile is now transcribed in the owner evidence; the
compiled comparison below remains pending on that graph. No VPS service is changed
by this PR.
Coverage/freshness/import lineage remain UNVERIFIED, navigation/automatic selection
remain false and production migration remains NO_GO.


## Verified compiled-runner experiment

The owner's first profile measured 39.163766s policy-plus-route time, dominated by
16.041088s in Java batches, 11.994532s in identity checks and 11.110804s in the
selected-way scan. Engine-reported final-case queries totalled about 81ms and graph loads
about 1.227s. This identifies Java launch overhead as the first experiment without
claiming which unmeasured part is compilation.

`--compare-compiled-runner` runs the normal source-launch profile, then creates a
`CompiledRunner` in a process-private temporary directory and runs an equivalent
profile. Compilation uses the runtime's `jdk.compiler` module (no external javac
installation), `-proc:none`, a 512MiB compiler heap, one active processor, a 120s
budget and Java 17 source/bytecode targets. Native regression uses Java 17 in CI;
local Java 21 measurements are not VPS Java 17 results. Compilation time is reported
separately from factory and request time. Full compiled-artifact preparation time
(including compilation and identity checks) is also reported, so cold setup cost
is not hidden by the warm request comparison.

The class inventory is sealed to exact filenames, sizes and SHA256 values, with
Java 17 headers, count/byte budgets, private parent directory and read-only class
files. Every launch checks the source/JAR/runtime executable/helper identity and
class inventory; every completed native process rechecks the bytecode. Missing,
changed, extra or symlinked classes refuse without source fallback. Context exit
removes the temporary compiled artifacts, including on failures. These hashes bind
the locally compiled artifacts; they are not a claim of reproducible builds across
JDK versions or a signed compiler/toolchain attestation.

The normal factory remains source-launch by default. Compiled reuse requires an
explicit trusted `country_compiled_runner` object together with the already-required
isolated country inputs. No HTTP request, header or environment flag enables it.
Compiled identity enters that country's policy binding. Default app transport,
private evidence-cache behavior, graph/source revalidation and mandatory exclusions
are unchanged. Each mode still executes two fresh route JVMs and one fresh scan;
no loaded graph or route evidence is reused.

Comparison success requires identical selected directed traces, geometry, waypoint
indices, instructions, distances and durations, matching graph/source identities,
zero forbidden traversals and matching fresh-work counts. Different policy bindings
are expected because the compiled artifact is explicitly bound. The source run is
first and there is one repetition per mode, so cache/order/host-load bias is disclosed;
negative or zero time savings can still be an equivalent comparison. No speedup is
asserted by tests. This experiment is not an automatic server update or an accepted
country-scale improvement. Identity-check and scan optimizations remain separate,
evidence-dependent work after this comparison.

## Request-local identity-check experiment

The owner comparison returned equivalent selected routes in 40.284384s for source
launch and 24.385070s for compiled launch, with 6.278046s compiled preparation
separately. The remaining largest hotspot was repeated identity checking at
11.941993s. See the owner evidence for full timings and limits.

`--compare-request-identity` compares compiled strict hashing with compiled
request-scoped hashing, using the same private compiled artifact and fresh apps.
It is mutually exclusive with `--compare-compiled-runner`. The CLI requires
read-only mounts for input files, every graph entry and relevant runtime-code
files; it refuses writable inputs before profiling. The published Docker command
also disables networking, drops capabilities and leaves only ephemeral scratch
writable. Direct trusted factory callers must supply the same read-only-input
contract; mutable synthetic fixtures exist to inject and test failures.

The factory requires an explicit boolean `country_request_identity_scope=True`,
the explicit isolated-country inputs and a verified compiled runner. It is off by
default, unavailable through HTTP/header/environment settings, POSIX-only, and
bound into the country policy identity. The scope is owned by the current thread
and Flask request, held in a per-bridge ContextVar, and reset on success or failure.
A copied context cannot borrow it from another thread/request. There is no reuse
between the policy and route HTTP requests, between clients or across later calls.

Each complete POST fully hashes/validates inputs before work and again before a
response can be serialized. Nested verifications check the same paths, graph tree
entries, inode/device, mode, size, mtime, ctime and link count plus mutable manifest
and transport ownership. Symlinks/special files and over-budget inventories refuse.
Atime is excluded because reads may update it. Metadata includes ctime and directory
entries to detect byte/mtime restoration and transient additions. Compiled bytecode
continues to receive its separate normal hash checks. In-memory country/policy
checks, scans, baseline/excluded JVM calls and independent route validators remain.
The final full check is attempted even on error or a prior metadata-drift refusal;
results are returned only after the scope exits successfully.

Metadata is not a content proof or a cryptographic mutation journal. Full hashes
remain authoritative at the boundaries, and this experiment is not accepted for
mutable production input sets or as a guarantee against a privileged host that can
forge its filesystem observations. It does not remove the scan's own before/after
identity checks. The diagnostic reports native full-hash and metadata-check counts
separately; a successful scoped policy-plus-route pair requires exactly four full
native checks (two for each POST), still with two fresh route batches, one fresh
selected-way scan and two independent validations. Inventory GET and final profile
revalidation remain outside those request counts and still verify fully.

The comparison checks the same selected request, graph/source/config/registry,
traces, geometry, waypoints, instructions, metrics and exclusions. Source order,
cache/load bias and single repetitions are disclosed as before; no speedup is
asserted by tests. The local tests include mutation at response boundaries and
changed-then-restored content: no successful route response escapes. Native
fixtures test real JVMs/validators with writable fault-injection files; the CLI's
actual read-only guard is checked separately. Retained-country latency for this
mode remains pending the owner comparison. No running service is updated.


## Remaining Java/scan breakdown

The [owner request-identity comparison](UK_COUNTRY_CAMERA_EVIDENCE.md#retained-country-request-identity-comparison--5-december-2026)
returned equivalent selected routes in 23.635870s strict and 16.495700s scoped,
with full native checks reducing from 12 to four and 20 intermediate metadata
checks. This is one read-only comparison, not a performance/capacity gate pass.
Remaining measured Java/scan totals do not identify a pure startup or loop cost.

The same one-shot comparison now adds diagnostic wall spans for the pilot's graph
hashing, artifact hashing, native subprocess and source matching. The profiler
wraps only the pilot module's helper aliases inside its separate single-process
scope and restores them afterward; all original arguments, outputs and validators
are retained. No hash/scan/query is removed, batched or cached by this change.

The Java runner additionally reports config/fixture parsing, GraphHopper
construction/init, graph load, anchor setup, association controls, route-case work,
selected inventory traversal and main-entry-to-report timings. Final-case and
association `query_ms` values are listed separately. The selected inventory's
existing data schema is unchanged, and these timings do not enter the pilot's
association-proof identity. Existing audits and routing permissions are unchanged.

`outside_main_to_report_s` is transport-wrapper wall time minus native main-entry
through report assembly. It includes work outside those boundaries: Python
transport/compiled-artifact checks, JVM bootstrap/class loading before main,
serialization, shutdown and close. It is **not** an isolated JVM-startup timer.
Native phase times are observations, not acceptance authority or additive to parent
wall spans. Missing/malformed diagnostic fields are omitted/marked unavailable;
they do not substitute for native routing validation. Profile summaries state
whether the detailed timings were available.

The next owner run uses the same compiled-strict/scoped comparison with this finer
breakdown. If association/setup dominates, evaluate amortizing duplicate setup
while retaining separate baseline/excluded requests and validators. If scan hashing
dominates, evaluate sharing the already-verified request boundary under the same
read-only contract rather than skipping the inventory traversal. If traversal or
other costs dominate, target that measured component. No such further optimization
or country speedup has been implemented or accepted by these timing additions.

## Fresh route-pair batch experiment

The owner phase diagnostic measured 16.969768s scoped policy-plus-route, including
6.221460s in two route batches. The first bounded experiment shares configuration,
GraphHopper initialization/loading and association controls between the baseline
and excluded queries in one fresh process. The selected-way scan remains separate
and fresh with its original before/after hashes and source matching. There is no
persistent worker, graph/result cache, shared setup between HTTP requests or
service change.

Enable only via trusted `country_batch_routes=True` together with the compiled
runner and request identity scope in the explicit isolated-country factory.
Defaults stay off; no HTTP/header/environment setting enables batching. The mode
is bound into policy/context identity. Both ordered case results must be present;
each is passed with the unchanged envelope and association evidence through the
existing independent validator. The baseline must exercise the excluded keys.
Both validators must succeed before any route response can be returned. Failure
has no fallback to the old transport or partial candidate acceptance.

The one-shot CLI `--compare-route-batch` compares compiled request-scoped separate
and batched modes under verified read-only input mounts. Expected work changes
from two to one route process, while retaining one scan and two independent
validations. Equivalence requires the same request, graph/source/config/registry,
directed trace, geometry, instructions, waypoint indices, distances, durations
and zero forbidden traversals. Compilation and factory startup remain separate.
This is one paired sample in fixed order; it makes no latency or capacity claim
until the owner runs it. The current running viewer remains unchanged.

### Repeated alternating comparison

The owner measured 16.460154s separate versus 13.576301s batched in the first
paired VPS sample, with equivalent selected routes and unchanged scan/validation
and identity-check counts. Record it as a single observation, not a guaranteed
saving.

Use `--compare-route-batch --route-batch-repetitions 4` for four fresh pairs.
The repetition limit accepts only 2, 4 or 6 pairs, and only with that comparison
mode. Each pair alternates which mode runs first. Every sample creates a fresh
factory, performs its own policy and route POSTs, scan, route queries and both
validators, and must match the other mode and the initial pair's request/route
and input identities. Any refusal, malformed timing or evidence drift refuses
the entire aggregate; no failed sample is silently dropped or retried.

The output retains all per-sample details, startup timings and ordered paired
savings, and reports each mode's request minimum/median/maximum plus the paired
saving distribution and count of faster batched pairs. Compilation is shared
once; graph/process/results are not retained between samples. The default pinned
script runs eight sequential profiles, typically several minutes on the VPS.
Keep other preview activity idle during the run to reduce interference.

Alternating order balances first-mode placement. It does not flush OS caches,
control host load, test concurrent requests, or establish representative app
latency. Factory startup is excluded from the request distribution and retained
separately. All existing navigation and production gates remain closed.

### Separate optimized viewer acceptance

The four owner pairs at 759a3450 all favored batching: request medians were
16.008695s separate and 12.818835s batched, paired median saving 3.003286s.
Retain this as selected-journey evidence with uncontrolled host/cache variation.

`optimized_country_viewer.open_app` is an explicit worker-lifetime context manager
for a separate preview. It requires read-only retained inputs and runtime files,
constructs a checked compiled runner, and enables request identity scope and fresh
route-pair batching. The runner is closed on factory failure or context exit.
It starts no listener itself and changes neither the default factory nor an
existing viewer. The private wrapper owns that context until worker shutdown.

The pinned staging script copies the existing registered fixture into a new
private directory, generates a new password, and runs one-shot authenticated
factory/route preflight with read-only graph/config/source/registry/code mounts.
Only after preflight succeeds is its separate start script available. That script
uses container `voyagr-gh11-country-browser-v3`, a new Unix socket, network none,
no published ports and the existing resource limits. The current v2 container
and socket are untouched. The start output supplies a separate Termux tunnel on
18514, Chrome URL and password-file location. Use username `prototype` and the
new password; the old preview password belongs to its own instance.

Phone acceptance remains pending: calculate the registered 0.310km route, save
and restore with fresh validation in this new origin, then request unsupported
mandatory unpaved avoidance and confirm refusal plus disabled saving for changed
rules. Navigation stays unavailable. Existing plans in origin 18513 are not
imported. Ephemeral compiled-runner identity changes on worker restart, so saved
references can be refused after restart; this experiment does not establish
persistent production plan compatibility. Factory startup is still separate
from the measured request timings.
