"""Bounded diagnostics for actual indexed frames, never an artistic score.

Connectivity, repetition and edge measurements describe pixels. A solid tile,
single-pixel spark, repeated row or asymmetric character may all be intentional.
No numeric threshold here certifies beauty or rejects those legitimate assets.
"""
from __future__ import annotations

from collections import Counter, deque
import hashlib
import math

from PIL import Image, ImageDraw

from .pixel_document import palette_stats

MAX_SIDE = 256
MAX_PIXELS = MAX_SIDE * MAX_SIDE


def _validated(frame):
    if not isinstance(frame, dict) or not isinstance(frame.get('metadata'), dict):
        raise ValueError('Expected a generated indexed frame')
    metadata = frame['metadata']
    parameters = metadata.get('parameters')
    if not isinstance(parameters, dict):
        raise ValueError('Missing frame dimensions')
    width, height = parameters.get('width'), parameters.get('height', parameters.get('width'))
    if type(width) is not int or type(height) is not int or not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        raise ValueError('Diagnostics support validated frame dimensions through 256×256')
    if not isinstance(frame.get('pixels'), (bytes, bytearray)) or not isinstance(frame.get('palette'), (bytes, bytearray)):
        raise ValueError('Indexed pixels and RGB palette must be byte buffers')
    pixels, palette = bytes(frame['pixels']), bytes(frame['palette'])
    count = len(palette) // 3
    if len(pixels) != width * height or len(palette) % 3 or not 2 <= count <= 256:
        raise ValueError('Indexed buffer dimensions or palette length are invalid')
    if any(index >= count for index in pixels):
        raise ValueError('Pixel index is outside the palette')
    transparent = parameters.get('transparent', 0)
    if type(transparent) not in (int, bool) or transparent not in (0, 1):
        raise ValueError('Transparency must be an explicit Boolean/0/1')
    if metadata.get('origin') != 'ESP32':
        raise ValueError('Expected an explicitly identified ESP32 source frame')
    return width, height, pixels, palette, bool(transparent)


def analyze_frame(frame):
    """Return finite numeric diagnostics; this does not prove physical provenance.

    Metadata's ESP32 origin label is required and reported, not authenticated by
    this module. Physical serial records and firmware hashes establish origin.
    """
    width, height, pixels, palette, transparent = _validated(frame)
    total = width * height
    colors = [tuple(palette[i:i+3]) for i in range(0, len(palette), 3)]
    counts = Counter(pixels)
    visible = bytearray(int(not transparent or index != 0) for index in pixels)
    opaque = sum(visible)
    visited = bytearray(total)
    components = []
    # At most N queued indices, N mask bytes and N visited bytes. Every index is
    # admitted to the queue once; eight-neighbor connectivity includes diagonals.
    for start in range(total):
        if not visible[start] or visited[start]:
            continue
        visited[start] = 1
        pending = deque([start])
        size = 0
        while pending:
            index = pending.popleft()
            size += 1
            x, y = index % width, index // width
            for ny in range(max(0, y-1), min(height, y+2)):
                for nx in range(max(0, x-1), min(width, x+2)):
                    neighbor = ny * width + nx
                    if visible[neighbor] and not visited[neighbor]:
                        visited[neighbor] = 1
                        pending.append(neighbor)
        components.append(size)
    components.sort(reverse=True)
    perimeter = edge_pairs = color_edges = 0
    for index in range(total):
        if not visible[index]:
            continue
        x, y = index % width, index // width
        # Perimeter counts four-neighbor exposed sides, including canvas edges.
        perimeter += (x == 0 or not visible[index-1])
        perimeter += (x == width-1 or not visible[index+1])
        perimeter += (y == 0 or not visible[index-width])
        perimeter += (y == height-1 or not visible[index+width])
        if x+1 < width and visible[index+1]:
            edge_pairs += 1
            color_edges += colors[pixels[index]] != colors[pixels[index+1]]
        if y+1 < height and visible[index+width]:
            edge_pairs += 1
            color_edges += colors[pixels[index]] != colors[pixels[index+width]]
    row_hashes = [hashlib.sha256(pixels[y*width:(y+1)*width]).hexdigest() for y in range(height)]
    longest_run = run = 1
    for y in range(1, height):
        run = run+1 if row_hashes[y] == row_hashes[y-1] else 1
        longest_run = max(longest_run, run)
    visible_indices = sorted(i for i in counts if not transparent or i != 0)
    used_colors = [colors[i] for i in visible_indices]
    isolated = sum(size for size in components if size == 1)
    digest = hashlib.sha256(width.to_bytes(4,'little') + height.to_bytes(4,'little') + pixels + palette).hexdigest()
    return {
        'format': 'esp-os-frame-diagnostics-v1',
        'processing': 'Windows analysis of supplied ESP32 indexed frame; no art synthesis',
        'interpretation': 'Diagnostic aids only; not a beauty score or an automatic asset rejection',
        'width': width, 'height': height, 'pixel_count': total,
        'image_sha256': digest,
        'palette_entries': len(colors), 'used_indices': len(counts),
        'used_visible_colors': len(set(used_colors)),
        'unused_palette_entries': len(colors)-len(counts),
        'transparent_background': transparent,
        'transparent_pixels': total-opaque,
        'visible_pixels': opaque, 'coverage': opaque/total,
        'eight_neighbor_components': len(components),
        'component_sizes_largest': components[:16],
        'component_histogram': {
            'single_pixel': sum(size == 1 for size in components),
            'two_to_four': sum(2 <= size <= 4 for size in components),
            'five_to_sixteen': sum(5 <= size <= 16 for size in components),
            'above_sixteen': sum(size > 16 for size in components)},
        'dominant_component_fraction': components[0]/opaque if opaque else None,
        'isolated_pixel_fraction': isolated/opaque if opaque else None,
        'silhouette_perimeter_four_neighbor': perimeter,
        'silhouette_perimeter_per_visible_pixel': perimeter/opaque if opaque else None,
        'internal_color_edge_pairs': color_edges,
        'internal_color_edge_density': color_edges/edge_pairs if edge_pairs else None,
        'unique_rows': len(set(row_hashes)),
        'repeated_rows': height-len(set(row_hashes)),
        'longest_identical_row_run': longest_run,
        'opposite_border_samples_equal': {
            'left_right': all(pixels[y*width] == pixels[y*width+width-1] for y in range(height)),
            'top_bottom': pixels[:width] == pixels[-width:]},
        'palette': palette_stats(colors),
        'visible_palette': palette_stats(used_colors) if used_colors else None,
    }


def contact_sheet(frames, labels=None, columns=4, scale=3):
    """Assemble up to 64 validated source frames; no host procedural pixels.

    Returns a Pillow RGBA presentation sheet with nearest-neighbor enlargement
    and text margins, plus a manifest of source hashes/positions. The checkerboard
    and labels are presentation, never included in any source-image hash.
    """
    if not isinstance(frames, (list, tuple)) or not 1 <= len(frames) <= 64:
        raise ValueError('Contact sheets require 1–64 source frames')
    if type(columns) is not int or not 1 <= columns <= 8 or type(scale) is not int or not 1 <= scale <= 4:
        raise ValueError('Contact sheet columns 1–8 and integer scale 1–4')
    if labels is None:
        labels = [f'Source {i+1}' for i in range(len(frames))]
    if not isinstance(labels, (list, tuple)) or len(labels) != len(frames) or any(not isinstance(label,str) or len(label)>100 for label in labels):
        raise ValueError('Provide one label, at most 100 characters, per source')
    sources = [_validated(frame) for frame in frames]
    columns = min(columns, len(sources))
    cell_width = max(source[0] for source in sources)*scale+16
    cell_height = max(source[1] for source in sources)*scale+44
    rows = math.ceil(len(sources)/columns)
    # Explicit bounded sheet allocation (at most 40 Mi pixels / 160 MiB RGBA).
    if cell_width*columns*cell_height*rows > 40*1024*1024:
        raise ValueError('Contact sheet exceeds the 40 Mi-pixel presentation limit')
    sheet=Image.new('RGBA',(cell_width*columns,cell_height*rows),(18,27,41,255))
    draw=ImageDraw.Draw(sheet)
    entries=[]
    for i,(frame,source,label) in enumerate(zip(frames,sources,labels)):
        width,height,pixels,palette,transparent=source
        indexed=Image.frombytes('P',(width,height),pixels)
        indexed.putpalette(palette+bytes(768-len(palette)))
        if transparent:
            indexed.info['transparency']=0
        image=indexed.convert('RGBA').resize((width*scale,height*scale),Image.Resampling.NEAREST)
        x=(i%columns)*cell_width+8
        y=(i//columns)*cell_height+28
        for yy in range(y,y+image.height,12):
            for xx in range(x,x+image.width,12):
                color=(29,43,59,255) if ((xx-x)//12+(yy-y)//12)%2 else (39,55,73,255)
                draw.rectangle((xx,yy,min(xx+11,x+image.width-1),min(yy+11,y+image.height-1)),fill=color)
        sheet.alpha_composite(image,(x,y))
        # Pillow's built-in font handles Latin text; replacement is presentation.
        text=label.replace('\n',' ').replace('\r',' ')
        draw.text((x,y-20),text,fill=(225,235,246,255))
        digest=hashlib.sha256(width.to_bytes(4,'little')+height.to_bytes(4,'little')+pixels+palette).hexdigest()
        entries.append({'source_image_sha256':digest,'label':label,'native_dimensions':[width,height],'presentation_rect':[x,y,width*scale,height*scale]})
    return sheet, {'format':'esp-os-contact-sheet-v1','processing':'Windows presentation assembly of supplied ESP32 source images; no host procedural artwork','nearest_neighbor_scale':scale,'entries':entries}
