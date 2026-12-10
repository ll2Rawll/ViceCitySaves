"""Candidate-field inspection must not imply protection or mutate player data."""
import json
from pathlib import Path
import struct
import subprocess
import sys

import pytest
import synth
import featurelib as fl
import garage as g
import streetbuilds
from test_vicecity_vehicles import empty_garage, free_spot

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import audit_vehicle_values as audit


def candidate(**extra):
    return {audit.MODEL: 0xC1E908D2, audit.USED: True,
            **{key: i % 2 == 0 for i, key in enumerate(audit.PROOFS.values())}, **extra}


def section(record):
    return synth.code_section(audit.GARAGES, {audit.SAFEHOUSES: [{audit.SAVED_VEHICLES: [record]}]})


def test_exact_path_reports_booleans_without_claiming_effect_or_exposing_private_fields():
    record = candidate(**{'$0xe31a6044': 'PRIVATE PLATE', '$0xdc34682b': 91827.625})
    before = synth.container([(audit.GARAGES, section(record))])
    result = audit.audit_bytes(before)
    row, = result['garages']['records']
    assert row['all_six_boolean_fields_present']
    assert row['model_hash'] == 'c1e908d2'
    assert row['used'] == {'state': 'present', 'value': True}
    assert {name: value['value'] for name, value in row['proofs'].items()} == {
        name: record[key] for name, key in audit.PROOFS.items()}
    parsed = json.loads(section(record))
    for name, pointer in row['proof_locations'].items():
        value = parsed
        for part in pointer.split('/')[1:]:
            value = value[int(part)] if isinstance(value, list) else value[part]
        assert value is record[audit.PROOFS[name]]
    assert not result['gameplay_verified']
    assert not result['inventory_vehicles']['protection_mapping_verified']
    assert 'PRIVATE PLATE' not in json.dumps(result) and '91827.625' not in json.dumps(result)
    assert before == synth.container([(audit.GARAGES, section(record))])


@pytest.mark.parametrize('value', [None, 0, 1, 'true', [], {}])
def test_non_boolean_values_are_never_interpreted_as_protection(value):
    record = candidate()
    name, key = next(iter(audit.PROOFS.items()))
    record[key] = value
    result = audit.audit_bytes(synth.container([(audit.GARAGES, section(record))]))
    row, = result['garages']['records']
    assert row['proofs'][name] == {'state': 'invalid_type'}
    assert not row['all_six_boolean_fields_present']


def test_missing_fields_are_missing_not_false_and_unrelated_copies_are_ignored():
    nested = {audit.SAFEHOUSES: [{audit.SAVED_VEHICLES: [candidate()]}]}
    payload = {audit.SAFEHOUSES: [{audit.SAVED_VEHICLES: [{audit.MODEL: 1}]}],
               'unrelated': nested, **candidate()}
    raw = synth.container([(audit.GARAGES, synth.code_section(audit.GARAGES, payload)),
                           (0x12345678, synth.code_section(0x12345678, nested))])
    report = audit.audit_bytes(raw)['garages']
    row, = report['records']
    assert all(v == {'state': 'missing'} for v in row['proofs'].values())
    assert row['proof_locations'] == {}
    assert row['used'] == {'state': 'missing'}
    assert not row['all_six_boolean_fields_present']


def test_absent_garages_does_not_search_other_sections():
    raw = synth.container([(0x12345678, section(candidate()))])
    report = audit.audit_bytes(raw)['garages']
    assert report['state'] == 'absent' and report['records'] == []


def test_unrecognized_serialization_is_reported_without_guessing():
    payload = {audit.SAFEHOUSES: {'$data': [{audit.SAVED_VEHICLES: [candidate()]}]}}
    raw = synth.container([(audit.GARAGES, synth.code_section(audit.GARAGES, payload))])
    report = audit.audit_bytes(raw)['garages']
    assert report['state'] == 'unrecognized' and report['records'] == []
    payload = {audit.SAFEHOUSES: [None, {audit.SAVED_VEHICLES: [None, candidate()]}]}
    raw = synth.container([(audit.GARAGES, synth.code_section(audit.GARAGES, payload))])
    report = audit.audit_bytes(raw)['garages']
    assert report['state'] == 'partial' and len(report['issues']) == 2
    row, = report['records']
    assert (row['safehouse_index'], row['vehicle_index']) == (1, 1)


def test_ambiguous_duplicate_sections_or_json_keys_are_not_accepted():
    sec = (audit.GARAGES, section(candidate()))
    assert audit.audit_bytes(synth.container([sec, sec]))['garages']['state'] == 'unrecognized'
    raw = b'{"$0x7a47cb05":{"$0x72194fcc":{"$0x58daf7c3":[],"$0x58daf7c3":[]}}}'
    assert audit.audit_bytes(synth.container([(audit.GARAGES, raw)]))['garages']['state'] == 'unrecognized'


@pytest.mark.parametrize('build', streetbuilds.catalogue()['builds'], ids=lambda b: b['id'])
def test_existing_builds_have_normal_garage_layout_and_no_invented_protection(build):
    before = empty_garage()
    after, _ = g.apply(before, {'experimental': True, 'shared': [{'code': build['code'], 'spot': free_spot(before)}]})
    result = audit.audit_bytes(after)
    assert result['garages']['state'] == 'absent'
    assert result['inventory_vehicles']['layouts'] == {'garage': 1}
    assert result['inventory_vehicles']['trailing_tlv_patterns'] == [
        {'fields': [{'tag': 7, 'length': 8, 'flag': 0}], 'count': 1}]
    assert not result['gameplay_verified']


def test_invalid_vehicle_record_is_not_classified_as_a_known_layout():
    sec = synth.code_section(g.SEC_VEH, {g.K_RECORDS: [None, {g.K_REC_ID: 'bad'}]})
    result = audit.audit_bytes(synth.container([(g.SEC_VEH, sec)]))['inventory_vehicles']
    assert result['layouts'] == {'unrecognized': 2}
    assert result['trailing_tlv_patterns'] == []


@pytest.mark.parametrize('raw', [b'', b'encrypted', b'JSAV', b'JSAV' + bytes(12),
                                b'JSAV' + struct.pack('<III', 3, 0xffffffff, 0)])
def test_invalid_container_is_rejected(raw):
    with pytest.raises(ValueError):
        audit.audit_bytes(raw)


def test_overlapping_section_is_rejected():
    raw = bytearray(synth.container([(audit.GARAGES, section(candidate()))]))
    struct.pack_into('<I', raw, 28, 16)
    with pytest.raises(ValueError, match='bounds'):
        audit.audit_bytes(raw)


def test_command_reads_save_without_changing_it(tmp_path):
    path = tmp_path / 'save.bin'
    original = synth.container([(audit.GARAGES, section(candidate()))])
    path.write_bytes(original)
    command = [sys.executable, str(ROOT / 'scripts/audit_vehicle_values.py'), str(path)]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)['garages']['candidate_record_count'] == 1
    assert path.read_bytes() == original
    path.write_bytes(b'encrypted')
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 2 and 'decrypted JSAV' in result.stderr and not result.stdout
    assert path.read_bytes() == b'encrypted'
