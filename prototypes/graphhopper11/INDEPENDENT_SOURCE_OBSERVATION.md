# Source observation independent of optional surface avoidance

The owner ran the read-only probe on VPS2 against the source with SHA256
`20d0e39cb555b457126d47903a084cc9b7b79d49345b601b3c4e1887fda385cf`.
Public OSM way 1146841914 has `highway=primary` and `maxspeed=30 mph`, but no
`surface` tag. Relations 15486512 and 15486513 provide explicit opposite camera
approaches. The checksum was confirmed before and after reading. This is actual
operator-observed source-tag evidence, not route, extraction-coverage or phone proof.

It exposed an implementation coupling: every registered hazard proof previously
required `no_unpaved: true`. The inventory primer itself could not traverse a road
with unknown paving, even when the user had not selected unpaved avoidance. Missing
surface information is not evidence that a road is unpaved or paved.

## Separate operator observation from user policy

An operator registry case can now set `observe_source: true`. This requests the
same complete native source inventory, observed-import receipt, exact quantized
source-way geometry and source/graph/config/runtime/code bindings without selecting
any road exclusion. `no_unpaved: true` continues to imply this source observation,
so existing explicitly paved cases retain their behavior.

Hazard cases and their fixed inventory primers still require observed source proof:
`observe_source: true` or `no_unpaved: true`. Unknown/ambiguous camera, signal or
crossing associations still refuse. Camera direction, paired crossing/signal keys,
all-candidate/leg validation, QueryGraph mapping and negative navigation permissions
remain independently enforced. This flag is operator-only: a normal app request
cannot supply it, install a receipt or provide source-derived keys.

Surface exclusion remains a separate explicit case capability and selected rule.
When enabled, unknown or excluded source surfaces remain blocked in both directions;
the native surface model and independent source paving validation still apply.
Source observation alone cannot compile or satisfy mandatory unpaved avoidance.
A user selecting that unsupported rule still receives refusal before engine work.
No checkbox, policy requirement or raw source tag is silently changed.
Registered cases remain fixed execution profiles: the observation-only profile
supports unpaved-Off, while existing `no_unpaved` profiles keep that restriction.
This does not dynamically rewrite legacy case constraints or implement general
request-to-profile selection. Operator positive acceptance still requires every
registered exclusion to be explicitly selected in its full request.

## Evidence and binding

Native responses must attest the derived observation mode and complete inventory.
Python verifies the mode, inventory, allowed-way observations and retained native
digest on fresh output and cache reuse. Missing, changed or cross-bound evidence
refuses; a failed cached response cannot retry through weaker evidence.

For unpaved avoidance, existing `source_surface_evidence` retains the paving checks.
For observation-only routes, separate `source_geometry_evidence` records exact
source geometry, `surface_exclusion: NOT_SELECTED` and `paving_verification:
UNVERIFIED`. Neither geometry matching nor missing surface tags become paving
certificates. Both forms retain graph/source/import identities and navigation false.

Full requests, saved restoration and fresh reroutes retain the original unpaved
selection and camera rules. Operator source preparation accepts observation-only
cases without forcing unpaved avoidance; its plan still requires every actual
registered exclusion to be explicitly selected for positive acceptance.

## Regression matrix and operational limit

`tests/test_gh11_independent_source_observation.py` uses fresh actual GH11.1 imports
with missing and explicitly gravel surface tags. It checks baseline observation,
camera/crossing/signal/combined rules, opposite camera direction, three alternatives,
strict selected-unpaved refusal, cache corruption, full settings, continuous via/
zero-dwell stops, restoration, rerouting, client flag rejection and real Chromium.
The browser retains synthetic local storage and the previous preview when an
unsupported unpaved selection refuses; Start stays disabled. Operator-file intake
also exercises a missing-surface source with camera avoidance selected.

Run with the checksum-pinned `GH11_PROTOTYPE_JAR`; add
`GH11_BROWSER_ACCEPTANCE=1` for the isolated Chromium scenarios. Native/browser
checks explicitly skip without prerequisites.

The receipt builder and runtime hashes change. Existing prepared snapshots are
not upgraded silently; they require fresh preparation with matching code. No VPS
source, graph, deployment, service or authentication is changed here. The small
XML/complete-inventory limits remain unchanged. An actual real-source import and
acceptance run is still unperformed. General coverage, freshness, legal/physical
behavior, arbitrary journeys, country-graph adoption and production migration
remain unverified or NO_GO; navigation remains disabled.
