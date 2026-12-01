"""Strict observation envelope for future coverage consumers; grants no authority."""
import copy
import hashlib
import json
import re

from prototypes.graphhopper11.policy_compiler import CATEGORIES


class InvalidCoverageEvidence(ValueError):
    pass


def normalize_coverage_evidence(value):
    """Validate declarations, not their truth, issuer trust or geographic completeness.

    An empty association list is never interpreted as hazard absence. Native edge
    keys are meaningful only under the exact graph identity in this envelope.
    """
    def require(ok, reason):
        if not ok:
            raise InvalidCoverageEvidence(reason)

    def digest(item):
        return isinstance(item, str) and re.fullmatch(r'[0-9a-f]{64}', item) is not None

    require(isinstance(value, dict) and set(value) == {
        'schema', 'graph_version', 'source_version', 'policy_version',
        'scope_sha256', 'observed_at_epoch', 'valid_until_epoch', 'categories'}, 'coverage_contract')
    require(type(value['schema']) is int and value['schema'] == 1, 'coverage_schema')
    for key in ('graph_version', 'source_version', 'policy_version', 'scope_sha256'):
        require(digest(value[key]), 'coverage_identity')
    start, end = value['observed_at_epoch'], value['valid_until_epoch']
    require(type(start) is int and type(end) is int and 0 <= start < end <= 253402300799,
            'coverage_time_contract')
    rows = value['categories']
    require(isinstance(rows, list) and len(rows) <= len(CATEGORIES), 'coverage_categories')
    seen = set()
    for row in rows:
        require(isinstance(row, dict) and set(row) == {
            'category', 'coverage', 'associations', 'unresolved_count'}, 'coverage_category_contract')
        category = row['category']
        require(isinstance(category, str) and category in CATEGORIES and category not in seen,
                'coverage_category')
        seen.add(category)
        require(row['coverage'] in ('UNVERIFIED', 'INCOMPLETE', 'DECLARED_COMPLETE'), 'coverage_state')
        require(type(row['unresolved_count']) is int and 0 <= row['unresolved_count'] <= 1000000,
                'coverage_unresolved')
        require(row['coverage'] != 'DECLARED_COMPLETE' or row['unresolved_count'] == 0,
                'coverage_inconsistent')
        associations = row['associations']
        require(isinstance(associations, list) and len(associations) <= 4096, 'coverage_associations')
        identifiers = set()
        for association in associations:
            require(isinstance(association, dict) and set(association) == {
                'evidence_sha256', 'directed_edge_keys'}, 'coverage_association_contract')
            identifier = association['evidence_sha256']
            require(digest(identifier) and identifier not in identifiers, 'coverage_association_identity')
            identifiers.add(identifier)
            keys = association['directed_edge_keys']
            require(isinstance(keys, list) and 0 < len(keys) <= 4096 and
                    all(type(key) is int and 0 <= key <= 2147483647 for key in keys), 'coverage_edge_keys')
            require(len(set(keys)) == len(keys), 'coverage_duplicate_edge_key')
    result = copy.deepcopy(value)
    result['categories'].sort(key=lambda row: row['category'])
    for row in result['categories']:
        row['associations'].sort(key=lambda association: association['evidence_sha256'])
        for association in row['associations']:
            association['directed_edge_keys'].sort()
    return result


def assess_coverage_evidence(value, *, expected_versions, expected_scope_sha256, now_epoch):
    """Expose binding/freshness failures without enabling compiler capabilities."""
    normalized = normalize_coverage_evidence(value)
    if (not isinstance(expected_versions, dict) or set(expected_versions) != {
            'graph_version', 'source_version', 'policy_version'} or
            any(not isinstance(item, str) or re.fullmatch(r'[0-9a-f]{64}', item) is None
                for item in expected_versions.values()) or
            type(now_epoch) is not int or now_epoch < 0 or
            not isinstance(expected_scope_sha256, str) or
            re.fullmatch(r'[0-9a-f]{64}', expected_scope_sha256) is None):
        raise InvalidCoverageEvidence('coverage_context')
    reasons = [key + '_mismatch' for key, expected in expected_versions.items()
               if normalized[key] != expected]
    if normalized['scope_sha256'] != expected_scope_sha256:
        reasons.append('scope_mismatch')
    if not normalized['observed_at_epoch'] <= now_epoch < normalized['valid_until_epoch']:
        reasons.append('outside_declared_validity')
    fingerprint = hashlib.sha256(json.dumps(normalized, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return {'schema': 1, 'evidence': normalized, 'fingerprint': fingerprint,
            'binding_and_declared_time_match': not reasons, 'reasons': sorted(reasons),
            'issuer_trust': 'UNVERIFIED', 'coverage_verification': 'UNVERIFIED',
            'route_preview_allowed': False, 'navigation_allowed': False,
            'automatic_selection_allowed': False, 'production_migration': 'NO_GO'}
