"""Exact closing-interval matching; no ambiguous source interval acceptance."""
import os
from types import SimpleNamespace

import pytest

from prototypes.graphhopper11 import surface_policy as source
from prototypes.graphhopper11.surface_routing import SurfaceContext, _point, prepare_observed_import
from prototypes.graphhopper11.isolated_app import LocalJavaBridge


def inventory(ways, geometry, claimed=10):
    context = SimpleNamespace(verify=lambda: None, ways={
        key: tuple(_point(p) for p in points) for key, points in ways.items()}, allowed=())
    row = dict(edge_key=0, osm_way_id=claimed, surface='MISSING', geometry=geometry)
    return SurfaceContext.inventory(context, [row], 1)


LOOP = [[0,0], [1,0], [1,1], [0,1], [0,0]]


@pytest.mark.parametrize('geometry', [
    [[0,1],[0,0]], [[0,0],[0,1]],
    [[1,1],[0,1],[0,0]], [[0,0],[0,1],[1,1]],
    [[0,0],[1,0]], [[1,0],[0,0]],
])
def test_unique_exact_loop_interval_accepts_both_directions(geometry):
    rows, blocked, _ = inventory({10: LOOP}, geometry)
    assert rows[0]['geometry'] == geometry
    assert blocked == {0,1}  # Source geometry alone grants no paving authority.


@pytest.mark.parametrize('ways,geometry,claimed', [
    ({10: LOOP}, [[0,1],[.01,.01]], 10),
    ({10: LOOP}, [[0,1],[.1,.5],[0,0]], 10),
    ({10: LOOP}, [[0,1],[0,0]], 11),
    ({10: LOOP, 11: [[0,1],[0,0]]}, [[0,1],[0,0]], 10),
    ({10: [[0,0],[1,0],[0,0],[1,0]]}, [[0,0],[1,0]], 10),
])
def test_missing_wrong_or_ambiguous_interval_refuses(ways, geometry, claimed):
    with pytest.raises(source.SurfaceRefused, match='surface_edge_association_unverified'):
        inventory(ways, geometry, claimed)


def test_observed_native_loop_closing_segment(tmp_path):
    jar = os.environ.get('GH11_PROTOTYPE_JAR')
    if not jar:
        pytest.skip('Pinned local GH11 runtime not supplied')
    raw = b"""<osm version="0.6">
    <node id="1" lat="0" lon="0"/><node id="2" lat="0" lon="0.01"/>
    <node id="3" lat="0.01" lon="0.01"/><node id="4" lat="0.01" lon="0"/>
    <node id="5" lat="0" lon="-0.01"/><node id="6" lat="0.01" lon="-0.01"/>
    <way id="10"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/><nd ref="1"/>
    <tag k="highway" v="service"/><tag k="oneway" v="yes"/><tag k="surface" v="asphalt"/></way>
    <way id="11"><nd ref="1"/><nd ref="5"/><tag k="highway" v="service"/><tag k="surface" v="asphalt"/></way>
    <way id="12"><nd ref="4"/><nd ref="6"/><tag k="highway" v="service"/><tag k="surface" v="asphalt"/></way>
    </osm>"""
    manifest = prepare_observed_import(jar, tmp_path, raw, dict(cases=[
        dict(id='seed', points=[[.01,-.01],[0,-.01]], observe_source=True, max_snap_distance_m=1)]))
    native = LocalJavaBridge(manifest)
    result = native.route('seed', force_refresh=True)
    rows, count = native._surface_observation
    native.surface_context.inventory(rows, count)
    closing = [row for row in rows if row['osm_way_id'] == 10 and len(row['geometry']) == 2 and
               {tuple(row['geometry'][0]),tuple(row['geometry'][-1])} == {(0,.01),(0,0)}]
    assert len(closing) == 1
    assert result['success'] is True and result['navigation_allowed'] is False
