from dataclasses import asdict
import json
from desktop.advanced import AdvancedConfig,export,image
from desktop.advanced_page import AdvancedPage
from test_desktop import TestWorker

def test_category_relevance_and_loaded_settings(qtbot):
 p=AdvancedPage(TestWorker(),lambda _:None,lambda:True);qtbot.addWidget(p)
 config=AdvancedConfig(kind=4,material=2,width=128,height=64,bw=128,bh=64)
 p.apply_config(config)
 assert p.form.isRowVisible(p.controls['material']) and not p.form.isRowVisible(p.controls['structure']) and not p.form.isRowVisible(p.controls['background'])
 assert p.config()==asdict(config)
 p.controls['transparent'].setChecked(False);assert p.form.isRowVisible(p.controls['background'])
 p.controls['kind'].setCurrentIndex(0);p.controls['subtype'].setCurrentIndex(7);assert not p.form.isRowVisible(p.controls['semantic'])
 p.pending[1]=('advanced_generate',{});p.supported=True;p.set_online(False);assert not p.pending and not p.supported
 p.set_online(True);assert p.notice.text().startswith('Connected')

def test_mixed_palette_atlas_is_not_a_fake_embedded_palette(tmp_path):
 p=AdvancedConfig(width=16,height=16,bw=16,bh=16)
 frames=[{'pixels':bytes([2])*256,'palette':bytes([tone])*384,'metadata':{'parameters':asdict(p)}} for tone in [40,90]]
 out=tmp_path/'mixed.png';export(frames,out,'IsoForge');meta=json.loads(out.with_suffix('.json').read_text());assert meta['sprites'][0]['palette_file']!=meta['sprites'][1]['palette_file']
 for row in meta['sprites']:assert (tmp_path/row['palette_file']).exists()
 assert meta['isoforge_descriptors'][1]['source_rect']==[16,0,16,16]
