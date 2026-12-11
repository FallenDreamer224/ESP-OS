"""Read-only Studio20 baseline/build/public-evidence audit, plus one fresh report.

Run from the existing environment: python tools/studio20_audit.py final1
No hardware access, Git mutation, private backup read, erase or firmware write.
Known-field detection is deliberately not advertised as a universal secret scan.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASELINE = 'a03443a'
ALLOWED = frozenset('''AGENTS.md README.md assets/release.json
desktop/advanced.py desktop/advanced_page.py desktop/main.py desktop/pixelforge_page.py desktop/runtime.py
docs/PIXELFORGE.md docs/RESOURCE_BUDGET.md docs/ROADMAP.md docs/PROTOCOL.md docs/CORE_ARCHITECTURE.md
firmware/core/pixel_advanced.cpp firmware/core/pixelforge.cpp firmware/core/protocol.cpp firmware/core/system.cpp
tests/test_advanced11.py'''.split())
SECRET_FIELDS = frozenset(('password','ap_password','wifi_password','token','tcp_token','session_token',
    'pairing_code','host_key','owner_key','authorization','nonce','credential','secret','api_key','bearer_token'))
REDACTIONS = frozenset(('<redacted>','redacted','unavailable','not supplied','off','disabled','none','false','null'))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def equivalent(old,new):
    return new == old or b'\0' not in old and new.replace(b'\r\n',b'\n') == old.replace(b'\r\n',b'\n')


def private_name(name):
    path = Path(name.replace('\\','/'))
    parts = [part.lower() for part in path.parts]
    if any(part in ('userdata','backups','.venv','__pycache__','.git','.aws','.env','logs') for part in parts):
        return True
    if path.suffix.lower() in ('.key','.pem','.pfx','.p12') or path.name.lower().startswith('.env'):
        return True
    return bool(re.search(r'(nvs|littlefs|spiffs|flash[-_]?dump|raw[-_]?flash).*\.(bin|img|hex)$',path.name,re.I))


def credential_findings(value,file,path='$'):
    """Return relative file/field locations only; never include suspected values."""
    found = []
    if isinstance(value,dict):
        for key,item in value.items():
            field = path + '.' + key
            if key.lower().replace('-','_') in SECRET_FIELDS and isinstance(item,str) and item.strip() and item.strip().lower() not in REDACTIONS:
                found.append({'file':file,'field':field})
            found.extend(credential_findings(item,file,field))
    elif isinstance(value,list):
        for index,item in enumerate(value):
            found.extend(credential_findings(item,file,path+'['+str(index)+']'))
    return found


def unique_json(text):
    def unique(pairs):
        result = {}
        for key,value in pairs:
            if key in result:
                raise ValueError('Duplicate public-evidence JSON key')
            result[key] = value
        return result
    return json.loads(text,object_pairs_hook=unique)


def function(text,start,end):
    return text[text.index(start):text.index(end,text.index(start))].replace('\r\n','\n')


def without_geometry_guards(text):
    """Remove explicit new-kind statements for an exact 1.1-path source comparison.

    This finite source audit is supplemented by physical golden outputs. It is not
    a formal proof of C++ semantics. Current guards have no string literals/braces
    in comments; reject uncertain forms instead of treating them as equivalent.
    """
    pattern = re.compile(r'(?m)^[ \t]*if\(p\.kind>=7\)')
    while match := pattern.search(text):
        index = match.end()
        if text[index:index+1] == '{':
            depth = 1
            end = index+1
            while end < len(text) and depth:
                depth += (text[end] == '{') - (text[end] == '}')
                end += 1
            if depth:
                raise ValueError('Unbalanced geometry guard')
            if text[end:end+1] == '\n':
                end += 1
        else:
            end = text.index('\n',index)+1
        text = text[:match.start()] + text[end:]
    return text


def pf11_shader(text):
    """Project only the documented new-kind branches onto the unchanged PF11 path.

    The temporary tex alias is folded only in its exact one-call/add form. Any
    unguarded texture change, altered lighting constant or other shader edit
    remains visible to the final exact comparison with the baseline function.
    """
    text = text[text.index('uint8_t pixel('):].replace('\r\n','\n')
    text = without_geometry_guards(text)
    text = text.replace(' int glint=0;int tex=texture(p,c.mat,x,y,glint);\n shade+=tex;',
                        ' int glint=0;shade+=texture(p,c.mat,x,y,glint);')
    return text.replace('(p.kind>=7?4500:9000)','9000')


def audit(root,label):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}',label):
        raise ValueError('Use a fresh alphanumeric/hyphen/underscore evidence label')
    root = Path(root).resolve()
    directory = root/'data/phase20'
    output = directory/('audit-'+label+'.json')
    if output.exists():
        raise FileExistsError('Audit evidence already exists; choose a fresh label')
    checks = []
    def check(name,passed,**detail):
        checks.append({'name':name,'status':'passed' if passed else 'failed',**detail})
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL)
    baseline = git('rev-parse',BASELINE+'^{commit}').decode('ascii').strip()
    names = git('ls-tree','-r','--name-only','-z',baseline).decode('utf-8').split('\0')
    names = [name for name in names if name]
    preserved = 0
    batch = subprocess.Popen(['git','cat-file','--batch'],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        for name in names:
            if name in ALLOWED:
                continue
            batch.stdin.write((baseline+':'+name+'\n').encode('utf-8'))
            batch.stdin.flush()
            header = batch.stdout.readline().split()
            if len(header) != 3 or header[1] != b'blob':
                check('preserved:'+name,False,reason='Baseline blob unavailable')
                continue
            original = batch.stdout.read(int(header[2]))
            if batch.stdout.read(1) != b'\n':
                raise ValueError('Invalid Git object stream')
            path = root/name
            check('preserved:'+name,path.is_file() and equivalent(original,path.read_bytes()))
            preserved += 1
    finally:
        batch.stdin.close()
        batch.wait(timeout=15)

    # Allowlist means named baseline files may change, not that all changes are safe.
    # New public files are checked separately; original data/recovery stay protected.
    original = git('show',baseline+':firmware/core/pixelforge.cpp').decode('utf-8')
    current = (root/'firmware/core/pixelforge.cpp').read_text(encoding='utf-8')
    check('original_33_generator_body_exact',function(original,'uint8_t generate(','bool writeImage(') == function(current,'uint8_t generate(','bool writeImage('))
    original = git('show',baseline+':firmware/core/pixel_advanced.cpp').decode('utf-8')
    current = (root/'firmware/core/pixel_advanced.cpp').read_text(encoding='utf-8')
    check('PF11_semantic_geometry_exact_after_new_kind_dispatch',
          function(original,'Surface scene(','// Distinct material') == without_geometry_guards(function(current,'Surface scene(','// Distinct material')))
    check('PF11_material_texture_function_exact',
          function(original,'int texture(','bool valid(') == function(current,'int texture(','bool valid('))
    palette = function(current,'void palette(','uint8_t pixel(')
    palette = palette.replace('  static const int studioTones[]={38,58,80,106,130};\n','')
    palette = palette.replace('(p.kind>=7?studioTones[s]:40+s*28)','(40+s*28)')
    check('PF11_palette_exact_after_new_kind_tone_selection',function(original,'void palette(','uint8_t pixel(') == palette)
    pixels = pf11_shader(current)
    check('PF11_pixel_shader_exact_after_explicit_new_kind_guards',original[original.index('uint8_t pixel('):].replace('\r\n','\n') == pixels)

    cache_record = unique_json((root/'builds/core/compiler-cache.json').read_text(encoding='utf-8'))
    cache = Path(cache_record['path'])/'sketch'
    compiled_count = 0
    for path in sorted((root/'firmware/core').iterdir()):
        if path.suffix not in ('.h','.cpp'):
            continue
        built = cache/path.name
        candidate = built.read_bytes().replace(b'\r\n',b'\n') if built.is_file() else b''
        if candidate.startswith(b'#line 1 '):
            candidate = candidate.split(b'\n',1)[1]
        check('compiled_source:'+path.name,candidate == path.read_bytes().replace(b'\r\n',b'\n'))
        compiled_count += 1

    release = root/'releases/1.0.0-rc.1'
    manifest = unique_json((release/'release-manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['artifacts']:
        path = (release/entry['file']).resolve()
        check('preserved_1.0_artifact:'+entry['file'],path.is_relative_to(release.resolve()) and path.is_file() and path.stat().st_size == entry['size'] and digest(path) == entry['sha256'])
    # The 1.1 component/manifest bytes are already included in the baseline loop.
    recovery_names = [name for name in names if name.startswith('recovery/phase11/')]
    check('phase11_recovery_in_protected_baseline',len(recovery_names) == 5)

    staged = [name for name in git('diff','--cached','--name-only','--diff-filter=ACMR','-z').decode('utf-8').split('\0') if name]
    untracked = [name for name in git('ls-files','--others','--exclude-standard','-z').decode('utf-8').split('\0') if name]
    suspicious = sorted({name for name in staged+untracked if private_name(name)})
    check('no_private_payload_names_staged_or_untracked',not suspicious,findings=suspicious)

    findings = []
    json_files = 0
    for path in sorted(directory.rglob('*.json')):
        if path == output:
            continue
        relative = path.relative_to(directory).as_posix()
        inside = path.resolve().is_relative_to(directory.resolve())
        check('public_JSON_within_directory:'+relative,inside)
        if not inside:
            continue
        try:
            if path.stat().st_size > 16*1024*1024:
                raise ValueError('Public JSON exceeds audit bound')
            value = unique_json(path.read_text(encoding='utf-8'))
            findings.extend(credential_findings(value,relative))
            json_files += 1
        except (ValueError,UnicodeError,OSError,RecursionError) as error:
            check('public_JSON_parse:'+relative,False,reason=type(error).__name__)
    jsonl_files = jsonl_records = 0
    for path in sorted(directory.rglob('*.jsonl')):
        relative = path.relative_to(directory).as_posix()
        try:
            if not path.resolve().is_relative_to(directory.resolve()) or path.stat().st_size > 16*1024*1024:
                raise ValueError('Public JSONL exceeds audit bounds')
            with path.open(encoding='utf-8') as stream:
                for number,line in enumerate(stream,1):
                    if not line.strip():continue
                    value=unique_json(line)
                    findings.extend(credential_findings(value,relative+'#'+str(number)))
                    jsonl_records+=1
            jsonl_files+=1
        except (ValueError,UnicodeError,OSError,RecursionError) as error:
            check('public_JSONL_parse:'+relative,False,reason=type(error).__name__)
    check('known_credential_fields_redacted',not findings)

    counts = {status:sum(row['status'] == status for row in checks) for status in ('passed','failed')}
    app = root/'builds/core/core.ino.bin'
    record = {'role':__doc__.splitlines()[0], 'utc':datetime.now(timezone.utc).isoformat(),
        'baseline':baseline,'source_head':git('rev-parse','HEAD').decode('ascii').strip(),
        'allowed_baseline_changes':sorted(ALLOWED),'counts':counts,'tests':checks,
        'compiled_cpp_files':compiled_count,'protected_files_compared':preserved,
        'candidate_image':{'bytes':app.stat().st_size,'sha256':digest(app)} if app.is_file() else None,
        'private_name_scan':{'staged_names':len(staged),'untracked_names':len(untracked)},
        'credential_files':json_files,'credential_JSONL_files':jsonl_files,'credential_JSONL_records':jsonl_records,'credential_findings':findings,
        'scope':'Protected baseline files exact or text newline-equivalent, original generators/guarded PF11 source paths, compiler-cache C++ and preserved release digests. Scan only public data/phase20 JSON/JSONL known credential field names and new/staged private payload names; not universal secret detection. Does not establish physical tests or release acceptance.'}
    directory.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8') as stream:
        json.dump(record,stream,indent=2)
        stream.write('\n')
    print(json.dumps({'report':output.relative_to(root).as_posix(),'counts':counts,'credential_files':json_files,'credential_findings':len(findings)}))
    return 0 if not counts['failed'] else 1


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python tools/studio20_audit.py <fresh-label>')
    audit_root = Path(__file__).resolve().parents[1]
    audit_label = sys.argv[1]
    try:
        result = audit(audit_root,audit_label)
    except FileExistsError:
        raise SystemExit('Audit evidence already exists; use a fresh label')
    except Exception as error:
        # Keep a failed setup/source-check record without exposing arbitrary payloads.
        if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}',audit_label):
            failure = audit_root/'data/phase20'/('audit-'+audit_label+'.json')
            failure.parent.mkdir(parents=True,exist_ok=True)
            if not failure.exists():
                with failure.open('x',encoding='utf-8') as stream:
                    json.dump({'role':__doc__.splitlines()[0],'baseline':BASELINE,
                        'status':'failed','counts':{'passed':0,'failed':1},
                        'error_type':type(error).__name__,
                        'scope':'Audit did not complete; no preservation/source/credential success is certified'},stream,indent=2)
                    stream.write('\n')
        raise SystemExit('Audit could not complete: '+type(error).__name__)
    raise SystemExit(result)
