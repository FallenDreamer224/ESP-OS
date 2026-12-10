"""Host regression cases for credential redaction and storage/control separation."""
import io,json
import pytest
from desktop.protocol import Client
from desktop.services_worker import RemoteAwareClient

@pytest.mark.parametrize('verb,data',[('RP_ENABLE',{'pairing_code':'123456'}),('RP_ALLOW',{'session':9,'token':'secret'}),('RP_POLL',{'enabled':True,'action':{'id':4,'payload':'text:PRIVATE'}})])
def test_remote_evidence_redacts_credentials_and_typed_text(verb,data):
 class Transport:
  def write(self,_):pass
  def read(self):return (json.dumps({'v':1,'id':1,'ok':True,'code':'OK','data':data})+'\n').encode()
 evidence=io.StringIO();client=Client(Transport(),evidence);client.request(verb+' PRIVATE_HOST_KEY args')
 text=evidence.getvalue();assert 'PRIVATE_HOST_KEY' not in text and 'text:PRIVATE' not in text and '123456' not in text and 'secret' not in text

@pytest.mark.parametrize('command',['FV_PUT /test 1 0','FV_END 1','BIO_SAVE /test','BIO_LOAD /test','PIX_SAVE /test','NN_LOAD /test'])
def test_storage_mutation_revokes_before_first_write(command):
 events=[]
 class Agent:
  enabled=True
  def disable(self,why):self.enabled=False;events.append('release')
  def service(self,client):events.append('revoke')
 class Transport:
  def request(self,cmd,timeout=None):events.append('write');return {'ok':True}
 RemoteAwareClient(Transport(),Agent()).request(command)
 assert events[:2]==['release','revoke'] and events[-1]=='write'
