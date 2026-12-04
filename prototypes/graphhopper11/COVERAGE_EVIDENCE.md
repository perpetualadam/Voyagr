# Milestone 4 association and coverage evidence contract

1 December 2026. This is an observation interface, not a country-scale importer
or a source of routing permission. It does not change the settings compiler,
registered request gate, services, navigation or production configuration.

`coverage_evidence.normalize_coverage_evidence` accepts a strict schema-1 Python
object with exactly these fields:

- `graph_version`, `source_version`, `policy_version`: lowercase SHA256 identities.
- `scope_sha256`: digest of an externally retained scope artifact. This module
  neither loads that artifact nor proves geographic containment or completeness.
- `observed_at_epoch`, `valid_until_epoch`: integer UTC Unix seconds defining a
  declared half-open validity interval. These are declarations, not freshness proof.
- `categories`: unique existing compiler categories. Each contains `coverage`
  (`UNVERIFIED`, `INCOMPLETE`, or `DECLARED_COMPLETE`), `unresolved_count`, and
  `associations`. A complete declaration with unresolved observations refuses.
- Each association contains a unique `evidence_sha256` reference and a nonempty
  set of `directed_edge_keys`. Keys remain scoped to this graph. The referenced
  source/direction/geometry proof must be retained and validated by a future consumer;
  this envelope does not replace the current native association validator.

Missing categories and empty observations never establish hazard absence.
The normalizer rejects extra fields, duplicate categories/evidence references/keys,
invalid identities, booleans posing as integers and contradictory declarations.
It returns a detached canonical copy; canonical ordering makes fingerprints stable.
Opposite directed keys remain distinct. Limits are 13 category rows, 4,096
associations per row and 4,096 keys per association; these are contract bounds,
not tested country-scale capacity.

`assess_coverage_evidence` compares externally supplied expected versions, scope
identity and evaluation time. Its result reports binding mismatches and expired or
future declarations. A successful comparison is only identity/time agreement.
`issuer_trust` and `coverage_verification` always remain `UNVERIFIED`;
`route_preview_allowed`, `navigation_allowed` and `automatic_selection_allowed`
always remain false, and production migration remains `NO_GO`.

The API accepts already decoded objects. A future file/HTTP boundary must reject
duplicate JSON keys, bound input bytes and authenticate its producer before calling
it. Hashes do not authenticate an issuer or certify OSM completeness. No request
header, client declaration or self-supplied complete flag can enable routing here.

## Finite remaining integration steps

1. Produce retained scope/provenance artifacts from the country-scale graph and
   source pipeline; verify directed source association and rebuild invalidation.
2. Establish the trusted producer and coverage/freshness policy. Define how unresolved
   hazards and the full searched journey region affect each mandatory category.
3. Consume verified evidence in general execution eligibility, retaining complete
   settings, visits and current graph/source/policy bindings. Keep the registered
   path intact until the general path passes acceptance.
4. Run the original Milestone 4 matrix: carriageway/direction/parallel/junction
   controls, missing/stale/ambiguous/rebuilt evidence, every returned candidate and
   leg, reroutes and supported turn/visit semantics. Unsupported scenarios refuse.

This completes the schema/assessment slice only. It does not close Milestone 4 or
broad Milestone 3. Finding three real alternatives is not an extra prerequisite.
Performance, device acceptance and migration/rollback remain later milestones.

Validation: `tests/test_gh11_coverage_evidence.py` covers identity invalidation,
declared-time boundaries, canonical direction-preserving fingerprints, mutation
isolation, malformed declarations and inability to grant authority. Both backend
and isolated GH11 CI selections include it; no JAR is needed for these checks.
