"""Bounded host pixel documents; embedded source bytes are retained unchanged.

Projects contain inert JSON and embedded PNG data only, never filenames to open,
scripts, pickle, or an archive whose members could escape a destination folder.
"""
from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import base64
import hashlib
import json
import re

from PIL import Image, ImageChops, ImageDraw

MAX_SIDE = 1024
MAX_PIXELS = 1024 * 1024
MAX_LAYERS = 12
MAX_PROJECT_BYTES = 32 * 1024 * 1024
UNDO_BYTES = 64 * 1024 * 1024
MAX_UNDO = 32


def _dimensions(width, height):
    if type(width) is not int or type(height) is not int or not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE and width * height <= MAX_PIXELS):
        raise ValueError('Canvas must be 1–1024 pixels per side and at most 1,048,576 pixels')


def _json_safe(value):
    """Roundtrip ensures metadata has finite, non-executable JSON values."""
    text = json.dumps(value, allow_nan=False, ensure_ascii=True)
    if len(text) > 256 * 1024:
        raise ValueError('Metadata exceeds 256 KiB')
    return json.loads(text)


def _read_bounded(path, limit):
    with Path(path).open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('File exceeds the supported size limit')
    return data


def _color(value):
    if isinstance(value, str) and re.fullmatch(r'#?[0-9a-fA-F]{6}', value):
        value = value.lstrip('#')
        return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))
    if isinstance(value, (list, tuple)) and len(value) == 3 and all(type(v) is int and 0 <= v <= 255 for v in value):
        return tuple(value)
    raise ValueError('Expected an RGB color')


def parse_palette(text, kind='hex'):
    """Read GPL, six-digit HEX text, or JSON RGB/#RRGGBB arrays."""
    if len(text) > 65536:
        raise ValueError('Palette text exceeds 64 KiB')
    if kind == 'json':
        rows = json.loads(text, parse_constant=lambda v: (_ for _ in ()).throw(ValueError('Non-finite JSON')))
        if isinstance(rows, dict):
            rows = rows.get('colors')
        if not isinstance(rows, list):
            raise ValueError('JSON palette must contain a colors array')
        colors = [_color(row) for row in rows]
    elif kind == 'gpl':
        lines = text.splitlines()
        if not lines or lines[0].strip() != 'GIMP Palette':
            raise ValueError('Missing GIMP Palette header')
        colors = []
        for line in lines[1:]:
            line = line.strip()
            if not line or line.startswith(('#', 'Name:', 'Columns:')):
                continue
            parts = line.split()
            if len(parts) < 3 or any(not v.isdecimal() for v in parts[:3]):
                raise ValueError('Invalid GPL color row')
            colors.append(_color(tuple(map(int, parts[:3]))))
    elif kind == 'hex':
        colors = [_color(line.strip()) for line in text.splitlines() if line.strip()]
    else:
        raise ValueError('Unsupported palette format')
    if not 1 <= len(colors) <= 256:
        raise ValueError('Palette must contain 1–256 colors')
    return colors


def palette_text(colors, kind='hex'):
    colors = [_color(c) for c in colors]
    if not 1 <= len(colors) <= 256:
        raise ValueError('Palette must contain 1–256 colors')
    if kind == 'json':
        return json.dumps({'format': 'esp-os-host-palette-v1', 'colors': colors}, indent=2) + '\n'
    if kind == 'gpl':
        return 'GIMP Palette\nName: PixelForge Host Palette\nColumns: 8\n#\n' + ''.join(f'{r:3} {g:3} {b:3}\n' for r, g, b in colors)
    if kind == 'hex':
        return ''.join('#%02x%02x%02x\n' % c for c in colors)
    raise ValueError('Unsupported palette format')


def load_palette(path):
    path = Path(path)
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('Palette file exceeds 1 MiB')
    if path.suffix.lower() == '.png':
        with Image.open(path) as im:
            if im.format != 'PNG' or im.width * im.height > 256 or min(im.size) != 1:
                raise ValueError('PNG palette must be a strip with at most 256 colors')
            return list(im.convert('RGB').getdata())
    kind = {'.gpl': 'gpl', '.json': 'json', '.hex': 'hex', '.txt': 'hex'}.get(path.suffix.lower())
    if kind is None:
        raise ValueError('Use GPL, HEX/TXT, JSON, or a PNG palette strip')
    return parse_palette(_read_bounded(path, 65536).decode('utf-8'), kind)


def extract_palette(image, count=32):
    if type(count) is not int or not 2 <= count <= 256:
        raise ValueError('Palette extraction supports 2–256 colors')
    _dimensions(*image.size)
    rgba = image.convert('RGBA')
    opaque = [p[:3] for p in rgba.getdata() if p[3] > 0]
    if not opaque:
        return [(0, 0, 0)]
    # Bounded deterministic Pillow median-cut; transparent RGB cannot pollute it.
    sample = Image.new('RGB', (len(opaque), 1))
    sample.putdata(opaque)
    quantized = sample.quantize(colors=count, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    used = sorted(quantized.getcolors(), key=lambda pair: (-pair[0], pair[1]))
    palette = quantized.getpalette()
    return [tuple(palette[index * 3:index * 3 + 3]) for _, index in used]


def remap_palette(image, colors):
    colors = [_color(c) for c in colors]
    if not 1 <= len(colors) <= 256:
        raise ValueError('Palette must contain 1–256 colors')
    rgba = image.convert('RGBA')
    target = Image.new('P', (1, 1))
    # Repeating an actual palette color avoids introducing an unrequested black.
    padded = colors + [colors[-1]] * (256 - len(colors))
    target.putpalette([v for rgb in padded for v in rgb])
    result = rgba.convert('RGB').quantize(palette=target, dither=Image.Dither.NONE).convert('RGBA')
    result.putalpha(rgba.getchannel('A'))
    return result


def palette_stats(colors):
    colors = [_color(c) for c in colors]
    if not colors:
        raise ValueError('Palette is empty')
    def luminance(c):
        linear = [(v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c]
        return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]
    values = [luminance(c) for c in colors]
    return {'colors': len(colors), 'duplicates': len(colors) - len(set(colors)), 'max_contrast': (max(values) + .05) / (min(values) + .05)}


@dataclass
class Layer:
    name: str
    image: Image.Image
    visible: bool = True
    locked: bool = False
    opacity: int = 255
    blend: str = 'normal'
    origin: str = 'Host manual editing'

    def clone(self):
        return Layer(self.name, self.image.copy(), self.visible, self.locked, self.opacity, self.blend, self.origin)


class PixelDocument:
    """RGBA working layers plus an immutable, content-checked embedded source."""
    BLENDS = ('normal', 'multiply', 'screen', 'add', 'darken', 'lighten')

    def __init__(self, width=64, height=64):
        _dimensions(width, height)
        self.width, self.height = width, height
        self.layers = [Layer('Paint', Image.new('RGBA', (width, height)))]
        self.active = 0
        self.source = None
        self.palette = [(0, 0, 0), (255, 255, 255)]
        self.palette_locked = False
        self.selection = None
        self._undo, self._redo = [], []

    @classmethod
    def from_frame(cls, frame):
        metadata = _json_safe(frame['metadata'])
        p = metadata['parameters']
        if metadata.get('origin') != 'ESP32':
            raise ValueError('Expected an explicitly identified ESP32 source frame')
        width, height = p['width'], p.get('height', p['width'])
        doc = cls(width, height)
        pixels, palette = bytes(frame['pixels']), bytes(frame['palette'])
        if len(pixels) != width * height or len(palette) % 3 or not 2 <= len(palette) // 3 <= 256 or any(i >= len(palette) // 3 for i in pixels):
            raise ValueError('Invalid source indexed data')
        indexed = Image.frombytes('P', (width, height), pixels)
        indexed.putpalette(palette + bytes(768 - len(palette)))
        if p.get('transparent'):
            indexed.info['transparency'] = 0
        doc.source = {'pixels': base64.b64encode(pixels).decode('ascii'), 'palette': base64.b64encode(palette).decode('ascii'), 'metadata': metadata, 'width': width, 'height': height,
                      'sha256': hashlib.sha256(width.to_bytes(4, 'little') + height.to_bytes(4, 'little') + pixels + palette).hexdigest()}
        doc.layers = [Layer('Original ESP32 source', indexed.convert('RGBA'), locked=True, origin='ESP32 generated indexed source'), Layer('Manual edits', Image.new('RGBA', (width, height)))]
        doc.active = 1
        doc.palette = [tuple(palette[i:i+3]) for i in range(0, len(palette), 3)]
        return doc

    @property
    def size(self):
        return self.width, self.height

    @property
    def provenance(self):
        return 'Hybrid: ESP32 source + Windows layers/composition' if self.source else 'Host: Windows manual pixels/composition'

    def _snapshot(self):
        return ([l.clone() for l in self.layers], self.active, list(self.palette), self.palette_locked, self.selection)

    def _snapshot_bytes(self, snapshot):
        return len(snapshot[0]) * self.width * self.height * 4

    def checkpoint(self):
        state = self._snapshot()
        self._undo.append(state)
        self._redo.clear()
        while self._undo and (len(self._undo) > MAX_UNDO or sum(self._snapshot_bytes(s) for s in self._undo) > UNDO_BYTES):
            self._undo.pop(0)

    def _restore(self, states, other):
        if not states:
            return False
        other.append(self._snapshot())
        self.layers, self.active, self.palette, self.palette_locked, self.selection = states.pop()
        # Preserve the newest reverse step where it fits. Layer additions/removals
        # change snapshot sizes, so trimming only `other` can leave an oversized
        # combined history when it contains a single large snapshot. Drop oldest
        # history from both directions, then even that reverse step if necessary.
        while sum(self._snapshot_bytes(s) for s in self._undo+self._redo)>UNDO_BYTES:
            if len(other)>1:
                other.pop(0)
            elif states:
                states.pop(0)
            elif other:
                other.pop(0)
            else:
                break
        return True

    def undo(self):
        return self._restore(self._undo, self._redo)

    def redo(self):
        return self._restore(self._redo, self._undo)

    def composite(self):
        result = Image.new('RGBA', self.size)
        for layer in self.layers:
            if not layer.visible or not layer.opacity:
                continue
            top = layer.image.copy()
            if layer.opacity != 255:
                top.putalpha(top.getchannel('A').point(lambda a: a * layer.opacity // 255))
            if layer.blend != 'normal':
                # W3C-style separable blend with source-over alpha. The blended
                # source interpolates with original source where backdrop is clear.
                funcs = {'multiply': ImageChops.multiply, 'screen': ImageChops.screen, 'add': ImageChops.add, 'darken': ImageChops.darker, 'lighten': ImageChops.lighter}
                mixed = funcs[layer.blend](result.convert('RGB'), top.convert('RGB'))
                colors = Image.composite(mixed, top.convert('RGB'), result.getchannel('A')).convert('RGBA')
                colors.putalpha(top.getchannel('A'))
                top = colors
            result = Image.alpha_composite(result, top)
        return result

    def editable(self):
        layer = self.layers[self.active]
        if layer.locked:
            raise ValueError('Layer is locked; add or select a manual layer')
        return layer

    def add_layer(self, name='New layer'):
        if len(self.layers) >= MAX_LAYERS:
            raise ValueError('Layer limit: 12')
        self.checkpoint()
        self.layers.append(Layer(str(name)[:80], Image.new('RGBA', self.size)))
        self.active = len(self.layers) - 1

    def duplicate_layer(self):
        if len(self.layers) >= MAX_LAYERS:
            raise ValueError('Layer limit: 12')
        self.checkpoint()
        layer = self.layers[self.active].clone()
        layer.name = (layer.name + ' copy')[:80]
        layer.locked = False
        layer.origin = 'Host duplicate of ' + layer.origin[:100]
        self.layers.insert(self.active + 1, layer)
        self.active += 1

    def delete_layer(self):
        if len(self.layers) == 1:
            raise ValueError('Keep at least one layer')
        if self.layers[self.active].origin == 'ESP32 generated indexed source':
            raise ValueError('Original source layer is preserved; hide it instead')
        self.checkpoint()
        self.layers.pop(self.active)
        self.active = min(self.active, len(self.layers) - 1)

    def move_layer(self, delta):
        index = self.active + delta
        if not 0 <= index < len(self.layers):
            return
        self.checkpoint()
        self.layers[self.active], self.layers[index] = self.layers[index], self.layers[self.active]
        self.active = index

    def set_layer(self, **changes):
        if any(k not in {'name', 'visible', 'locked', 'opacity', 'blend'} for k in changes):
            raise ValueError('Unknown layer property')
        if 'opacity' in changes and (type(changes['opacity']) is not int or not 0 <= changes['opacity'] <= 255):
            raise ValueError('Opacity must be 0–255')
        if any(type(changes[k]) is not bool for k in ('locked','visible') if k in changes):
            raise ValueError('Visibility and lock state must be Boolean')
        if 'blend' in changes and changes['blend'] not in self.BLENDS:
            raise ValueError('Unsupported blend')
        if 'name' in changes:
            changes['name'] = str(changes['name'])[:80]
        if self.layers[self.active].origin == 'ESP32 generated indexed source' and changes.get('locked') is False:
            raise ValueError('Original ESP32 source stays locked; duplicate to edit')
        self.checkpoint()
        for key, value in changes.items():
            setattr(self.layers[self.active], key, value)

    def paint(self, tool, start, end=None, color=(255,255,255,255), brush=1, checkpoint=True):
        if tool not in {'pencil', 'eraser', 'fill', 'line', 'rectangle', 'ellipse'}:
            raise ValueError('Unsupported drawing tool')
        if type(brush) is not int or not 1 <= brush <= 16:
            raise ValueError('Brush must be 1–16 pixels')
        layer = self.editable()
        if len(start)!=2 or any(type(v) is not int for v in start) or end is not None and (len(end)!=2 or any(type(v) is not int for v in end)):
            raise ValueError('Drawing coordinates must be integer pairs')
        x, y = start
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        if len(color) != 4 or any(type(v) is not int or not 0 <= v <= 255 for v in color):
            raise ValueError('Invalid RGBA color')
        if checkpoint:
            self.checkpoint()
        if tool == 'fill':
            ImageDraw.floodfill(layer.image, (x, y), tuple(color))
            return
        color = (0,0,0,0) if tool == 'eraser' else tuple(color)
        end = end or start
        end = (max(0, min(self.width - 1, end[0])), max(0, min(self.height - 1, end[1])))
        draw = ImageDraw.Draw(layer.image)
        if tool in {'line','pencil','eraser'}:
            draw.line([start, end], fill=color, width=brush)
            radius = (brush - 1) // 2
            if brush > 1:
                for px,py in [start,end]:
                    draw.rectangle((px-radius,py-radius,px-radius+brush-1,py-radius+brush-1), fill=color)
        else:
            box = (min(x,end[0]), min(y,end[1]), max(x,end[0]), max(y,end[1]))
            getattr(draw, tool)(box, outline=color, width=brush)

    def select(self, start, end):
        x0, x1 = sorted((max(0,min(self.width-1,start[0])), max(0,min(self.width-1,end[0]))))
        y0, y1 = sorted((max(0,min(self.height-1,start[1])), max(0,min(self.height-1,end[1]))))
        self.selection = (x0,y0,x1+1,y1+1)

    def transform_layer(self, action):
        layer = self.editable()
        if action not in ('flip horizontal','flip vertical','rotate 180','clear selection'):
            raise ValueError('Unsupported layer transform')
        self.checkpoint()
        box = self.selection or (0,0,self.width,self.height)
        part = layer.image.crop(box)
        if action == 'clear selection':
            part = Image.new('RGBA', part.size)
        else:
            op = {'flip horizontal': Image.Transpose.FLIP_LEFT_RIGHT, 'flip vertical': Image.Transpose.FLIP_TOP_BOTTOM, 'rotate 180': Image.Transpose.ROTATE_180}[action]
            part = part.transpose(op)
        layer.image.paste(part, box[:2])

    def move_selection(self, dx, dy):
        layer = self.editable()
        if type(dx) is not int or type(dy) is not int or abs(dx)>MAX_SIDE or abs(dy)>MAX_SIDE:
            raise ValueError('Selection displacement must be integers within ±1024')
        if self.selection is None:
            raise ValueError('Select a rectangle first')
        self.checkpoint()
        box = self.selection
        part = layer.image.crop(box)
        layer.image.paste((0,0,0,0), box)
        layer.image.paste(part, (box[0]+dx,box[1]+dy))
        self.selection = None

    def apply_palette(self, colors):
        layer = self.editable()
        if self.palette_locked:
            raise ValueError('Palette is locked')
        colors = [_color(c) for c in colors]
        mapped = remap_palette(layer.image, colors)
        self.checkpoint()
        layer.image = mapped
        self.palette = colors

    def replace_color(self, old, new):
        layer = self.editable()
        old, new = _color(old), _color(new)
        self.checkpoint()
        layer.image.putdata([(*new, p[3]) if p[:3] == old else p for p in layer.image.getdata()])

    def to_dict(self):
        layers = []
        for layer in self.layers:
            stream = BytesIO()
            layer.image.save(stream, format='PNG')
            raw = stream.getvalue()
            layers.append({'name':layer.name,'visible':layer.visible,'locked':layer.locked,'opacity':layer.opacity,'blend':layer.blend,'origin':layer.origin,'png':base64.b64encode(raw).decode('ascii'),'sha256':hashlib.sha256(raw).hexdigest()})
        return {'format':'esp-os-pixelforge-project','version':1,'width':self.width,'height':self.height,'active':self.active,'source':self.source,'layers':layers,'palette':self.palette,'palette_locked':self.palette_locked,'processing':self.provenance}

    def save(self, path):
        raw = json.dumps(self.to_dict(), allow_nan=False, ensure_ascii=True, separators=(',',':')).encode('utf-8')
        if len(raw) > MAX_PROJECT_BYTES:
            raise ValueError('Project exceeds 32 MiB')
        path = Path(path)
        temporary = path.with_name(path.name+'.tmp')
        created = False
        try:
            with temporary.open('xb') as stream:
                created = True
                stream.write(raw)
            temporary.replace(path)
        finally:
            if created and temporary.exists():
                temporary.unlink()

    @classmethod
    def load(cls, path):
        path = Path(path)
        if path.stat().st_size > MAX_PROJECT_BYTES:
            raise ValueError('Project exceeds 32 MiB')
        def unique(pairs):
            result={}
            for key,value in pairs:
                if key in result:
                    raise ValueError('Duplicate JSON key')
                result[key]=value
            return result
        data = json.loads(_read_bounded(path, MAX_PROJECT_BYTES).decode('utf-8'), object_pairs_hook=unique, parse_constant=lambda v: (_ for _ in ()).throw(ValueError('Non-finite JSON')))
        if data.get('format') != 'esp-os-pixelforge-project' or type(data.get('version')) is not int or data['version'] != 1:
            raise ValueError('Unsupported project format/version')
        doc = cls(data['width'], data['height'])
        layers=data['layers']
        if not isinstance(layers,list) or not 1 <= len(layers) <= MAX_LAYERS:
            raise ValueError('Project must contain 1–12 layers')
        candidate=[]
        for row in layers:
            if not isinstance(row,dict) or not isinstance(row.get('name'),str) or len(row['name'])>80 or not isinstance(row.get('origin'),str) or len(row['origin'])>160 or row.get('blend') not in cls.BLENDS or type(row.get('visible')) is not bool or type(row.get('locked')) is not bool or type(row.get('opacity')) is not int or not 0<=row['opacity']<=255:
                raise ValueError('Invalid layer properties')
            raw=base64.b64decode(row['png'],validate=True)
            if len(raw)>MAX_PIXELS*5 or hashlib.sha256(raw).hexdigest()!=row['sha256']:
                raise ValueError('Layer integrity check failed')
            with Image.open(BytesIO(raw)) as im:
                if im.format!='PNG' or im.size!=doc.size or getattr(im,'n_frames',1)!=1:
                    raise ValueError('Layer must be a canvas-sized static PNG')
                image=im.convert('RGBA')
            candidate.append(Layer(row['name'],image,row['visible'],row['locked'],row['opacity'],row['blend'],row['origin']))
        if type(data['active']) is not int or not 0<=data['active']<len(candidate) or type(data.get('palette_locked')) is not bool:
            raise ValueError('Invalid active layer/palette state')
        palette=[_color(c) for c in data['palette']]
        if not 1<=len(palette)<=256:
            raise ValueError('Invalid palette length')
        source=data.get('source')
        if source is not None:
            _dimensions(source['width'],source['height'])
            pixels=base64.b64decode(source['pixels'],validate=True)
            colors=base64.b64decode(source['palette'],validate=True)
            width,height=source['width'],source['height']
            if len(pixels)!=width*height or len(colors)%3 or not 2<=len(colors)//3<=256 or any(p>=len(colors)//3 for p in pixels):
                raise ValueError('Invalid original indexed source')
            digest=hashlib.sha256(width.to_bytes(4,'little')+height.to_bytes(4,'little')+pixels+colors).hexdigest()
            if digest!=source.get('sha256'):
                raise ValueError('Original source integrity check failed')
            source['metadata']=_json_safe(source['metadata'])
            parameters=source['metadata'].get('parameters',{})
            if source['metadata'].get('origin')!='ESP32' or parameters.get('width')!=width or parameters.get('height',width)!=height:
                raise ValueError('Source descriptor dimensions/provenance do not match')
            # The original bytes are authoritative, not an editable layer's label.
            original=Image.frombytes('P',(width,height),pixels)
            original.putpalette(colors+bytes(768-len(colors)))
            if source['metadata'].get('parameters',{}).get('transparent'):
                original.info['transparency']=0
            original=original.convert('RGBA')
            matches=[l for l in candidate if l.origin=='ESP32 generated indexed source']
            if len(matches)!=1 or not matches[0].locked or matches[0].image.size!=original.size or matches[0].image.tobytes()!=original.tobytes():
                raise ValueError('Original source layer was changed')
        elif any(l.origin=='ESP32 generated indexed source' for l in candidate):
            raise ValueError('Missing original embedded source')
        doc.layers,doc.active,doc.palette,doc.palette_locked,doc.source=candidate,data['active'],palette,data['palette_locked'],source
        return doc

    def export_png(self, path):
        self.composite().save(path, format='PNG')
        meta={'format':'esp-os-host-composition-v1','processing':self.provenance,'width':self.width,'height':self.height,'source':self.source,'layers':[{'name':l.name,'origin':l.origin,'visible':l.visible,'opacity':l.opacity,'blend':l.blend} for l in self.layers]}
        Path(path).with_suffix('.json').write_text(json.dumps(meta,indent=2,allow_nan=False),encoding='utf-8')
