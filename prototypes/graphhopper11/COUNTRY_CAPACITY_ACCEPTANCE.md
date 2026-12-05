# Selected country preview: next capacity check

The optimized v3 selected phone checklist is complete and all eight checks passed
on fcb27b8a. Stop extending its finite acceptance list. The next work belongs to
original Milestone 5: quantify the current one-worker preview's response times
when two clients overlap, before considering any worker/concurrency changes.

The prepared owner probe performs four sequential policy/route pairs and one
pair of simultaneous clients against the existing private v3 Unix socket. It
uses only the same registered public request, new HTTP connections, bounded
response sizes and the viewer's 90-second budget. It reads the private password
inside the container and never prints it. It changes no graph, configuration,
listener, worker count or production service. Keep phone activity idle during
this short run; preview requests may queue behind the probe.

Require successful policy and route responses, disabled navigation, matching
source/graph/policy versions and equivalent selected candidate traces, geometry,
instructions and metrics across all six successful flows. Record each timing,
sequential minimum/median/maximum and simultaneous group/individual durations.
Any refusal, timeout, changed version or candidate mismatch is a failed bounded
observation, not a sample to discard. There is no retry or route fallback.

This measures an in-container Unix HTTP handler with the current single sync
worker, not phone/SSH/network latency or production capacity. Queueing is expected
with one worker; do not interpret the pair as parallel native execution or infer
a p95 from six observations. No worker-count change is included. Depending on the
result, document the bounded queue/busy behavior and a concrete concurrency
limitation; do not automatically begin another serial micro-optimization.

## Owner result — 5 December 2026

Owner terminal output reported `PASS_BOUNDED_TWO_CLIENT_OBSERVATION` against the
existing v3 container. Four sequential policy-plus-route flows took 13.692679,
12.486254, 13.883005 and 12.766949 seconds: minimum 12.486254, median 13.229814,
maximum 13.883005 seconds. The simultaneous flows took 26.059691 and 15.588668
seconds; their group completed in 26.063578 seconds. All completed within the
90-second flow budget, with no reported refusal or timeout.

All six returned the same one 0.310148km route, zero forbidden traversals and
candidate identity `7370f24523295ba1a9df3204d9b72555f1ac0894f042702245a6d38f128cf343`.
The probe checked successful responses, stable versions and matching selected
trace/geometry/instructions/metrics; navigation remained disabled. Evidence is
the owner terminal transcript in the conversation, not a retained profile file.
The probe did not instrument internal validation execution counts.

**PASS within this bounded scope:** two overlapping clients completed the selected
journey. The slower flow was about twice the sequential median, consistent with
queueing behind the existing single sync worker; queue residence was not measured
separately. Do not infer parallel native processing, sustained throughput, p95,
CPU/RSS headroom, other-service health, arbitrary-journey behavior or production
capacity. No worker or service change follows from this result.

The selected observation is complete. Remaining Milestone 5 work requires agreed
service targets and workloads plus resource/service-health evidence, rather than
more micro-optimization of this one route. The broader functional gaps are reviewed
in [MIGRATION_GAP_REVIEW.md](MIGRATION_GAP_REVIEW.md).
