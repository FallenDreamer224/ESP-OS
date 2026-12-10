"""Host-only actual C++ parser/HTTP fault checks. API/crypto/socket stubs; no physical RF claim."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--label',required=True);a=p.parse_args()
 if not a.label.isascii() or not a.label.replace('-','').isalnum() or len(a.label)>24:raise ValueError('Fresh short label required')
 out=ROOT/'data/phase07/repair071'/('cpp-'+a.label+'.json');work=(ROOT/'builds'/('remote-cpp-'+a.label)).resolve()
 if (ROOT/'builds').resolve() not in work.parents:raise ValueError('Build path outside intended directory')
 if out.exists() or work.exists():raise RuntimeError('Preserve previous native evidence; use a fresh label')
 work.mkdir(parents=True);out.parent.mkdir(parents=True,exist_ok=True)
 source=ROOT/'firmware/core/remote_stream.cpp';http=ROOT/'firmware/core/remote_http.cpp'
 (work/'stream_under_test.inc').write_text('\n'.join(line for line in source.read_text(encoding='utf-8').splitlines() if not line.startswith('#include'))+'\n',encoding='utf-8')
 text=http.read_text(encoding='utf-8');(work/'http_output_under_test.inc').write_text(text[text.index('class Output:'):text.index('// Response storage')],encoding='utf-8')
 shutil.copy2(ROOT/'tests/native_remote_stream.cpp',work/'stream_harness.cpp')
 base=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Microsoft Visual Studio'
 candidates=list(base.glob('*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe'))
 if not candidates:raise RuntimeError('Optional developer check needs an existing MSVC compiler; no installation is attempted')
 compiler=sorted(candidates)[-1];vc=compiler.parents[3];kit=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Windows Kits/10'
 version=sorted((v.name for v in (kit/'Include').iterdir() if v.is_dir()),key=lambda s:tuple(int(n) for n in s.split('.')))[-1]
 env=dict(os.environ);env['PATH']=str(compiler.parent)+';'+env['PATH'];env['INCLUDE']=';'.join(str(v) for v in [vc/'include',*(kit/'Include'/version/n for n in ['ucrt','shared','um','winrt'])]);env['LIB']=';'.join(str(v) for v in [vc/'lib/x64',kit/'Lib'/version/'ucrt/x64',kit/'Lib'/version/'um/x64'])
 build=subprocess.run([str(compiler),'/nologo','/EHsc','/std:c++17','/W4','stream_harness.cpp','/Fe:stream_harness.exe'],cwd=work,env=env,capture_output=True,text=True)
 (work/'compile.txt').write_text(build.stdout+build.stderr,encoding='utf-8')
 record={'role':__doc__,'compiler':str(compiler),'source_sha256':digest(source),'HTTP_source_sha256':digest(http),'harness_sha256':digest(ROOT/'tests/native_remote_stream.cpp'),'compile_returncode':build.returncode}
 if not build.returncode:
  run=subprocess.run([str(work/'stream_harness.exe')],cwd=work,capture_output=True,text=True);record.update(returncode=run.returncode,stdout=run.stdout,stderr=run.stderr)
 out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print(json.dumps(record,indent=2));raise SystemExit(record.get('returncode',build.returncode))
if __name__=='__main__':main()
