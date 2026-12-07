"""Unmocked PySide6 engine workflows on the physical ESP32; optional native handoff."""
import argparse,hashlib,json,struct,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from desktop.main import Window

ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--stay',action='store_true');p.add_argument('--capture-stop');p.add_argument('--label',default='desktop');a=p.parse_args();D=ROOT/'data/phase04';output=D/(a.label+'.json');state_path='/gui04-'+a.label+'.bsv';image_path='/gui04-'+a.label+'.pxi'
    if not a.label.replace('-','').isalnum() or len(a.label)>12:raise ValueError('Use a short alphanumeric evidence label')
    if output.exists():raise RuntimeError('Desktop evidence already exists; preserve it before a rerun')
    app=QApplication(sys.argv);app.setStyle('Fusion');w=Window();w.show()
    result={'tests':[],'jobs':[],'telemetry':[],'intervals_ms':[]};native={'jobs':[]};stage=0;started=time.monotonic();last=started;last_action=started;pixel_original=None;saved_crc=None;cancel_id=None;restarted=False;capture_finished=False
    def save():output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    def check(name,ok):
        result['tests'].append({'name':name,'status':'passed' if ok else 'failed'});save();print(name,ok,flush=True)
        if not ok:raise AssertionError(name)
    def small(operation,payload):
        value=payload['value']
        if 'pixels' in value:return {'metadata':value['metadata'],'pixel_sha256':hashlib.sha256(value['pixels']).hexdigest(),'palette':value['palette'].hex()}
        if 'stats' in value:
            view=value.get('view');return {'stats':value['stats'],'path':value.get('path'),'view':{k:view[k] for k in ['metadata','sha256','transfer_seconds','transfer_bytes']} if view else None}
        return value
    def job_result(operation,payload):
        entry={'operation':operation,'value':small(operation,payload),'job':payload['job'],'at':time.monotonic()-started};result['jobs'].append(entry)
        if stage==30 and operation in ['bio_control','bio_inspect','pixel_generate','pixel_save'] and not capture_finished:
            native['jobs'].append(entry);(D/'native-session.json').write_text(json.dumps(native,indent=2),encoding='utf-8')
    w.worker.studio_result.connect(job_result);w.worker.status.connect(lambda d:result['telemetry'].append(d) if stage<30 else None)
    done=[];vault_jobs=[];w.worker.studio_done.connect(lambda d:done.append(d));w.worker.vault_result.connect(lambda op,p:vault_jobs.append((op,p['value'])))
    def has(operation,predicate=lambda v:True):return any(j['operation']==operation and predicate(j['value']) for j in result['jobs'])
    def latest(operation):return next(j['value'] for j in reversed(result['jobs']) if j['operation']==operation)
    def finish():
        result['duration']=time.monotonic()-started;result['heartbeat_ticks']=w.frames;save()
        if not a.stay:w.close();app.quit()
    def tick():
        nonlocal stage,last,last_action,pixel_original,saved_crc,cancel_id,restarted,capture_finished
        now=time.monotonic();delta=(now-last)*1000;last=now
        if stage<30:result['intervals_ms'].append(delta)
        try:
            if stage<30 and now-started>180:raise TimeoutError('Live desktop validation deadline')
            if stage==0:w.worker.submit(('connect',None));stage=1
            elif stage==1 and w.online and w.current_status:
                check('native_production_04_connected',w.current_status['firmware']=='0.4.0');w.nav.setCurrentRow(7);w.bio_page.seed.setText('2026');w.bio_page.environment.setCurrentIndex(4);w.bio_page.new_world(confirm=False);stage=2
            elif stage==2 and has('bio_new'):
                view=w.bio_page.current['view'];check('native_bio_world_from_device',len(view['grid'])==1024 and len(view['organisms'])==32);check('native_bio_page_visible',w.pages.currentIndex()==9);w.bio_page.control('run',20);stage=3;last_action=now
            elif stage==3 and now-last_action>.6 and has('bio_control',lambda v:v.get('stats',{}).get('running')):
                w.bio_page.control('pause');stage=4
            elif stage==4 and has('bio_control',lambda v:not v.get('stats',{}).get('running',True) and v['stats']['tick']>0):
                organism=w.bio_page.current['view']['organisms'][0];w.bio_page.select(organism['x'],organism['y']);stage=5
            elif stage==5 and has('bio_inspect'):
                check('native_organism_inspection',str(latest('bio_inspect')['id']) in w.bio_page.inspector.toPlainText());w.bio_page.path.setText(state_path);w.bio_page.save_load('bio_save',{'kind':'state'});stage=6
            elif stage==6 and has('bio_save'):
                saved_crc=latest('bio_save')['stats']['crc'];check('native_state_save',True);w.bio_page.job('bio_load',{'path':state_path});stage=7
            elif stage==7 and has('bio_load'):
                check('native_state_load_crc',latest('bio_load')['stats']['crc']==saved_crc);w.nav.setCurrentRow(8);w.pixel_page.category.setCurrentIndex(17);w.pixel_page.seed.setText('456');w.pixel_page.generate();stage=8
            elif stage==8 and has('pixel_generate'):
                frame=w.pixel_page.current;pixel_original=frame['metadata'];p=frame['metadata']['parameters'];image=w.pixel_page.canvas.scene().items()[0].pixmap().toImage();ok=True
                for y in range(p['width']):
                    for x in range(p['width']):
                        index=frame['pixels'][y*p['width']+x];color=image.pixelColor(x,y)
                        if index==0 and p['transparent']:ok&=color.alpha()==0
                        else:ok&=bytes((color.red(),color.green(),color.blue()))==frame['palette'][index*3:index*3+3]
                check('native_pixel_preview_matches_device_palette',bool(ok));w.pixel_page.batch_count.setValue(4);w.pixel_page.cycle_categories.setChecked(True);w.pixel_page.batch();stage=9
            elif stage==9 and has('pixel_batch'):
                check('native_batch_history',len(latest('pixel_batch')['images'])==4 and w.pixel_page.history.count()>=5);w.pixel_page.history.clearSelection();w.pixel_page.history.setCurrentRow(0);w.pixel_page.history.item(0).setSelected(True);w.pixel_page.path.setText(image_path);w.pixel_page.save_current();stage=10
            elif stage==10 and has('pixel_save'):
                check('selected_history_saved_not_latest_buffer',latest('pixel_save')['status']['seed']==pixel_original['parameters']['seed']);w.vault_page.job('download',{'path':image_path,'local':str(D/'gui-saved-image.pxi'),'replace':True});stage=11
            elif stage==11 and any(op=='download' for op,_ in vault_jobs):
                raw=(D/'gui-saved-image.pxi').read_bytes();offset=struct.unpack_from('<H',raw,6)[0];check('native_saved_image_sha256',hashlib.sha256(raw[offset:]).hexdigest()==pixel_original['sha256']);cancel_id=w.pixel_page.job('pixel_batch',{'config':{**pixel_original['parameters'],'category':25,'width':128,'complexity':8},'count':100,'custom_palette':'-'});stage=12;last_action=now
            elif stage==12 and now-last_action>.35:
                w.worker.cancel_current();stage=13
            elif stage==13 and any(d['job']==cancel_id for d in done):
                check('native_batch_cancel',any(d['job']==cancel_id and d['status'].startswith('E_CANCELLED') for d in done));w.worker.submit(('disconnect',));stage=14
            elif stage==14 and not w.online:
                check('native_offline_telemetry_cleared',all(label.text()=='—' for label in w.values.values()));w.worker.submit(('connect',None));stage=15;last_action=now
            elif stage==15 and w.online and now-last_action>2:
                check('native_usb_reconnection',True);check('native_pixel_reconnect_label',not w.pixel_page.info.text().startswith('Offline') and w.pixel_page.generate_button.isEnabled());w.request('RESTART');stage=16;last_action=now
            elif stage==16 and not w.online:restarted=True
            if stage==16 and restarted and w.online and now-last_action>3:
                check('native_device_restart_reconnect',True);w.bio_page.job('bio_load',{'path':state_path});stage=17;last_action=now
            elif stage==17 and now-last_action>1 and any(j['operation']=='bio_load' and j['at']>last_action-started and j['value']['stats']['crc']==saved_crc for j in result['jobs']) and w.bio_page.current:
                check('native_application_persistence_after_restart',w.bio_page.current['stats']['crc']==saved_crc);check('native_event_loop_responsive',max(result['intervals_ms'][3:])<1000 and w.frames>400);w.nav.setCurrentRow(7);stage=30;finish();print('READY FOR NATIVE INPUT',flush=True)
            if stage==30 and a.capture_stop and Path(a.capture_stop).exists() and not capture_finished:
                capture_finished=True;ready={'tests':[{'name':'final_native_connected','status':'passed' if w.online else 'failed'},{'name':'final_core_watchdog_integrity','status':'passed' if w.current_status.get('watchdog') and w.current_status.get('heap_integrity') and not w.current_status.get('safe_mode') else 'failed'}],'status':w.current_status,'apps':w.app_data,'bio':w.bio_page.current['stats'] if w.bio_page.current else None,'pixel':w.pixel_page.current['metadata'] if w.pixel_page.current else None,'transport':w.device.text()};(D/'final-readiness.json').write_text(json.dumps(ready,indent=2),encoding='utf-8');timer.stop()
        except Exception as ex:
            result['error']=repr(ex);save();w.close();app.quit()
    timer=QTimer();timer.timeout.connect(tick);timer.start(100);app.exec();return int('error' in result or any(t['status']=='failed' for t in result['tests']))
if __name__=='__main__':sys.exit(main())
