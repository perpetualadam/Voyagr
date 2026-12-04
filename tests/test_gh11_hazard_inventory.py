import hashlib
import json

import pytest

from prototypes.graphhopper11.hazard_inventory import InventoryRefused, inventory_source, main


def run(tmp_path, xml, digest=None):
    path = tmp_path / 'source.osm'
    path.write_bytes(xml)
    return inventory_source(path, digest or hashlib.sha256(xml).hexdigest())


def test_observations_preserve_uncertainty(tmp_path):
    xml = b'''<osm version="0.6"><bounds minlat="0"/>
    <node id="1"><tag k="highway" v="speed_camera"/></node>
    <node id="2"><tag k="highway" v="traffic_signals"/></node>
    <way id="3"><nd ref="1"/></way>
    <relation id="4"><tag k="type" v="enforcement"/><tag k="enforcement" v="maxspeed"/>
    <member role="from"/><member role="to"/><member role="device"/></relation>
    <relation id="5"><tag k="type" v="enforcement"/><tag k="enforcement" v="traffic_signals"/></relation>
    </osm>'''
    result = run(tmp_path, xml)
    assert result['counts'] == dict(nodes=2, ways=1, relations=2, speed_camera_nodes=1,
        traffic_signal_nodes=1, maxspeed_relations=1, traffic_signal_enforcement_relations=1,
        other_enforcement_relations=0, unsupported_enforcement_role_layouts=1)
    assert result['source_bytes'] == len(xml)
    assert result['reference_closure'] == result['coverage'] == result['graph_association'] == 'UNVERIFIED'
    assert not result['route_preview_allowed'] and not result['navigation_allowed']


@pytest.mark.parametrize('xml', [
    b'<osm version="0.6">', b'<osmChange version="0.6"/>', b'<osm version="0.5"/>',
    b'<!DOCTYPE osm [<!ENTITY x "test">]><osm version="0.6"/>',
    b'<osm version="0.6"><node id="-1"/></osm>',
    b'<osm version="0.6"><node id="1" visible="false"/></osm>',
    b'<osm version="0.6"><node id="1"><tag k="x" v="1"/><tag k="x" v="2"/></node></osm>',
    b'<osm version="0.6"><node id="1"><tag k="x" v="1"><x/></tag></node></osm>',
    b'<osm version="0.6">unexpected</osm>', b'not a PBF decoder',
])
def test_invalid_sources_refuse(tmp_path, xml):
    with pytest.raises(InventoryRefused):
        run(tmp_path, xml)


def test_checksum_mismatch_refuses(tmp_path):
    with pytest.raises(InventoryRefused, match='source_checksum'):
        run(tmp_path, b'<osm version="0.6"/>', 'a'*64)


def test_symlink_refuses(tmp_path):
    path = tmp_path / 'link'
    path.symlink_to(tmp_path / 'source')
    with pytest.raises(OSError):
        inventory_source(path, 'a'*64)


def test_many_objects_do_not_leak_previous_tags(tmp_path):
    xml = b'<osm version="0.6"><node id="1"><tag k="highway" v="speed_camera"/></node>'
    xml += b''.join(f'<node id="{i}"/>'.encode() for i in range(2, 20002)) + b'</osm>'
    result = run(tmp_path, xml)
    assert result['counts']['nodes'] == 20001
    assert result['counts']['speed_camera_nodes'] == 1


def test_cli_failure_does_not_echo_source_path(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr('sys.argv', ['inventory', '--source', str(tmp_path / 'private'),
                                   '--source-sha256', 'a'*64])
    with pytest.raises(SystemExit):
        main()
    output = capsys.readouterr().out
    assert 'private' not in output
    assert json.loads(output)['status'] == 'REFUSED'


def test_source_recheck_change_refuses(tmp_path, monkeypatch):
    class ChangedDigest:
        def hexdigest(self):
            return 'f'*64
    monkeypatch.setattr(hashlib, 'file_digest', lambda *args: ChangedDigest())
    with pytest.raises(InventoryRefused, match='source_changed'):
        run(tmp_path, b'<osm version="0.6"/>')


def test_empty_source_does_not_establish_absence(tmp_path):
    result = run(tmp_path, b'<osm version="0.6"/>')
    assert result['counts']['speed_camera_nodes'] == 0
    assert result['coverage'] == result['freshness'] == 'UNVERIFIED'
    assert not result['route_preview_allowed']
