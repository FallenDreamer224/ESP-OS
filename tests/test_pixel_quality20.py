"""Finite handcrafted HOST fixtures, not physical rendering acceptance evidence."""
import copy
import hashlib
import pytest

from desktop.pixel_quality import analyze_frame, contact_sheet


def fixture(rows,transparent=True,palette=None):
    assert rows and all(len(row)==len(rows[0]) for row in rows)
    return {'pixels':bytes(index for row in rows for index in row),
            'palette':palette or bytes([0,0,0,255,255,255,128,30,20]),
            'metadata':{'origin':'ESP32','parameters':{'width':len(rows[0]),'height':len(rows),'transparent':int(transparent)}}}


def test_diagonal_pixels_are_one_eight_connected_component():
    result=analyze_frame(fixture([[1,0,0],[0,1,0],[0,0,1]]))
    assert result['eight_neighbor_components']==1
    assert result['component_sizes_largest']==[3]
    assert result['dominant_component_fraction']==1
    assert result['isolated_pixel_fraction']==0
    assert result['silhouette_perimeter_four_neighbor']==12
    assert result['visible_pixels']==3 and result['transparent_pixels']==6
    assert result['coverage']==pytest.approx(1/3)


def test_isolated_sparks_are_measured_without_automatic_rejection():
    result=analyze_frame(fixture([[1,0,0,1],[0,0,0,0],[0,0,0,0],[1,0,0,1]]))
    assert result['eight_neighbor_components']==4
    assert result['component_sizes_largest']==[1,1,1,1]
    assert result['isolated_pixel_fraction']==1
    assert 'rejection' in result['interpretation']
    assert 'passed' not in result and 'quality_score' not in result


def test_uniform_solid_tile_is_valid_and_repetition_is_descriptive():
    result=analyze_frame(fixture([[1]*8 for _ in range(8)]))
    assert result['eight_neighbor_components']==1
    assert result['component_sizes_largest']==[64]
    assert result['silhouette_perimeter_four_neighbor']==32
    assert result['internal_color_edge_density']==0
    assert result['unique_rows']==1 and result['repeated_rows']==7
    assert result['longest_identical_row_run']==8
    assert result['opposite_border_samples_equal']=={'left_right':True,'top_bottom':True}
    assert result['used_visible_colors']==1


def test_empty_transparent_frame_has_unavailable_component_ratios():
    result=analyze_frame(fixture([[0,0],[0,0]]))
    assert result['visible_pixels']==0 and result['eight_neighbor_components']==0
    assert result['coverage']==0
    assert result['isolated_pixel_fraction'] is None
    assert result['dominant_component_fraction'] is None
    assert result['internal_color_edge_density'] is None
    assert result['visible_palette'] is None


def test_palette_index_zero_is_visible_when_transparency_off():
    result=analyze_frame(fixture([[0,1],[1,0]],transparent=False))
    assert result['coverage']==1 and result['transparent_pixels']==0
    assert result['eight_neighbor_components']==1
    assert result['used_visible_colors']==2
    assert result['internal_color_edge_density']==1
    assert result['visible_palette']['max_contrast']==21


def test_duplicate_rgb_indices_do_not_inflate_edge_density():
    result=analyze_frame(fixture([[1,2],[2,1]],palette=bytes([0,0,0,255,255,255,255,255,255])))
    assert result['used_indices']==2 and result['used_visible_colors']==1
    assert result['internal_color_edge_density']==0
    assert result['palette']['duplicates']==1
    assert result['visible_palette']['duplicates']==1


def test_asymmetric_edges_and_nonconsecutive_repeated_rows():
    result=analyze_frame(fixture([[1,1,0],[1,2,1],[1,1,0]]))
    assert result['unique_rows']==2 and result['repeated_rows']==1
    assert result['longest_identical_row_run']==1
    assert result['opposite_border_samples_equal']=={'left_right':False,'top_bottom':True}


@pytest.mark.parametrize('change',[
    lambda f:f['metadata']['parameters'].update(width=257),
    lambda f:f['metadata']['parameters'].update(width=True),
    lambda f:f['metadata']['parameters'].update(height=0),
    lambda f:f.update(pixels=bytes([255]*4)),
    lambda f:f.update(pixels=bytes(3)),
    lambda f:f.update(palette=bytes(5)),
    lambda f:f.update(palette=bytes(3)),
    lambda f:f['metadata']['parameters'].update(transparent=2),
    lambda f:f['metadata'].update(origin='Host'),
])
def test_invalid_source_inputs_are_rejected(change):
    source=fixture([[1,0],[0,1]]);change(source)
    with pytest.raises(ValueError):analyze_frame(source)


def test_maximum_256_frame_is_bounded_deterministic_and_unmodified():
    source=fixture([[1]*256 for _ in range(256)]);before=copy.deepcopy(source)
    result=analyze_frame(source)
    assert result['pixel_count']==65536 and result['component_sizes_largest']==[65536]
    assert result['image_sha256']==hashlib.sha256((256).to_bytes(4,'little')*2+source['pixels']+source['palette']).hexdigest()
    assert source==before


def test_contact_sheet_preserves_sources_and_records_native_hashes():
    red=fixture([[2,2],[2,2]],transparent=False)
    white=fixture([[1,1,1],[1,1,1]],transparent=False)
    originals=copy.deepcopy([red,white])
    sheet,manifest=contact_sheet([red,white],['Red source','White source'],columns=2,scale=2)
    assert sheet.mode=='RGBA' and len(manifest['entries'])==2
    for source,entry in zip([red,white],manifest['entries']):
        assert entry['source_image_sha256']==analyze_frame(source)['image_sha256']
        x,y,w,h=entry['presentation_rect']
        expected=tuple(source['palette'][source['pixels'][0]*3:source['pixels'][0]*3+3])+(255,)
        assert sheet.getpixel((x,y))==expected
    assert [red,white]==originals
    assert 'no host procedural artwork' in manifest['processing']


@pytest.mark.parametrize('options',[{'columns':0},{'scale':8},{'labels':['missing']},{'frames':[]}])
def test_invalid_contact_sheet_bounds(options):
    frames=options.pop('frames',[fixture([[1]]),fixture([[2]])])
    with pytest.raises(ValueError):contact_sheet(frames,**options)
