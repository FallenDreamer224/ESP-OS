"""Incomplete physical validation must never become a release by packaging."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from phase07_release_gate import require_release_ready

def ready():
    return {'complete':True,'automated_counts':{'passed':1,'failed':0,'blocked':0},
            'mobile_status':'passed','native_final_control_disabled':True,
            'readiness':[{'name':'physical_phone','status':'passed','required':True},
                         {'name':'forbidden_laptop_AP','status':'blocked','required':False}]}

def test_verified_summary_can_release_with_explicitly_optional_block():
    require_release_ready(ready())

@pytest.mark.parametrize('field,value', [('complete',False),('mobile_status','pending'),
                                        ('native_final_control_disabled',False)])
def test_incomplete_evidence_refuses_release(field,value):
    summary=ready();summary[field]=value
    with pytest.raises(RuntimeError):require_release_ready(summary)

def test_failed_selected_suite_refuses_release():
    summary=ready();summary['automated_counts']['failed']=1
    with pytest.raises(RuntimeError):require_release_ready(summary)

def test_required_block_refuses_release():
    summary=ready();summary['readiness'][0]['status']='blocked'
    with pytest.raises(RuntimeError):require_release_ready(summary)
