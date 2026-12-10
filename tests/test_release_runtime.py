"""Release path boundaries and fixed helper selection; no simulated hardware pass."""
from pathlib import Path
import sys,pytest
from desktop import runtime

def test_frozen_data_is_external(tmp_path,monkeypatch):
 install=tmp_path/'install';install.mkdir();monkeypatch.setattr(sys,'frozen',True,raising=False);monkeypatch.setattr(sys,'executable',str(install/'ESP OS.exe'))
 monkeypatch.setenv('ESP_OS_DATA_DIR',str(tmp_path/'datos ñ'))
 assert runtime.data_root()==tmp_path/'datos ñ'
 assert runtime.asset_root()==install
 monkeypatch.setenv('ESP_OS_DATA_DIR',str(install/'private'))
 with pytest.raises(ValueError):runtime.data_root()

def test_helper_is_fixed_and_space_safe(tmp_path,monkeypatch):
 monkeypatch.setattr(sys,'frozen',True,raising=False);monkeypatch.setattr(sys,'executable',str(tmp_path/'ESP OS.exe'))
 assert runtime.helper_command('guard',[123])==[str(tmp_path/'tools/ESP OS Tools.exe'),'--guard','123']
 with pytest.raises(ValueError):runtime.helper_command('shell',['arbitrary'])

def test_initialize_only_public_recovery(tmp_path,monkeypatch):
 assets=tmp_path/'assets';src=assets/'recovery/phase08';src.mkdir(parents=True);(src/'manifest.json').write_text('{}');(src/'image.bin').write_bytes(b'public');(src/'private.nvs').write_bytes(b'excluded')
 data=tmp_path/'data';monkeypatch.setattr(runtime,'asset_root',lambda:assets);monkeypatch.setattr(runtime,'data_root',lambda:data)
 runtime.initialize();target=data/'userdata/firmware-hub/library/repair071b'
 assert (target/'image.bin').read_bytes()==b'public' and not (target/'private.nvs').exists()
 (target/'image.bin').write_bytes(b'keep-existing');runtime.initialize();assert (target/'image.bin').read_bytes()==b'keep-existing'
