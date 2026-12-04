# Owner-reported UK country-graph camera evidence

Recorded 4 December 2026 from the owner's VPS2 terminal output. This is a transcript
of selected diagnostics, not independent retrieval or certification of the retained
report files. The operator has not supplied a checksum for either complete report.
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
connects this mechanism to the guarded app adapter in isolated regression only.
It has not been exercised on the owner's country graph or physical phone.
This evidence does not close broad Milestone 3, the Milestone 4 matrix or later
performance, phone and rollback milestones. No deployment/service change occurred.
