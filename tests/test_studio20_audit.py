"""Finite audit-helper tests; they do not substitute for the final repository audit."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('pfstudio_audit',Path(__file__).resolve().parents[1]/'tools/studio20_audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


@pytest.mark.parametrize('name',[
    'backups/phase20-nvs.bin','userdata/private.json','data/phase20/nvs-after.bin',
    '.env.local','keys/client.pem','data/phase20/raw-flash.img','logs/serial.txt',
])
def test_private_payload_names_are_rejected(name):
    assert audit.private_name(name)


@pytest.mark.parametrize('name',[
    'recovery/phase20/core.ino.bin','data/phase20/backup-summary.json',
    'docs/PIXELFORGE_STUDIO_GUIDE.md','data/phase20/gallery/greenhouse.png',
])
def test_public_component_or_evidence_names_are_allowed(name):
    assert not audit.private_name(name)


def test_credential_field_scan_nested_redaction_and_no_value_disclosure():
    value = {'Password':'<redacted>','authorization':'OFF','token':False,
             'children':[{'ap_password':'not supplied'},{'session-token':'PRIVATE-CANARY'}]}
    findings = audit.credential_findings(value,'example.json')
    assert findings == [{'file':'example.json','field':'$.children[1].session-token'}]
    assert 'PRIVATE-CANARY' not in json.dumps(findings)
    assert not audit.credential_findings({'palette':'aabbcc','token_sha256':'abcdef'},'example.json')


def test_duplicate_credential_keys_cannot_hide_a_value():
    with pytest.raises(ValueError,match='Duplicate'):
        audit.unique_json('{"password":"PRIVATE-CANARY","password":"<redacted>"}')


def test_binary_preservation_never_accepts_newline_normalization():
    assert audit.equivalent(b'line\r\n',b'line\n')
    assert not audit.equivalent(b'\0line\r\n',b'\0line\n')
    assert not audit.equivalent(b'important',b'changed')


def test_guard_removal_keeps_legacy_statements_and_checks_braces():
    text = ' before();\n if(p.kind>=7){\n  if(value){new_work();}\n }\n old_work();\n if(p.kind>=7)extra(); // new geometry\n after();\n'
    assert audit.without_geometry_guards(text) == ' before();\n old_work();\n after();\n'
    with pytest.raises(ValueError,match='Unbalanced'):
        audit.without_geometry_guards(' if(p.kind>=7){no_end();\n')


def test_shader_projection_folds_only_the_exact_texture_alias_and_new_kind_constants():
    original = ('uint8_t pixel(const Config &p,int x,int y){\n'
        ' int shade=lit*int(p.intensity)/9000;\n'
        ' int glint=0;shade+=texture(p,c.mat,x,y,glint);\n'
        ' if(p.quality>=2)shade+=glint*int(p.intensity)/90;\n}\n')
    studio = ('uint8_t pixel(const Config &p,int x,int y){\n'
        ' int shade=lit*int(p.intensity)/(p.kind>=7?4500:9000);\n'
        ' int glint=0;int tex=texture(p,c.mat,x,y,glint);\n'
        ' if(p.kind>=7){\n'
        '  if(c.mat==Wood)tex=pfsurface::relief(p,c.mat,x,y);\n'
        '  glint=lit>25?std::min(glint,1):0;\n }\n'
        ' shade+=tex;\n'
        ' if(p.quality>=2)shade+=glint*int(p.intensity)/90;\n}\n')
    assert audit.pf11_shader(studio) == original
    assert audit.pf11_shader(studio.replace('int tex=texture(p,c.mat,x,y,glint);',
        'int tex=texture(p,c.mat,x,y,glint)*2;')) != original
    assert audit.pf11_shader(studio.replace('4500:9000','4500:8000')) != original
    assert audit.pf11_shader(studio.replace('p.intensity)/90','p.intensity)/80')) != original
