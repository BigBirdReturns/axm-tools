#!/usr/bin/env python3
"""Build one self-contained page from a plant folder. Standard library only.
   python build.py plants/la-criolla            writes out/la-criolla.html
A plant folder holds page.json (the words around the operation) and the operation files it names."""
import argparse, base64, hashlib, html, json, pathlib, re, shutil, sys
R = pathlib.Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('plant', type=pathlib.Path)
parser.add_argument('--output-dir', type=pathlib.Path, default=R / 'out')
parser.add_argument('--publish', action='store_true', help='Write index.html and all linked media for a static route')
args = parser.parse_args()
plant = args.plant
page = json.loads((plant / 'page.json').read_text(encoding='utf-8'))
raw = lambda p: (R / p).read_bytes()
core, donor = raw('engine/core.js'), raw('engine/commons-core.js')
digest = hashlib.sha256(core + b'\n' + donor).hexdigest()   # the same identity rule as the workbench's own build.py
ops = [json.loads((plant / f).read_text(encoding='utf-8')) for f in page['operations']]
js = lambda s: '<script>' + s.replace('</script', r'<\/script') + '</script>'
link = lambda t: re.sub(r'([\w.]+@[\w.]+\w)', r'<a href="mailto:\1">\1</a>', html.escape(t))
scripts = [js(donor.decode()), js(core.decode()), js(raw('operation.js').decode()),
           js('window.AXM_ENGINE=' + json.dumps(digest) + ';window.AXM_OPERATIONS=' + json.dumps(ops, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') + ';'),
           js(raw('app.js').decode())]
def walk():
    # The walk, with every cue set to the moment its word is spoken. Without a recorded voice the pace is a reading pace.
    if not (plant / 'show.json').exists(): return None
    show = json.loads((plant / 'show.json').read_text(encoding='utf-8')); f = plant / 'show-times.json'
    heard = json.loads(f.read_text(encoding='utf-8')) if f.exists() else None
    clean = lambda w: re.sub(r"[^a-z0-9'-]", '', w.lower().replace('\u2019', "'"))
    if heard and [b['say'] for b in show['beats']] != [b['say'] for b in heard['beats']]: sys.exit('show.json and show-times.json say different things: voice it again')
    out, t = [], .7
    for i, b in enumerate(show['beats']):
        if heard: words = heard['beats'][i]['words']
        else:
            t += b.get('rest', .55); words = []
            for w in b['say'].split(): words.append([w, round(t, 2), round(t + .36, 2)]); t += .38 + (.3 if w[-1] in '.?!' else 0)
        def cue(w):
            hit = [x for x in words if clean(x[0]) == clean(w)] or [x for x in words if clean(x[0]).startswith(clean(w))]
            if not hit: sys.exit('%s: "%s" is not said' % (b['id'], w))
            return hit[0][1]
        out.append({'say': b['say'], 't0': words[0][1], 't1': words[-1][2], 'ring': [[cue(r[0]), r[1]] + ([1] if len(r) > 2 else []) for r in b.get('ring', [])], **({'press': [cue(b['press'][0]), b['press'][1]]} if 'press' in b else {}), **({'ask': b['ask']} if 'ask' in b else {})})
    return {'operation': show['operation'], 'voice': heard and heard['file'], 'seconds': round(out[-1]['t1'] + show['voice']['tailOut'], 2), 'close': show.get('close', ''), 'beats': out}
scripts += [js('window.AXM_SHOW=' + json.dumps(walk(), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') + ';'), js(raw('show.js').decode())]
# A plant may bring its own look: fonts and font checks in page.json, brand.css after the common style, logo.svg as its mark.
fonts = page.get('fonts') or ['https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400;500;600;700&display=swap', 'https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@800&display=swap']
checks = page.get('fontChecks') or ['800 40px "Big Shoulders Display"', '500 16px "Libre Franklin"', '700 16px "Libre Franklin"']
scripts.insert(0, js('window.AXM_FONTS=' + json.dumps(checks) + ';'))
mark = page.get('mark') if (plant / 'logo.svg').exists() else None
css = raw('style.css').decode().replace('light-dark(#f6bf1d,#e2a90c)', 'light-dark(%s,%s)' % tuple(page['field'])).replace('background:#f6bf1d', 'background:' + page['field'][0])
if (plant / 'brand.css').exists(): css += '\n' + (plant / 'brand.css').read_text(encoding='utf-8')

media_paths = set()
def media_markup():
    media = page.get('media')
    if not media: return ''
    cards = []
    for item in media['videos']:
        media_paths.update(item[k] for k in ('file', 'poster', 'captions'))
        href, poster, captions = [html.escape(pathlib.Path(item[k]).name) for k in ('file', 'poster', 'captions')]
        title = html.escape(item['title'])
        shape = 'film--portrait' if item.get('portrait') else 'film--wide'
        cards.append('<figure class="film %s"><video controls playsinline preload="none" poster="%s" aria-label="%s"><source src="%s" type="video/mp4"><track kind="captions" src="%s" srclang="en" label="English" default><a href="%s">Open the video</a></video><figcaption><h3>%s</h3><a href="%s" download>Download MP4</a></figcaption></figure>' % (shape, poster, title, href, captions, href, title, href))
    links = []
    for item in media.get('downloads', []):
        media_paths.add(item['file'])
        links.append('<a href="%s" download>%s</a>' % (html.escape(pathlib.Path(item['file']).name), html.escape(item['title'])))
    return '<section class="films band" id="films"><div class="in"><h2>%s</h2><p class="lead">%s</p><div class="film-grid">%s</div><p class="film-downloads">%s</p></div></section>' % (html.escape(media['title']), html.escape(media['description']), ''.join(cards), ' · '.join(links))

out = raw('page.html').decode()
out = out.replace('<!--MEDIA-->', media_markup())
out = out.replace('<!--FONTS-->', '\n'.join('<link rel="stylesheet" href="%s">' % html.escape(u) for u in fonts))
out = out.replace('<!--HEAD-->', '\n<meta name="robots" content="noindex">' if mark and not page.get('index') else '')
out = out.replace('<!--MARK-->', '\n<p class="mark"><img src="data:image/svg+xml;base64,%s" alt="%s"><span>%s</span></p>' % (base64.b64encode((plant / 'logo.svg').read_bytes()).decode(), html.escape(mark['alt']), html.escape(mark['note'], quote=False)) if mark else '')
for k, v in {'{{title}}': html.escape(page['title'], quote=False), '{{search}}': html.escape(page['search']), '{{from}}': html.escape(page['from'], quote=False),
             '{{question}}': html.escape(ops[0]['question'], quote=False), '{{how}}': ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (html.escape(a, quote=False), html.escape(b, quote=False)) for a, b in page['how']), '{{foot}}': ''.join('<p>' + link(t) + '</p>' for t in page['foot']), '/*STYLE*/': css, '<!--SCRIPTS-->': '\n'.join(scripts)}.items():
    out = out.replace(k, v)
f = args.output_dir / ('index.html' if args.publish else plant.resolve().name + '.html'); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(out, encoding='utf-8', newline='\n')
if (plant / 'show.mp3').exists(): shutil.copy(plant / 'show.mp3', f.parent / 'show.mp3')
for relative in sorted(media_paths):
    source = (plant / relative).resolve()
    if not source.is_relative_to(plant.resolve()): sys.exit('Media must be inside its plant folder: ' + relative)
    shutil.copyfile(source, f.parent / source.name)
print(json.dumps({'page': str(f), 'engine_sha256': digest, 'operations': [o['id'] for o in ops], 'bytes': f.stat().st_size, 'sha256': hashlib.sha256(f.read_bytes()).hexdigest()}))
