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
