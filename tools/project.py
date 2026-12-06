"""Reproducible local build/install operations; never issues erase-flash."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def run(args, log):
    path = ROOT / 'logs' / log
    path.parent.mkdir(exist_ok=True)
    with path.open('w', encoding='utf-8') as stream:
        stream.write(json.dumps([str(a) for a in args]) + '\n')
        stream.flush()
        process = subprocess.Popen([str(a) for a in args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        for line in process.stdout:
            print(line, end='', flush=True)
            stream.write(line)
            stream.flush()
        if process.wait():
            raise RuntimeError(f'Command failed; see {path}')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['build', 'upload', 'initialize-filesystem'])
    parser.add_argument('--port')
    args = parser.parse_args()
    config = json.loads((ROOT / 'configs/diagnostic.json').read_text())
    local = Path(os.environ.get('LOCALAPPDATA', r'C:\Users\yev\AppData\Local'))
    cli = local / 'Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
    if not cli.exists():
        cli = shutil.which('arduino-cli')
    if not cli:
        raise RuntimeError('Arduino CLI not found')
    build = ROOT / 'builds/diagnostic'
    sketch = ROOT / 'firmware/diagnostic'
    if args.action == 'build':
        inventory = json.loads(subprocess.check_output([str(cli), 'core', 'list', '--format', 'json'], text=True))
        if not any(p['id'] == 'esp32:esp32' and p.get('installed_version') == config['core_version'] for p in inventory['platforms']):
            raise RuntimeError('Required ESP32 core 4.0.0 not installed')
        build.mkdir(parents=True, exist_ok=True)
        # Some Windows protection profiles deny compiler writes under Documents.
        # Compile in the user temp directory, then copy the reviewable artifacts.
        temporary = Path(tempfile.mkdtemp(prefix='esp-os-phase01-'))
        print(f'Compiler working directory: {temporary}', flush=True)
        run([cli, 'compile', '--fqbn', config['fqbn'], '--build-property', f"upload.maximum_size={config['application_max_bytes']}", '--build-path', temporary, sketch], 'compile.txt')
        for artifact in temporary.glob('*'):
            if artifact.is_file():
                shutil.copy2(artifact, build / artifact.name)
        if (build / 'diagnostic.ino.bin').stat().st_size > config['application_max_bytes']:
            raise RuntimeError('Application does not fit partition')
        # Arduino's flasher mutates *_flashed.bin as an upload optimization cache.
        # It is not a release image and must not enter the immutable manifest.
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in build.glob('*.bin') if not p.name.endswith('_flashed.bin')}
        (build / 'sha256.json').write_text(json.dumps(hashes, indent=2))
        sources = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sketch.iterdir() if p.is_file()}
        sources['configs/diagnostic.json'] = hashlib.sha256((ROOT/'configs/diagnostic.json').read_bytes()).hexdigest()
        (build / 'source-sha256.json').write_text(json.dumps(sources, indent=2))
    else:
        from hardware_diagnostic import detect_port
        port = args.port or detect_port()
        if args.action == 'upload':
            run([cli, 'upload', '--fqbn', config['fqbn'], '--port', port, '--input-dir', build, sketch], 'upload.txt')
        else:
            empty = ROOT / 'builds/empty-littlefs'
            empty.mkdir(parents=True, exist_ok=True)
            if list(empty.iterdir()):
                raise RuntimeError('Image source directory must be empty')
            image = ROOT / 'builds/littlefs.bin'
            temporary_image = Path(tempfile.mkdtemp(prefix='esp-os-littlefs-')) / 'littlefs.bin'
            maker = local / 'Arduino15/packages/esp32/tools/mklittlefs/4.0.2-db0513a/mklittlefs.exe'
            run([maker, '-c', empty, '-b', '4096', '-p', '256', '-s', str(config['filesystem_size']), temporary_image], 'filesystem-image.txt')
            shutil.copy2(temporary_image, image)
            run([sys.executable, '-m', 'esptool', '--chip', 'esp32', '--port', port, '--baud', '460800', 'write-flash', config['filesystem_offset'], image], 'filesystem-init.txt')

if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
