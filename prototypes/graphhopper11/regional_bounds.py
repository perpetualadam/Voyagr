"""Operator-pinned export evidence and complete candidate containment checks."""
import copy
import hashlib
import json
import math
from pathlib import Path


from prototypes.graphhopper11.refusal import Refused

SOURCE_WAY_LIMIT = 128

def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def bounds(value):
    if (not isinstance(value, list) or len(value) != 4
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in value)
            or not -180 <= value[0] < value[2] <= 180
            or not -90 <= value[1] < value[3] <= 90):
        raise Refused('regional_bounds_contract')
    return copy.deepcopy(value)


def contains(box, point):
    return (isinstance(point, list) and len(point) == 2
            and all(type(v) in (int, float) and math.isfinite(v) for v in point)
            and box[0] <= point[0] <= box[2] and box[1] <= point[1] <= box[3])


def export_evidence(path, expected, source_sha256, selection, permitted):
    selection, permitted = bounds(selection), bounds(permitted)
    if not (selection[0] < permitted[0] < permitted[2] < selection[2]
            and selection[1] < permitted[1] < permitted[3] < selection[3]):
        raise Refused('regional_bounds_not_strictly_nested')
    try:
        path = Path(path)
        if (path.is_symlink() or not isinstance(expected, str) or len(expected) != 64
                or any(c not in '0123456789abcdef' for c in expected)
                or path.stat().st_size > 2 * 1024 * 1024 or digest(path) != expected):
            raise ValueError()
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError()
                result[key] = value
            return result
        report = json.loads(path.read_text(), object_pairs_hook=unique)
        if (not isinstance(report, dict) or type(report.get('schema')) is not int or report['schema'] != 1
                or report.get('status') != 'RETAINED_REGION_EXPORT'
                or report.get('source_sha256') != source_sha256
                or report.get('requested_bounds') != selection
                or report.get('parent_revalidated') is not True
                or report.get('relevant_parent_reference_closure') is not True
                or report.get('initial_selection') != 'simple_one_pass_then_verified_full_reference_completion'
                or not isinstance(report.get('parent_sha256'), str)
                or len(report['parent_sha256']) != 64
                or any(c not in '0123456789abcdef' for c in report['parent_sha256'])
                or digest(path) != expected):
            raise ValueError()
    except (OSError, ValueError, TypeError, KeyError):
        raise Refused('regional_export_evidence_invalid') from None
    # This is trusted local factory input, not signed third-party certification.
    return dict(receipt_sha256=expected, parent_sha256=report['parent_sha256'],
                source_sha256=source_sha256, selection_bounds=selection, route_bounds=permitted)


def validate_candidates(result, permitted):
    from prototypes.graphhopper11.isolated_app import validate_query_traversal
    candidates = result.get('candidates')
    if not isinstance(candidates, list) or not candidates:
        raise Refused('regional_candidate_geometry_required')
    for row in candidates:
        if not isinstance(row, dict):
            raise Refused('regional_candidate_geometry_required')
        geometry = row.get('geometry')
        coords = geometry.get('coordinates') if isinstance(geometry, dict) else None
        if (not isinstance(coords, list) or not 2 <= len(coords) <= 20000
                or geometry.get('type') != 'LineString'
                or any(not contains(permitted, point) for point in coords)):
            raise Refused('regional_candidate_outside_scope')
        # Independently bind all request-graph traversal intervals to the complete
        # native geometry. Existing bridge validates source/edge geometry first.
        validate_query_traversal(row.get('query_graph_intervals'), coords, row.get('edge_intervals'))
        indices = row.get('waypoint_indices')
        if (not isinstance(indices, list) or len(indices) != 2
                or any(type(index) is not int for index in indices)
                or indices != [0, len(coords)-1]):
            raise Refused('regional_candidate_endpoints_unverified')
