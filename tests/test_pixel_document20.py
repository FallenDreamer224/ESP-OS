"""Host-only edits/palette/project checks; these do not establish ESP32 output."""
import base64
import json
from PIL import Image
import pytest
from desktop.pixel_document import (PixelDocument,Layer,parse_palette,palette_text,
    palette_stats,remap_palette,extract_palette,load_palette,MAX_UNDO)


def frame():
    return {'pixels':bytes([0,1,1,0]),'palette':bytes([0,0,0,255,40,20]),
            'metadata':{'origin':'ESP32','parameters':{'width':2,'height':2,'transparent':1},'seed':17}}


def test_original_is_preserved_after_edit_project_roundtrip(tmp_path):
    doc=PixelDocument.from_frame(frame());source=json.dumps(doc.source,sort_keys=True)
    doc.paint('pencil',(0,0),color=(20,50,240,255))
    assert doc.composite().getpixel((0,0))==(20,50,240,255)
    assert json.dumps(doc.source,sort_keys=True)==source
    path=tmp_path/'test.pfproject.json';doc.save(path);loaded=PixelDocument.load(path)
    assert loaded.source==doc.source
    assert loaded.composite().tobytes()==doc.composite().tobytes()
    assert loaded.layers[0].locked and len(loaded.layers)==2
    assert 'Hybrid' in loaded.provenance
    loaded.active=0
    with pytest.raises(ValueError):loaded.paint('fill',(0,0))
    with pytest.raises(ValueError):loaded.set_layer(locked=False)
    with pytest.raises(ValueError):loaded.delete_layer()


def test_undo_redo_and_bounded_history():
    doc=PixelDocument(4,4)
    for i in range(40):doc.paint('pencil',(i%4,i//4%4),color=(i,20,30,255))
    assert len(doc._undo)==MAX_UNDO
    final=doc.composite().tobytes();assert doc.undo();assert doc.composite().tobytes()!=final
    assert doc.redo() and doc.composite().tobytes()==final
    doc.undo();doc.paint('fill',(0,0));assert not doc.redo()


def test_mixed_layer_sizes_keep_combined_undo_redo_budget(monkeypatch):
    # A two-layer snapshot is32B and a three-layer snapshot48B here. Undoing
    # across an added layer used to retain32B undo +48B redo despite a64B cap.
    import desktop.pixel_document as module
    monkeypatch.setattr(module,'UNDO_BYTES',64)
    doc=PixelDocument(2,2)
    doc.add_layer('second')
    doc.paint('pencil',(0,0),color=(20,30,40,255))
    doc.add_layer('third')
    def history_bytes():
        return sum(doc._snapshot_bytes(s) for s in doc._undo+doc._redo)
    assert [doc._snapshot_bytes(s) for s in doc._undo]==[32,32]
    assert history_bytes()==64
    assert doc.undo() and len(doc.layers)==2
    assert history_bytes()<=64
    assert len(doc._redo)==1 and doc._snapshot_bytes(doc._redo[-1])==48
    assert doc.redo() and len(doc.layers)==3
    assert history_bytes()<=64
    assert doc.undo() and len(doc.layers)==2 and history_bytes()<=64
    assert doc.composite().getpixel((0,0))==(20,30,40,255)


def test_oversized_single_history_snapshot_is_not_retained(monkeypatch):
    import desktop.pixel_document as module
    monkeypatch.setattr(module,'UNDO_BYTES',16)
    doc=PixelDocument(2,2)
    doc.add_layer('second')
    assert len(doc._undo)==1
    # Undo still succeeds, but retaining the32B reverse state would exceed16B.
    assert doc.undo() and len(doc.layers)==1
    assert sum(doc._snapshot_bytes(s) for s in doc._undo+doc._redo)<=16
    assert not doc.redo()
    doc.add_layer('second')
    doc.checkpoint()
    assert not doc._undo  # A single32B checkpoint must not bypass the cap.


def test_fill_shapes_selection_and_move():
    doc=PixelDocument(8,8)
    doc.paint('rectangle',(1,1),(6,6),color=(255,0,0,255))
    doc.paint('fill',(3,3),color=(10,20,30,255))
    assert doc.composite().getpixel((3,3))==(10,20,30,255)
    assert doc.composite().getpixel((0,0))[3]==0
    doc.select((1,1),(6,6));doc.move_selection(1,0)
    assert doc.composite().getpixel((1,1))[3]==0
    assert doc.composite().getpixel((2,1))==(255,0,0,255)
    doc.select((2,1),(7,6));doc.transform_layer('clear selection')
    assert doc.composite().getbbox() is None


def test_layer_order_opacity_and_blend():
    doc=PixelDocument(1,1)
    doc.paint('pencil',(0,0),color=(200,100,50,255));doc.add_layer('top')
    doc.paint('pencil',(0,0),color=(100,200,250,255));doc.set_layer(blend='multiply')
    assert doc.composite().getpixel((0,0))==(78,78,49,255)
    doc.set_layer(opacity=0);assert doc.composite().getpixel((0,0))==(200,100,50,255)
    doc.set_layer(opacity=255,blend='normal');doc.move_layer(-1)
    assert doc.composite().getpixel((0,0))==(200,100,50,255)
    doc.layers[1].visible=False;assert doc.composite().getpixel((0,0))==(100,200,250,255)


def test_blend_over_clear_backdrop_preserves_source_color():
    doc=PixelDocument(1,1)
    doc.paint('pencil',(0,0),color=(100,200,50,128));doc.set_layer(blend='multiply')
    assert doc.composite().getpixel((0,0))==(100,200,50,128)


@pytest.mark.parametrize('kind',['gpl','hex','json'])
def test_palette_format_roundtrip(kind):
    colors=[(3,40,255),(255,255,255),(0,0,0)]
    assert parse_palette(palette_text(colors,kind),kind)==colors


def test_palette_remap_preserves_alpha_and_has_only_requested_colors():
    source=Image.new('RGBA',(3,1));source.putdata([(20,10,5,0),(255,220,200,128),(10,20,50,255)])
    colors=[(12,10,15),(240,230,220)]
    result=remap_palette(source,colors)
    assert list(result.getchannel('A').getdata())==[0,128,255]
    assert all(pixel[:3] in colors for pixel in result.getdata())


def test_palette_extraction_is_deterministic_ignores_transparent_rgb():
    im=Image.new('RGBA',(4,1));im.putdata([(255,0,0,255),(255,0,0,255),(0,0,255,255),(0,255,0,0)])
    first=extract_palette(im,8)
    assert first==extract_palette(im,8)
    assert set(first)=={(255,0,0),(0,0,255)}
    assert palette_stats([(0,0,0),(255,255,255),(0,0,0)])=={'colors':3,'duplicates':1,'max_contrast':21.0}


def test_palette_strip_and_invalid_palette(tmp_path):
    im=Image.new('RGB',(2,1));im.putdata([(1,2,3),(4,5,6)]);im.save(tmp_path/'p.png')
    assert load_palette(tmp_path/'p.png')==[(1,2,3),(4,5,6)]
    for text,kind in [('123','hex'),('GIMP Palette\n999 0 0','gpl'),('[true, false]','json'),('[]','json')]:
        with pytest.raises(ValueError):parse_palette(text,kind)


def test_original_tampering_or_layer_mutation_is_rejected(tmp_path):
    doc=PixelDocument.from_frame(frame());path=tmp_path/'p.json';doc.save(path);data=json.loads(path.read_text())
    data['source']['pixels']=base64.b64encode(bytes(4)).decode();path.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='source integrity'):PixelDocument.load(path)
    doc.save(path);data=json.loads(path.read_text());data['layers'][0]['locked']=False;path.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='source layer'):PixelDocument.load(path)


def test_bad_project_does_not_mutate_working_doc(tmp_path):
    doc=PixelDocument(4,4);doc.paint('fill',(0,0));before=doc.composite().tobytes()
    path=tmp_path/'bad.json';path.write_text('{"format":"x","format":"y"}')
    with pytest.raises(ValueError,match='Duplicate'):PixelDocument.load(path)
    assert doc.composite().tobytes()==before
    with pytest.raises(ValueError):PixelDocument(1025,3)
    with pytest.raises(ValueError):PixelDocument(True,3)


def test_existing_temporary_file_is_not_deleted_or_overwritten(tmp_path):
    doc=PixelDocument();path=tmp_path/'p.json';temp=tmp_path/'p.json.tmp';temp.write_text('other operation')
    with pytest.raises(FileExistsError):doc.save(path)
    assert temp.read_text()=='other operation' and not path.exists()


def test_export_labels_host_composition_and_keeps_source(tmp_path):
    doc=PixelDocument.from_frame(frame());path=tmp_path/'composed.png';doc.export_png(path)
    meta=json.loads(path.with_suffix('.json').read_text())
    with Image.open(path) as im:assert im.mode=='RGBA' and im.size==(2,2)
    assert meta['source']==doc.source and meta['processing'].startswith('Hybrid:')


def test_palette_lock_and_original_duplicate():
    doc=PixelDocument.from_frame(frame());doc.active=0;doc.duplicate_layer()
    assert not doc.layers[1].locked
    doc.palette_locked=True
    with pytest.raises(ValueError,match='locked'):doc.apply_palette([(0,0,0),(255,255,255)])


def test_native_editor_widgets_retain_source_and_apply_real_tools():
    from PySide6.QtWidgets import QApplication
    from desktop.pixel_editor_page import PixelEditorPage
    app=QApplication.instance() or QApplication([])
    page=PixelEditorPage();assert page.set_frame(frame())
    before=page.document.source.copy();page.press(0,0);page.release(0,0)
    assert page.document.composite().getpixel((0,0))==(255,255,255,255)
    assert page.document.source==before
    page.undo();assert page.document.composite().getpixel((0,0))[3]==0
    page.redo();assert page.document.composite().getpixel((0,0))==(255,255,255,255)
    assert page.layer_list.count()==2 and page.palette_list.count()==2
    page.close();app.processEvents()
