"""Add the Sample Set to catalog.json and render its light-green images.

The sample set is one of every stand in every size (Pre-Roll only 3 wide), printed light green, with the
stand, size and angle debossed on the back. 26 pieces. Staff can order the whole set (SAMPLESET) or
replace a single piece (SAMPLE-<STAND>, one product per stand, using the normal size/angle pickers).

    python3 scripts/make_samples.py && python3 scripts/build_catalog.py
    python3 scripts/gen_sku_allowlist.py --write      # hub change; ships with a library cut (Sky's word)

Idempotent: it removes and re-adds its own entries every run. Source of truth for what is in the set:
Dropbox "Sample Set Debossed/Sample_Set_Debossed_Key.csv" (26 rows).
"""
import json, os
from PIL import Image

C = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cat = json.load(open(C + '/catalog.json'))
byid = {p['id']: p for p in cat['products']}

# stand id -> (image prefix, sizes in the set)
SET = [('SIMPLE', 'simple', ['M']), ('BAG', 'bag', ['M']), ('PREROLL', 'preroll', ['3']),
       ('BOTTLE', 'bottle', ['1oz', '4oz', '8oz']), ('JAR', 'jar', ['XS', 'S', 'M', 'L'])]
GREEN = (168, 222, 150)  # light green


def tint(src, dst):
    im = Image.open(src).convert('RGB')
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y]
            lum = (r + g + b) / 3
            w = max(0.0, min(1.0, (150 - lum) / 60))  # 1 = body, 0 = background/shadow
            if w <= 0:
                continue
            shade = 0.70 + 0.30 * max(0.0, min(1.0, (lum - 38) / 40))
            body = tuple(c * shade for c in GREEN)
            px[x, y] = tuple(int(body[i] * w + (r, g, b)[i] * (1 - w)) for i in range(3))
    im.save(dst)


def piece_img(prefix, size, ang, p):
    # existing render key for this stand/size/angle
    v = next(x for x in p['variants'] if x['id'] == size + '-' + ang)
    return v['img']


# drop any earlier run
cat['categories'] = [c for c in cat['categories'] if c['id'] != 'samples']
cat['products'] = [p for p in cat['products'] if not (p['id'] == 'SAMPLESET' or p['id'].startswith('SAMPLE-'))]

tiles = []
new = []
for sid, prefix, sizes in SET:
    src = byid[sid]
    angs = src['axes']['angles']
    vs = []
    for s in sizes:
        for a in angs:
            vid = s + '-' + a['id']
            sv = next(x for x in src['variants'] if x['id'] == vid)
            key = 'sample-' + sv['img']
            tint(C + '/img/' + sv['img'] + '.png', C + '/img/' + key + '.png')
            tiles.append(key)
            vs.append({'id': vid, 'label': sv['label'].replace('Medium', 'Medium'), 'img': key, 'dim': sv.get('dim'),
                       'specs': sv['specs']})
    sz = [x for x in src['axes']['sizes'] if x['id'] in sizes]
    new.append({
        'id': 'SAMPLE-' + sid, 'cat': 'samples', 'name': 'Sample: ' + src['name'], 'tag': 'Light green sample piece',
        'blurb': 'A single light green sample of the ' + src['name'] + ' for the sample set. Order this to replace a '
                 'piece that was lost or damaged. The stand name, size and angle are debossed on the back.',
        'axes': {'sizes': sz, 'angles': angs}, 'fits': src.get('fits', []), 'fitnote': src.get('fitnote', ''),
        'variants': vs,
        'notes': ['Sample pieces are printed in light green, not the regular display color.',
                  'Need the whole set? Order the Full Sample Set instead.'],
    })

# collage for the full set
W, H, cols = 1280, 960, 6
rows = (len(tiles) + cols - 1) // cols
tw, th = W // cols, H // rows
sheet = Image.new('RGB', (W, H), (224, 226, 224))
for i, k in enumerate(tiles):
    t = Image.open(C + '/img/' + k + '.png').convert('RGB')
    t = t.crop((60, 60, 580, 420)).resize((tw, int(tw * 360 / 520)))
    sheet.paste(t, ((i % cols) * tw, (i // cols) * th + (th - t.height) // 2))
sheet = sheet.resize((640, 480))
sheet.save(C + '/img/sample-set.png')

setp = {
    'id': 'SAMPLESET', 'cat': 'samples', 'name': 'Full Sample Set', 'tag': '26 light green pieces, one of every stand and size',
    'blurb': 'One of every stand in every size and angle, printed in light green, with the stand name, size and '
             'angle debossed on the back. Pre-Roll is included in 3 wide only. Print time is two build plates.',
    'hero': 'sample-set',
    'variants': [{'id': 'STD', 'label': '', 'img': 'sample-set', 'specs': {
        'Pieces': '26', 'Color': 'Light green',
        'Marking': 'Stand, size and angle debossed on the back, 0.8 mm deep',
        'Simple Stand': 'Medium, 30 / 45 / 75 degrees (3)',
        'Edge Stand': 'Medium, 30 / 45 / 75 degrees (3)',
        'Pre-Roll Tube Stand': '3 wide, 30 / 45 / 75 degrees (3)',
        'Bottle Stand': '1 oz, 4 oz, 8 oz at 30 / 45 / 75 degrees (9)',
        'Jar Stand': 'XS, S, M, L at 15 / 30 degrees (8)'}}],
    'notes': ['Lost one piece? Order just that piece from the Sample pieces on this page.'],
}
cat['categories'].insert(next(i for i, c in enumerate(cat['categories']) if c['id'] == 'plates'),
                         {'id': 'samples', 'name': 'Sample set'})
cat['products'] = [p for p in cat['products'] if not p.get('soon')][:] + [setp] + new + [p for p in cat['products'] if p.get('soon')]
# keep coming-soon items last
json.dump(cat, open(C + '/catalog.json', 'w'), indent=1, ensure_ascii=True)
print('samples:', len(tiles), 'pieces,', len(new), 'products + set')
