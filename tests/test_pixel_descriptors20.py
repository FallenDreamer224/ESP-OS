"""Host-only planning/Qt tests; no assertion claims physical artwork execution."""
from dataclasses import asdict
import json
import os

import pytest

from desktop.advanced import AdvancedConfig
from desktop.pixel_descriptors import AssetDescriptor, TRAITS, evolve, interpret_prompt, validate_config


def base(**updates):
    config = asdict(AdvancedConfig())
    config.update(updates)
    return config


def test_descriptor_exact_roundtrip_and_immutable_config():
    descriptor = AssetDescriptor.create(base(), 'Knight',generation=3)
    assert AssetDescriptor.loads(descriptor.dumps()) == descriptor
    returned = descriptor.config
    returned['decor'] = 300
    assert descriptor.config['decor'] == 1
    assert descriptor.to_dict()['planning_location'] == 'Windows'


def test_descriptor_identity_ignores_title_generation_and_crop():
    whole = AssetDescriptor.create(base())
    crop = AssetDescriptor.create(base(x=16,y=16,bw=32,bh=32),'Cropped preview',7,[whole.identity])
    assert whole.identity == crop.identity
    assert crop.config['x'] == crop.config['y'] == 0
    assert crop.config['bw'] == crop.config['bh'] == 64
    assert AssetDescriptor.create(base(decor=2)).identity != whole.identity
    assert AssetDescriptor.create(base(decor=2)).structure_identity == whole.structure_identity


@pytest.mark.parametrize('change',[
    {'detail':True},{'width':1024},{'kind':99},{'kind':7,'subtype':3},{'material':21},
    {'x':-1},{'outline':5},{'texture':101},{'lightColor':0x1000000},
])
def test_descriptor_rejects_invalid_parameters(change):
    with pytest.raises(ValueError):
        AssetDescriptor.create(base(**change))


def test_descriptor_rejects_tamper_unknown_duplicate_and_executable_fields():
    descriptor = AssetDescriptor.create(base())
    document = descriptor.to_dict()
    document['parameters']['structure'] = 2
    with pytest.raises(ValueError,match='identity'):
        AssetDescriptor.loads(json.dumps(document))
    document = descriptor.to_dict()
    document['script'] = 'raise RuntimeError()'
    with pytest.raises(ValueError):
        AssetDescriptor.loads(json.dumps(document))
    document = descriptor.dumps().replace('"schema": 2','"schema": 2, "schema": 2')
    with pytest.raises(ValueError,match='Duplicate'):
        AssetDescriptor.loads(document)
    with pytest.raises(ValueError):
        AssetDescriptor.loads(' '*32769)
    with pytest.raises(ValueError):
        AssetDescriptor.loads(descriptor.dumps().replace('"schema": 2','"schema": true'))


@pytest.mark.parametrize('kind,subtype',[(7,0),(7,1),(7,2),(8,0),(8,1),(8,2),(8,3),(9,0),(9,1)])
def test_new_geometry_catalog_descriptors(kind,subtype):
    assert validate_config(base(kind=kind,subtype=subtype))['kind'] == kind


def test_complete_prompt_and_explicit_negative_controls():
    result = interpret_prompt('Ultra timber cottage, 64x64, warm lighting, transparent background, no outline and no weathering')
    assert result.complete
    assert result.config['kind'] == 7 and result.config['subtype'] == 0
    assert result.config['quality'] == 3
    assert result.config['outline'] == result.config['weather'] == 0
    assert result.config['lightColor'] == 0xffe6bd
    assert 'no outline' in result.recognized


def test_prompt_unsupported_material_and_instructions_are_visible():
    result = interpret_prompt('A steel sword with golden ornaments, red gemstone and cold blue lighting, walking without a handle, 1024x1024')
    assert not result.complete
    assert result.config['kind'] == 1 and result.config['subtype'] == 0
    assert result.config['width'] == 64
    assert 'walking' in result.unresolved and 'handle' in result.unresolved
    assert any('Regional material' in warning for warning in result.warnings)
    assert any('Unsupported dimensions' in warning for warning in result.warnings)
    assert any('negative constraint' in warning for warning in result.warnings)
    assert any('Multiple asset types' in warning for warning in result.warnings)


def test_prompt_material_surface_and_explicit_color_dimensions():
    result = interpret_prompt('wood texture 128x64 ultra opaque background, outline #ffffff, no dithering')
    assert result.complete
    assert result.config['kind'] == 4 and result.config['material'] == 2
    assert result.config['width'] == 128 and result.config['height'] == 64
    assert result.config['transparent'] == result.config['dither'] == 0
    assert result.config['edge'] == 0xffffff


def test_prompt_normalization_and_new_direction_are_deterministic():
    text = 'Lunar habitat, left view, top down, standard, 96×96'
    assert interpret_prompt(text).to_dict() == interpret_prompt(text).to_dict()
    config = interpret_prompt(text).config
    assert config['kind'] == 7 and config['subtype'] == 1 and config['semantic'] == 25
    assert config['style'] == 4 and config['width'] == config['height'] == 96
    assert not interpret_prompt('Astronaut back view walking').complete


def test_renderer_version_is_explicit_identity_and_rejects_incompatible_tampering():
    old = AssetDescriptor.create(base())
    new = AssetDescriptor.create(base(kind=9,subtype=0))
    assert old.renderer == 'PF11-v1' and new.renderer == 'PF20-geometry-v1'
    assert old.to_dict()['schema'] == 2
    document = new.to_dict()
    document['renderer'] = 'PF11-v1'
    with pytest.raises(ValueError,match='renderer'):
        AssetDescriptor.loads(json.dumps(document))
    assert AssetDescriptor.loads(new.dumps()) == new


def test_articulated_phrases_do_not_change_legacy_knight_or_robot_meaning():
    assert interpret_prompt('knight').config['kind'] == 0
    assert interpret_prompt('robot').config['kind'] == 0
    assert interpret_prompt('articulated knight left view').config['kind'] == 9
    assert interpret_prompt('articulated robot right view').config['subtype'] == 1
    assert interpret_prompt('articulated robot right view').config['semantic'] == 75
    assert interpret_prompt('articulated knight').config['semantic'] == 0
    unsupported = interpret_prompt('articulated knight top down steel')
    assert unsupported.config['style'] == 2 and not unsupported.complete
    assert any('Top-down' in item for item in unsupported.warnings)
    assert any('Regional material' in item for item in unsupported.warnings)


@pytest.mark.parametrize('phrase,kind,subtype',[
    ('wood timber cottage',7,0),('metal research habitat',7,1),
    ('metal lunar habitat',7,1),('wood reinforced crate',8,0),
    ('metal control console',8,3),
])
def test_geometry_material_vocabulary_is_supported_where_rendered(phrase,kind,subtype):
    result = interpret_prompt(phrase)
    assert result.complete and result.config['kind'] == kind and result.config['subtype'] == subtype
    assert result.config['material'] == (2 if phrase.startswith('wood') else 3)
    assert not interpret_prompt('wood open greenhouse').complete


@pytest.mark.parametrize('text',['',' '*10,'a'*2001,None,42])
def test_prompt_rejects_missing_or_excessive_input(text):
    with pytest.raises(ValueError):
        interpret_prompt(text)


def test_evolution_is_bounded_deterministic_locks_and_elitism_preserve_identity():
    parent = AssetDescriptor.create(base(kind=1,subtype=0))
    other = AssetDescriptor.create(base(kind=4,material=5,quality=3,decor=42,accent=0xab3311))
    children = evolve([parent,other],1234,count=8,locked=['Structure','Palette'],mutation=100)
    assert children == evolve([parent,other],1234,count=8,locked=['Structure','Palette'],mutation=100)
    assert len(children) == 8 and children[0].identity == parent.identity
    assert len({child.identity for child in children}) > 1
    assert children[0].generation == 1
    for child in children:
        for trait in ('Structure','Palette'):
            assert all(child.config[key] == parent.config[key] for key in TRAITS[trait])
        assert AssetDescriptor.loads(child.dumps()) == child
    assert evolve([parent],7,count=2,locked=list(TRAITS),mutation=100)[1].identity == parent.identity


@pytest.mark.parametrize('kwargs',[{'count':9},{'count':0},{'seed':-1},{'seed':True},{'mutation':101},{'locked':['Unknown']}])
def test_evolution_rejects_unbounded_or_unknown_controls(kwargs):
    options = dict(seed=1,count=6,locked=(),mutation=25)
    options.update(kwargs)
    with pytest.raises(ValueError):
        evolve([AssetDescriptor.create(base())],**options)


def test_qt_prompt_requires_review_for_unknowns_and_only_emits_config():
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QSignalSpy
    from desktop.pixel_design_page import PixelDesignPage
    app = QApplication.instance() or QApplication([])
    page = PixelDesignPage()
    spy = QSignalSpy(page.apply_config)
    page.prompt.setPlainText('robot walking')
    page.interpret()
    assert page.interpretation and not page.interpretation.complete
    assert not page.apply_prompt_button.isEnabled()
    page.apply_prompt()
    assert spy.count() == 0
    page.acknowledge.setChecked(True)
    page.apply_prompt()
    assert spy.count() == 1 and spy.at(0)[0]['subtype'] == 4
    page.prompt.setPlainText('Ultra timber cottage no outline')
    assert not page.apply_prompt_button.isEnabled()
    page.interpret()
    assert page.interpretation.complete and page.apply_prompt_button.isEnabled()
    page.close()


def test_qt_evolution_seed_source_and_history_keep_reviewable_settings():
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from desktop.pixel_design_page import PixelDesignPage
    app = QApplication.instance() or QApplication([])
    page = PixelDesignPage()
    page.seed_from_config(base(kind=8,subtype=0,decor=17))
    original = page.population[0].identity
    page.breed()
    assert len(page.population) == 6 and page.population[0].identity == original
    page.restore()
    assert len(page.population) == 1 and page.population[0].config['decor'] == 17
    page.close()
