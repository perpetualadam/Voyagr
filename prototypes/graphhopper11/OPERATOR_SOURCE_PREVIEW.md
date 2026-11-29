# Operator-owned source import and registered-request acceptance

This is the next integration step from embedded fixtures to operator-provided
local source files. `operator_source_preview.py` accepts a checksum-pinned bounded
OSM XML source, a checksum-pinned registry and a checksum-pinned acceptance plan.
It builds a new separate GH11.1 graph, runs the actual full-request adapter and
native validators, restores successful plans and prepares private review artifacts.
It starts no service and changes no production configuration.

The command accepts the existing bounded operator XML contract: at most 8 MiB,
64 source ways, 4,096 source points/references and 512 imported native edges.
It does not convert PBF, adopt the existing UK graph, accept arbitrary live
journeys or establish extraction completeness. No UK/US dataset has been exercised
by this implementation. Country-scale source/graph association remains open.

## Files and explicit expectations

Use local public acceptance data approved for this isolated experiment, not device
journey history. Record independently reviewed SHA256 values before execution.
All three input files must be regular files; final-component symlinks refuse.
Duplicate JSON keys, non-finite numbers, unsupported schemas and changed inputs
refuse. Hash identity is not a certificate of OSM authenticity or completeness.

The registry uses the existing `cases`, optional nonempty `associations`, and
optional `signal_inventory_case`, `camera_inventory_case` and
`crossing_inventory_case` fields. Every case must opt into source observation through `observe_source: true` or
`no_unpaved: true`,
explicitly bound snapping to at most one metre, and contain registered public
points. Existing supported signal/camera/crossing/source proof requirements apply.
The observation flag is operator-only and does not compile unpaved avoidance.
Internal `_source_*` keys and caller-provided import receipts are forbidden.

The acceptance plan is a JSON list with exactly one entry per registered case:

```json
[
  {
    "case_id": "public_route",
    "request": {
      "start": "0,0",
      "end": "0,0.02",
      "avoid_caz": false,
      "avoid_unpaved": true,
      "avoidance_mode": "mandatory"
    },
    "expected_routes": 1
  }
]
```

The coordinates above illustrate the file schema using synthetic points; they are
not UK acceptance data. Requests use the normal full request/settings normalizer.
For successful cases, every registered exclusion must be explicitly selected as
mandatory. Extra unsupported mandatory selections refuse rather than being dropped.
`expected_routes` is an exact count from one to three, never a request to pad results.

For intentional negative controls, replace `expected_routes` with
`expected_refusal`: `mandatory_policy_unavailable`, `engine_refused` or
`journey_not_registered`. An exact matching refusal is required. Artifact changes,
transport faults and unexpected refusals cannot satisfy that negative control.
An engine refusal does not prove global route impossibility; the report preserves
`route_absence_proven: false`.

## Proposed operator execution — not yet run against real source data

After source files, checksums, registry, plan and isolated resource limits have been
reviewed, run the module from this checkout with these required arguments:

- `--jar`: the checksum-pinned GH11.1 JAR used by the prototype.
- `--source-path` and `--source-sha256`: the approved local bounded XML source.
- `--registry-path` and `--registry-sha256`: the approved registered cases.
- `--plan-path` and `--plan-sha256`: the full requests and expected outcomes.
- `--output`: a new directory under an existing isolated writable parent.

The invocation is `python -m prototypes.graphhopper11.operator_source_preview`
with those arguments. This is a preparation command, not approval to run on VPS2.
Output paths use a deliberately restricted character set for the generated YAML.
An existing output directory or symlink refuses; the command never overwrites or
cleans existing files. The source, registry and plan are rechecked after routing.
The existing bounded import/Java timeout and output limits remain unchanged.

## Artifacts, privacy and readiness

The output directory is mode 0700. `manifest.json`, `acceptance-report.json` and
`ready.json` are mode 0600. The new graph and bound source/import receipt are kept
beneath that private directory. `ready.json` is written last and records hashes of
both manifest and report. Check that marker and its hashes before treating the
bundle as prepared. Partial output without a valid marker is not ready.

On failure, artifacts are retained for inspection with a safe `failure-report.json`
where possible. There is no automatic cleanup or retry through a weaker engine.
Console output contains only status, version identities and negative navigation
permissions. The private acceptance report contains policy/request hashes and
counts, without route coordinates, geometry, instruction text or input paths.
The source, registry, plan and import logs themselves may contain location data;
they stay local and must not be pasted into public logs or PRs.

The report explicitly retains UNVERIFIED source authenticity, coverage, freshness
and real-world behavior. Navigation/automatic selection remain false and production
migration is NO_GO. Readiness means an internally bound preview bundle was prepared;
it grants no deployment or navigation permission.

## Verification and next acceptance

`tests/test_gh11_operator_source_preview.py` exercises local file/hash and output
safety, strict plans, failure redaction, unchanged input files, actual synthetic
imports and CLI execution, full-request restore, explicit signal avoidance,
expected refusals, input changes and interrupted publication.

Run with `GH11_PROTOTYPE_JAR` set to the pinned local JAR. Without it, native cases
explicitly skip. The backend selection and GH11 native CI include this test file.
The next real-data acceptance requires separately approved public local source
files and registered cases. It must record exact identities and results, preserve
GH8, and distinguish this small imported graph from the existing UK country graph.

Fresh bounded imports preserve stored source geometry by disabling GH11.1 import
simplification separately from response simplification. See
[import geometry preservation](IMPORT_GEOMETRY_PRESERVATION.md) for the confirmed
shallow-curve regression, source references and fresh-import requirement. This does
not upgrade existing graphs or establish real-source bypass acceptance.
