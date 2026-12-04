"""Revalidatable bounded camera-association review evidence; no routing authority."""
import copy
import hashlib
import json
from pathlib import Path
import re

from prototypes.graphhopper11.camera_association import associate_inventory
from prototypes.graphhopper11.surface_policy import SurfaceRefused


def _identity(value):
    try:
        raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    except (TypeError, ValueError):
        raise SurfaceRefused('camera_provenance_contract') from None
    return hashlib.sha256(raw.encode()).hexdigest()


def _verify_code():
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != _LOADED_VERSION:
        raise SurfaceRefused('camera_provenance_code_changed')


def build_camera_provenance(bridge):
    """Recompute associations from this bridge's independently checked inventory.

    Caller-supplied inventory, association reports and country inventory counts
    are deliberately not accepted. An already primed local bridge is required.
    """
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    _verify_code()
    if not isinstance(bridge, LocalJavaBridge) or bridge._surface_observation is None:
        raise SurfaceRefused('camera_provenance_primed_bridge_required')
    report = associate_inventory(bridge, *copy.deepcopy(bridge._surface_observation))
    bridge.verify(check_source=True)
    result = {
        'schema': 1, 'scope': 'bounded_camera_association_review_only',
        'producer_sha256': _LOADED_VERSION,
        'manifest_sha256': _identity(bridge.manifest),
        'graph_version': bridge.manifest['graph_version'],
        'source_version': bridge.manifest['source_version'],
        'policy_version': bridge.manifest['policy_version'],
        'engine_sha256': bridge.manifest['engine_sha256'],
        'association_report_sha256': _identity(report),
        'association_report': copy.deepcopy(report),
        'issuer_trust': 'UNVERIFIED', 'coverage': 'UNVERIFIED', 'freshness': 'UNVERIFIED',
        'route_preview_allowed': False, 'navigation_allowed': False,
        'automatic_selection_allowed': False, 'production_migration': 'NO_GO',
    }
    _verify_code()
    return result


def revalidate_camera_provenance(bridge, artifact, *, expected_sha256):
    """Compare an operator-pinned artifact with newly recomputed local evidence.

    A matching checksum alone is insufficient. This deliberately performs current
    source/import/native-inventory validation and directional association again.
    Revalidation grants no category coverage, traversal or routing permission.
    """
    if (not isinstance(expected_sha256, str) or
            re.fullmatch(r'[0-9a-f]{64}', expected_sha256) is None or
            not isinstance(artifact, dict)):
        raise SurfaceRefused('camera_provenance_contract')
    if _identity(artifact) != expected_sha256:
        raise SurfaceRefused('camera_provenance_artifact_changed')
    current = build_camera_provenance(bridge)
    if _identity(current) != expected_sha256:
        raise SurfaceRefused('camera_provenance_current_evidence_mismatch')
    return current


_LOADED_VERSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
