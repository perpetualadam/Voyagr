# Revalidatable camera-association review artifact

Milestone 4 integration slice, 3 December 2026. `camera_provenance.py` connects the
existing source/import/native-inventory checks to a detached review artifact.
It adds no new association algorithm, routing capability, endpoint or service.

`build_camera_provenance(bridge)` requires an actual primed `LocalJavaBridge`.
It accepts no caller-supplied camera report, edge list, source inventory summary or
coverage declaration. It recomputes directional camera associations with the
existing `camera_association.associate_inventory` against retained independently
validated native inventory. That validator rechecks source, graph, import receipt,
configuration, runtime and inventory geometry. Unsupported and unresolved source
observations remain in the report; they cannot be omitted to imply completeness.

The artifact contains the complete association report and its digest, current
source/graph/policy/engine identities, a digest of the bridge manifest and the
producer's loaded-code digest. No absolute file paths are exported, although the
manifest digest binds the local paths as well as their identities. Moving otherwise
identical evidence to a different manifest therefore requires a newly reviewed
artifact. Source object IDs and graph-local directed keys remain review data, not
public endpoint output or transferable routing permission.

`revalidate_camera_provenance(bridge, artifact, expected_sha256=...)` first checks the
operator-pinned canonical JSON SHA256, then builds current evidence again and
requires the whole canonical artifact to match. Canonical JSON sorts object keys,
uses compact separators and rejects nonfinite numbers. Array order remains part of
the identity. Rehashing a modified report, changing direction, dropping unknowns or
adding navigation permission cannot pass comparison with current evidence.
The caller must obtain the expected digest through its trusted review process;
a checksum supplied alongside an artifact is not issuer authentication.

This is a local Python interface returning detached objects, not a file loader.
Any future serialization boundary must bound bytes, reject duplicate JSON keys and
validate producer access. File writing, publication, HTTP and automatic imports are
outside this change. Revalidation uses the existing retained inventory; it does not
run another Java query or prove route traversal. It rechecks original import lineage
and native inventory evidence rather than trusting the saved report itself.

All routing permissions remain false. Issuer trust, coverage and freshness remain
UNVERIFIED even if the artifact matches. This bounded source proof does not adopt
a country graph, establish a coverage scope or promote streaming inventory counts
to graph associations. The source inventory and coverage-envelope PRs are separate;
this module is independently based on main and grants neither module new authority.

## Acceptance and remaining work

Native GH11.1 controls use the existing opposite-direction fixture in both source
way orders. They check serialized roundtrip, direction preservation, retained
unknowns, artifact mutation, rehashed identity/direction/permission changes,
unprimed inventory and changed source/graph/import-log bytes. Pure checks reject
fake bridges and malformed pinned identities. Both normal backend and GH11 native
CI selections include the test file. These checks are synthetic bounded evidence,
not country-scale or owner VPS acceptance.

The next integration gap remains country-scale graph/source association production,
plus a trusted issuer and independently defined coverage/freshness policy. General
request execution must consume verified evidence only after the original Milestone 4
matrix passes. Broad Milestone 3 and Milestone 4 remain open; no deployment,
navigation, production authentication or VPS changes are included.
