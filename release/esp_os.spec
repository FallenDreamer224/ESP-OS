# Host-only build; no device commands. Run with the existing project venv.
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules,collect_data_files,copy_metadata
R=Path(SPECPATH).parent
datas=collect_data_files('esptool')+copy_metadata('esptool')
a=Analysis([str(R/'release/gui_entry.py')],pathex=[str(R)],binaries=[],datas=datas,hiddenimports=collect_submodules('esptool'),hookspath=[],excludes=['tkinter','pytest','PySide6.QtWebEngineCore','PySide6.QtWebEngineWidgets','matplotlib','IPython'],noarchive=False)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='ESP OS',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,icon=str(R/'assets/esp_os.ico'),version=str(R/'release/version.txt'))
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='ESP OS')
h=Analysis([str(R/'release/tools_entry.py')],pathex=[str(R)],binaries=[],datas=datas,hiddenimports=collect_submodules('esptool'),hookspath=[],excludes=['PySide6','numpy','PIL','tkinter','pytest','requests','psutil'],noarchive=False)
hp=PYZ(h.pure)
he=EXE(hp,h.scripts,[],exclude_binaries=True,name='ESP OS Tools',debug=False,strip=False,upx=False,console=True,icon=str(R/'assets/esp_os.ico'),version=str(R/'release/version.txt'))
hc=COLLECT(he,h.binaries,h.datas,strip=False,upx=False,name='ESP OS Tools')
