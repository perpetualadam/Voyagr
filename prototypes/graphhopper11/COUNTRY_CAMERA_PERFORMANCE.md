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
selected-way scan. Engine-reported queries totalled about 81ms and graph loads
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
