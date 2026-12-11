"""Inert PixelForge asset descriptions and deterministic host-side design planning.

This module never renders pixels, opens a serial port, or executes imported code.
Descriptions are whole assets; crop coordinates are normalized out of identity.
"""
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import random
import re

from .advanced import AdvancedConfig, MATERIALS

FORMAT = 'esp-os-pixel-asset'
VERSION = 2
MAX_DOCUMENT_BYTES = 32768
SUBTYPES = (
    ('Warrior', 'Mage', 'Elf', 'Orc', 'Robot', 'Astronaut', 'Slime', 'Fox'),
    ('Sword', 'Axe', 'Staff', 'Shield', 'Helmet'),
    ('Medieval house', 'Sci-fi facility', 'Isometric house'),
    ('Tree', 'Broad-canopy tree', 'Rock'), ('Surface',), ('Diamond',),
    ('Potion', 'Gemstone', 'Coin'),
    ('Timber cottage', 'Research habitat', 'Open greenhouse'),
    ('Reinforced crate', 'Barrel', 'Writing table', 'Control console'),
    ('Knight', 'Robot'),
)
TRAITS = {
    'Structure': ('kind', 'subtype', 'structure', 'semantic', 'symmetry', 'width', 'height'),
    'Materials': ('materialSeed', 'material', 'texture', 'weather'),
    'Decoration': ('decor', 'density'),
    'Palette': ('background', 'edge', 'accent', 'transparent'),
    'Lighting': ('light', 'lightColor', 'intensity', 'ambient', 'shadow'),
    'Style / detail': ('style', 'quality', 'detail', 'outline', 'dither'),
}
_FIELDS = frozenset(asdict(AdvancedConfig()))


def validate_config(config):
    """Validate a complete descriptor without assuming a connected firmware version."""
    if not isinstance(config, dict) or set(config) != _FIELDS:
        raise ValueError('Descriptor requires the exact supported parameter schema')
    if any(type(value) is not int for value in config.values()):
        raise ValueError('Descriptor parameters must be integers, not booleans or text')
    kind, subtype = config['kind'], config['subtype']
    if not 0 <= kind < len(SUBTYPES) or not 0 <= subtype < len(SUBTYPES[kind]):
        raise ValueError('Unsupported asset category or subtype')
    candidate = AdvancedConfig(**config)
    # The Studio catalog extends 1.1. Remaining numeric/wire bounds are unchanged.
    replace(candidate, kind=0, subtype=0).wire()
    result = asdict(candidate)
    result.update(x=0, y=0, bw=min(candidate.width, 128), bh=min(candidate.height, 128))
    return result


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


@dataclass(frozen=True)
class AssetDescriptor:
    """A content-addressed whole-asset specification, not an image or authorization."""
    title: str
    parameters: tuple
    generation: int = 0
    parents: tuple = ()
    renderer: str = 'PF11-v1'

    @classmethod
    def create(cls, config, title='Procedural asset', generation=0, parents=(), renderer=None):
        if isinstance(config, AdvancedConfig):
            config = asdict(config)
        config = validate_config(config)
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 80 or any(ord(c) < 32 for c in title):
            raise ValueError('Asset title must contain 1–80 printable characters')
        if type(generation) is not int or not 0 <= generation <= 1000000:
            raise ValueError('Invalid design generation')
        if not isinstance(parents, (list, tuple)) or len(parents) > 2 or any(not isinstance(p, str) or not re.fullmatch('[0-9a-f]{64}', p) for p in parents):
            raise ValueError('At most two validated parent identities are supported')
        supported_renderer = 'PF11-v1' if config['kind'] <= 6 else 'PF20-geometry-v1'
        renderer = supported_renderer if renderer is None else renderer
        if renderer != supported_renderer:
            raise ValueError('Unsupported renderer version for this asset family')
        return cls(title.strip(), tuple(sorted(config.items())), generation, tuple(parents), renderer)

    @property
    def config(self):
        return dict(self.parameters)

    @property
    def identity(self):
        parameters = {k: v for k, v in self.parameters if k not in ('x', 'y', 'bw', 'bh')}
        return hashlib.sha256(_canonical({'schema': VERSION, 'renderer': self.renderer, 'parameters': parameters})).hexdigest()

    @property
    def structure_identity(self):
        config = self.config
        return hashlib.sha256(_canonical({'renderer': self.renderer, 'structure': {k: config[k] for k in TRAITS['Structure']}})).hexdigest()

    def to_dict(self):
        return {'format': FORMAT, 'schema': VERSION, 'renderer': self.renderer, 'identity': self.identity,
                'title': self.title, 'parameters': self.config,
                'generation': self.generation, 'parents': list(self.parents),
                'planning_location': 'Windows', 'rendering_location': 'ESP32 when explicitly generated'}

    def dumps(self):
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=True) + '\n'

    @classmethod
    def loads(cls, text):
        if not isinstance(text, str) or len(text.encode('utf-8')) > MAX_DOCUMENT_BYTES:
            raise ValueError('Asset descriptor exceeds 32 KiB')
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('Duplicate descriptor key')
                result[key] = value
            return result
        try:
            data = json.loads(text, object_pairs_hook=unique)
        except (RecursionError, json.JSONDecodeError) as error:
            raise ValueError('Invalid descriptor JSON') from error
        expected = {'format', 'schema', 'renderer', 'identity', 'title', 'parameters', 'generation', 'parents', 'planning_location', 'rendering_location'}
        if not isinstance(data, dict) or set(data) != expected or data['format'] != FORMAT or type(data['schema']) is not int or data['schema'] != VERSION:
            raise ValueError('Unsupported asset descriptor format/schema')
        result = cls.create(data['parameters'], data['title'], data['generation'], data['parents'], data['renderer'])
        if data['identity'] != result.identity or data['planning_location'] != 'Windows' or data['rendering_location'] != 'ESP32 when explicitly generated':
            raise ValueError('Descriptor identity or provenance is invalid')
        return result


@dataclass(frozen=True)
class PromptResult:
    config: dict
    recognized: tuple
    unresolved: tuple
    warnings: tuple

    @property
    def complete(self):
        return not self.unresolved and not self.warnings

    def to_dict(self):
        return {'parameters': self.config, 'recognized': list(self.recognized),
                'unresolved': list(self.unresolved), 'warnings': list(self.warnings),
                'interpretation_complete': self.complete,
                'processing': 'Windows rules interpret parameters; actual rendering requires the ESP32'}


def interpret_prompt(text, base=None):
    """Translate a small explicit English vocabulary, reporting every unsupported word.

    This is a deterministic parameter parser, not general language understanding.
    It never issues a rendering request. Conflicts and omissions require review.
    """
    if not isinstance(text, str) or len(text) > 2000 or not text.strip():
        raise ValueError('Enter an English description of 1–2000 characters')
    config = validate_config(asdict(AdvancedConfig()) if base is None else base)
    original = text.lower().replace('×', 'x').replace('sci-fi', 'scifi').replace('science-fiction', 'scifi')
    words = re.findall(r'#[0-9a-f]{6}\b|\d+x\d+|[a-z]+|\d+', original)
    used = set()
    recognized, warnings = [], []

    def phrase(value):
        tokens = value.split()
        matches = []
        for index in range(len(words) - len(tokens) + 1):
            if words[index:index + len(tokens)] == tokens and not any(i in used for i in range(index, index + len(tokens))):
                matches.append(range(index, index + len(tokens)))
        return matches

    def consume(value):
        matches = phrase(value)
        for match in matches:
            used.update(match)
        if matches:
            recognized.append(value)
        return bool(matches)

    assets = [
        ('modular knight', 9, 0), ('articulated knight', 9, 0), ('modular robot', 9, 1), ('articulated robot', 9, 1),
        ('timber cottage', 7, 0), ('research habitat', 7, 1), ('lunar habitat', 7, 1),
        ('open greenhouse', 7, 2), ('greenhouse', 7, 2),
        ('reinforced crate', 8, 0), ('crate', 8, 0), ('barrel', 8, 1),
        ('writing table', 8, 2), ('control console', 8, 3),
        ('medieval house', 2, 0), ('scifi facility', 2, 1), ('isometric house', 2, 2),
        ('broad canopy tree', 3, 1), ('tree', 3, 0), ('rock', 3, 2),
        ('isometric tile', 5, 0), ('diamond tile', 5, 0),
        ('warrior', 0, 0), ('knight', 0, 0), ('mage', 0, 1), ('elf', 0, 2),
        ('orc', 0, 3), ('robot', 0, 4), ('astronaut', 0, 5), ('slime', 0, 6), ('fox', 0, 7),
        ('sword', 1, 0), ('axe', 1, 1), ('staff', 1, 2), ('shield', 1, 3), ('helmet', 1, 4),
        ('potion', 6, 0), ('gemstone', 6, 1), ('gem', 6, 1), ('coin', 6, 2),
    ]
    selections = []
    for name, kind, subtype in assets:
        if consume(name):
            selections.append((kind, subtype))
    if selections:
        if selections[0][0] >= 7 and config['kind'] < 7:
            config['semantic'] = 0  # Body proportion is not inherited as a camera angle.
        config['kind'], config['subtype'] = selections[0]
        if len(set(selections)) > 1:
            warnings.append('Multiple asset types: only the first recognized asset is selected; attached equipment is not inferred')
    if consume('surface') or consume('texture') or consume('material'):
        if selections:
            warnings.append('Surface request conflicts with an asset; the selected asset was retained')
        else:
            config.update(kind=4, subtype=0)

    style_choices = [('8 bit', 0), ('16 bit rpg', 1), ('detailed 16 bit', 2), ('modern', 3),
                     ('top down', 4), ('isometric', 5), ('dark fantasy', 6), ('medieval', 7),
                     ('scifi', 8), ('cyberpunk', 9), ('natural', 10)]
    selected_styles = []
    for name, value in style_choices:
        if consume(name):
            if value == 4 and config['kind'] not in (2,7,8):
                warnings.append('Top-down projection is unsupported for this asset; the previous rendering style was retained')
            else:
                selected_styles.append(value)
    if selected_styles:
        config['style'] = selected_styles[0]
        if len(set(selected_styles)) > 1:
            warnings.append('Multiple styles: the first recognized style is selected')
    quality_choices = [('ultra', 3), ('highly detailed', 3), ('detailed', 2), ('standard', 1), ('retro', 0)]
    qualities = []
    for name, value in quality_choices:
        if consume(name):
            qualities.append(value)
    if qualities:
        config['quality'] = qualities[0]
        if len(set(qualities)) > 1:
            warnings.append('Multiple quality levels: the first recognized level is selected')

    for index, word in enumerate(words):
        if re.fullmatch(r'\d+x\d+', word):
            used.add(index)
            width, height = map(int, word.split('x'))
            if width in (16,24,32,48,64,96,128,256) and height in (16,24,32,48,64,96,128,256):
                config.update(width=width, height=height)
                recognized.append(word)
            else:
                warnings.append('Unsupported dimensions: ' + word)
    if config['kind'] == 5 and not any(re.fullmatch(r'\d+x\d+', w) for w in words):
        config.update(width=64, height=32)

    material_choices = [('rusted metal', 4), ('rusty metal', 4), ('steel', 3), ('iron', 3)] + [(name.lower(), i) for i, name in enumerate(MATERIALS)]
    materials = []
    for name, value in material_choices:
        if consume(name):
            materials.append((name, value))
    if materials:
        if config['kind'] in (4, 5, 8) or config['kind'] == 7 and config['subtype'] < 2:
            config['material'] = materials[0][1]
            if len(set(value for _, value in materials)) > 1:
                warnings.append('Only one surface material is supported; the first recognized material is selected')
        else:
            warnings.append('Regional material replacement is unsupported for this asset: ' + ', '.join(name for name, _ in materials))

    lights = [
        ('cool lighting', dict(lightColor=0x9fcaff, ambient=25, intensity=65, shadow=85)),
        ('cold blue lighting', dict(lightColor=0x9fcaff, ambient=25, intensity=65, shadow=85)),
        ('moonlight', dict(lightColor=0x9fcaff, ambient=25, intensity=65, shadow=85)),
        ('warm lighting', dict(lightColor=0xffe6bd, ambient=40, intensity=75, shadow=70)),
        ('sunset', dict(lightColor=0xffb774, light=6, ambient=35, intensity=80)),
        ('neutral lighting', dict(lightColor=0xffffff, ambient=45, intensity=65)),
    ]
    for name, settings in lights:
        if consume(name):
            config.update(settings)
    if consume('transparent background') or consume('transparent'):
        config['transparent'] = 1
    if consume('opaque background') or consume('opaque'):
        config['transparent'] = 0
    if consume('no outline') or consume('without outline'):
        config['outline'] = 0
    if consume('no weathering') or consume('without weathering'):
        config['weather'] = 0
    if consume('worn') or consume('weathered'):
        config['weather'] = 70
    if consume('pristine') or consume('new'):
        config['weather'] = 0
    if consume('no dithering') or consume('without dithering'):
        config['dither'] = 0
    if consume('dithered'):
        config['dither'] = 1
    # Only explicit supported accent fields are colored. Generic object colors remain unresolved.
    colors = {'red':0xc94b53, 'blue':0x527bc4, 'green':0x4c9565, 'purple':0x8665b8,
              'white':0xe1e7e9, 'black':0x182234, 'golden':0xdcb357}
    for name, value in colors.items():
        if consume(name + ' accent'):
            config['accent'] = value
    for index in range(len(words)-1):
        if words[index] in ('accent', 'background', 'outline') and re.fullmatch('#[0-9a-f]{6}', words[index+1]) and index not in used:
            used.update((index,index+1));config[{'accent':'accent', 'background':'background', 'outline':'edge'}[words[index]]] = int(words[index+1][1:],16)
            recognized.append(words[index] + ' ' + words[index+1])
    if config['kind'] in (7,8,9):
        for name, value in [('front view',0),('left view',25),('back view',50),('right view',75)]:
            if consume(name):
                config['semantic'] = value
    filler = {'a','an','the','with','and','of','in','at','on','make','generate','create','please','pixel','art','asset'}
    unresolved = tuple(dict.fromkeys(word for index,word in enumerate(words) if index not in used and word not in filler))
    if any(word in ('no','without','not','except') for word in unresolved):
        warnings.append('Unsupported negative constraint: review the unresolved words; it was not applied')
    config.update(x=0,y=0,bw=min(config['width'],128),bh=min(config['height'],128))
    return PromptResult(validate_config(config), tuple(recognized), unresolved, tuple(dict.fromkeys(warnings)))


def evolve(parents, seed, count=6, locked=(), mutation=25):
    """Plan <=8 validated offspring. Rendering remains an explicit separate ESP32 job."""
    if not isinstance(parents, (list,tuple)) or not 1 <= len(parents) <= 8 or any(not isinstance(p,AssetDescriptor) for p in parents):
        raise ValueError('Select 1–8 validated parent descriptors')
    if type(seed) is not int or not 0 <= seed <= 0xffffffff or type(count) is not int or not 1 <= count <= 8 or type(mutation) is not int or not 0 <= mutation <= 100:
        raise ValueError('Evolution seed/count/mutation outside bounds')
    if not isinstance(locked,(list,tuple,set,frozenset)) or any(name not in TRAITS for name in locked):
        raise ValueError('Unknown locked trait group')
    rng = random.Random(seed)
    first = parents[0].config
    generation = max(p.generation for p in parents) + 1
    # Preserve the selected elite exactly, including all structural/palette settings.
    result = [AssetDescriptor.create(first, 'Elite · ' + parents[0].title[:60], generation, [parents[0].identity])]
    for index in range(1,count):
        left = parents[(index-1) % len(parents)]
        right = rng.choice(parents)
        config = left.config
        for group, keys in TRAITS.items():
            source = first if group in locked else rng.choice((left,right)).config
            for key in keys:
                config[key] = source[key]
            if group in locked:
                continue
            if group == 'Structure' and rng.randrange(100) < mutation:
                config['structure'] = rng.getrandbits(32)
                config['semantic'] = max(0,min(100,config['semantic']+rng.randint(-12,12)))
            elif group == 'Materials' and rng.randrange(100) < mutation:
                config['materialSeed'] = rng.getrandbits(32)
                config['weather'] = max(0,min(100,config['weather']+rng.randint(-20,20)))
                if config['kind'] in (4,5,8) or config['kind'] == 7 and config['subtype'] < 2:
                    config['material'] = rng.randrange(21)
            elif group == 'Decoration' and rng.randrange(100) < mutation:
                config['decor'] = rng.getrandbits(32)
                config['density'] = max(0,min(100,config['density']+rng.randint(-20,20)))
            elif group == 'Palette' and rng.randrange(100) < mutation:
                config['accent'] = rng.choice((0x8665b8,0xb35b4b,0x538b83,0x547faf,0xb49558))
            elif group == 'Lighting' and rng.randrange(100) < mutation:
                config['light'] = rng.randrange(8)
                config['intensity'] = max(0,min(100,config['intensity']+rng.randint(-15,15)))
            elif group == 'Style / detail' and rng.randrange(100) < mutation:
                config['detail'] = max(0,min(100,config['detail']+rng.randint(-15,15)))
        config.update(x=0,y=0,bw=min(config['width'],128),bh=min(config['height'],128))
        result.append(AssetDescriptor.create(config, f'Variation {index} · {parents[0].title[:55]}', generation, list(dict.fromkeys((left.identity,right.identity)))))
    return result
