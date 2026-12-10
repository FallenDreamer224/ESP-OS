"""Embed the local, dependency-free controller in program Flash."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def generate(check=False):
    folder = ROOT / 'firmware/core'
    header = '#pragma once\n#include <Arduino.h>\nnamespace os {\n'
    for suffix, symbol in [('html', 'remoteHTML'), ('css', 'remoteCSS'), ('js', 'remoteJS')]:
        content = (folder / 'remote_web' / ('controller.' + suffix)).read_text(encoding='utf-8')
        if ')ESP07"' in content:
            raise ValueError('Asset conflicts with C++ raw-string delimiter')
        header += 'const char ' + symbol + '[] PROGMEM=R"ESP07(' + content + ')ESP07";\n'
    header += '}\n'
    target = folder / 'remote_assets.h'
    same = target.exists() and target.read_text(encoding='utf-8') == header
    if check and not same:
        raise RuntimeError('Generated assets drifted; rebuild and physically validate firmware')
    if not check and not same:
        target.write_text(header, encoding='utf-8')
    return same

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    generate(parser.parse_args().check)
