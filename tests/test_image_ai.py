import json,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.comfy_bridge import Comfy,ComfyError,Journal,local_endpoint

@pytest.mark.parametrize('url',['https://127.0.0.1:8188','http://example.com','http://192.168.1.2:8188','http://127.0.0.1:8188/path','http://user:pass@127.0.0.1:8188','http://127.0.0.1:8188?host=evil','file:///C:/Windows','http://127.0.0.1.evil.test','http://[::]:8188'])
def test_remote_or_ambiguous_backend_rejected(url):
 with pytest.raises(ValueError):local_endpoint(url)

def test_loopback_normalization():assert local_endpoint('http://localhost:8188/')=='http://127.0.0.1:8188'

@pytest.fixture
def backend():
 c=Comfy();c.info={'checkpoints':['local.safetensors','../escape.safetensors'],'samplers':['euler'],'schedulers':['normal']};return c

def configuration():return {'checkpoint':'local.safetensors','positive':'robot','negative':'blurry','width':256,'height':256,'steps':8,'cfg':5.,'sampler':'euler','scheduler':'normal','batch':1,'seed':42}

@pytest.mark.parametrize('field,value',[('width',257),('width',1024),('seed',-1),('seed',2**32),('steps',0),('batch',2),('cfg',float('nan')),('cfg',float('inf')),('checkpoint','../escape.safetensors'),('checkpoint','missing.safetensors'),('sampler','custom_unknown'),('positive','x'*4097)])
def test_invalid_workflow_never_submitted(backend,field,value):
 c=configuration();c[field]=value
 with pytest.raises(ValueError):backend.workflow(c)

def test_reviewed_workflow_parameters(backend):
 w=backend.workflow(configuration());assert w['5']['inputs']['steps']==8 and w['4']['inputs']['width']==256 and w['7']['class_type']=='SaveImage'

def test_imported_custom_node_stays_inert(backend):
 with pytest.raises(ValueError,match='allowlist'):backend.validate_workflow({'1':{'class_type':'ExecutePython','inputs':{'code':'danger'}}})

@pytest.mark.parametrize('image',[{'filename':'../secret','type':'output'},{'filename':'x.png','subfolder':'../..','type':'output'},{'filename':'x.png','subfolder':'C:/private','type':'output'},{'filename':'x.png','type':'input'}])
def test_backend_image_path_rejected_before_request(backend,tmp_path,image):
 with pytest.raises(ComfyError):backend.output(image,tmp_path/'result.png')

def test_global_interrupt_disabled(backend):
 with pytest.raises(ComfyError,match='Global|global'):backend.interrupt('1'*32)

def test_private_history_roundtrip_and_bound(tmp_path):
 j=Journal(tmp_path);row=j.add(configuration(),retain=False);assert row['config'] is None
 assert Journal(tmp_path).jobs==j.jobs
 j.jobs=[dict(row,reference=f'{i:032x}') for i in range(128)];j.save()
 with pytest.raises(ValueError):j.add(configuration())
 assert len(j.jobs)==128 and len(Journal(tmp_path).jobs)==128


def test_restarted_device_job_identity_is_checked_before_submission(tmp_path):
    from desktop.image_jobs import Coordinator
    from desktop.comfy_bridge import ComfyError
    commands=[]
    def device(command,allowed=('OK',)):
        commands.append(command)
        return {'reference':'another-job'} if command.startswith('IA_STATUS') else {}
    class Backend:
        def workflow(self,c):raise AssertionError('Must reject stale identity before backend work')
    coordinator=Coordinator(device,Backend(),tmp_path)
    with pytest.raises(ComfyError,match='identity changed'):
        coordinator.execute({'device_id':1,'reference':'old-job','state':'queued'}, {})
    assert not any(x.startswith('IA_BACKEND') for x in commands)
