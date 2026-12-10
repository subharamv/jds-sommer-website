"""Publish day for flagship article 4 (analog utility maps for GIS, scheduled 2027-01-26).

Until this script runs, both article pages are HELD BACK: they are listed in review-pages.json, so
stage_site.py / deploy_main.py leave them out of every deploy and the sitemap does not list them.

What it does (idempotent, safe to re-run):
  1. removes the two pages from review-pages.json (releases the hold)
  2. adds the article card to the Insights pages (en/insights.html, wissen.html)
  3. adds the two articles to llms.txt
  4. rebuilds the German pages, the carousels, the SEO blocks and sitemap.xml
  5. runs deploy_main.py --dry-run and aborts if the file list looks wrong (more than MAX_FILES files
     or anything that is not a page/sitemap/llms/image), then, with --deploy, uploads for real

Usage (from the site folder):
  python tools/deploy/publish_gis_article.py              # steps 1-4 + dry run only, nothing uploaded
  python tools/deploy/publish_gis_article.py --deploy     # same, then upload (needs the date, see below)
  python tools/deploy/publish_gis_article.py --force      # ignore the date guard (rehearsal / early release)

The date guard refuses to run before PUBLISH_DATE unless --force is given, so a mis-fired timer cannot
publish early.

After it has published: submit both URLs in Google Search Console (URL Inspection > Request indexing):
  https://www.jds-sommer.de/insights/analoge-leitungsplaene-fuer-gis-digitalisieren
  https://www.jds-sommer.de/en/insights/digitizing-analog-utility-maps-for-gis
and commit tools/deploy/main-manifest.json."""
import datetime, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(os.path.dirname(HERE))
PUBLISH_DATE = datetime.date(2027, 1, 26)
MAX_FILES = 60
HELD = ['en/insights/digitizing-analog-utility-maps-for-gis.html', 'insights/analoge-leitungsplaene-fuer-gis-digitalisieren.html']
SAFE_EXT = ('.html', '.xml', '.txt', '.webp', '.jpg')
sys.stdout.reconfigure(encoding='utf-8')
DEPLOY, FORCE = '--deploy' in sys.argv, '--force' in sys.argv

if datetime.date.today() < PUBLISH_DATE and not FORCE:
    sys.exit(f'Not before {PUBLISH_DATE} (today is {datetime.date.today()}). Use --force to override.')


def rd(rel):
    return open(os.path.join(SITE, rel), encoding='utf-8').read()


def wr(rel, s):
    open(os.path.join(SITE, rel), 'w', encoding='utf-8', newline='').write(s)


def run(*args):
    r = subprocess.run([sys.executable, *args], cwd=SITE, capture_output=True, text=True, encoding='utf-8')
    print(r.stdout[-1500:])
    if r.returncode:
        sys.exit(f'FAILED: {" ".join(args)}\n{r.stderr[-1500:]}')
    return r.stdout


# 0. baseline: before touching anything, only the two new images and the sitemap may be waiting for upload.
#    Anything else means another batch is undeployed; it must not ride along with this article.
base_out = run(os.path.join('tools', 'deploy', 'deploy_main.py'), '--dry-run')
base = set(re.findall(r'^\s+(?:new|upd)\s+(\S+)', base_out, re.M))
ok_base = {'sitemap.xml', 'assets/img/insights/analog-utility-maps-gis.webp', 'assets/img/og/analog-utility-maps-gis.jpg'}
if base - ok_base:
    sys.exit(f'ABORT: other undeployed changes are waiting: {sorted(base - ok_base)}. Deploy or review them first. Nothing changed.')

# 1. release the hold
rp = os.path.join('tools', 'deploy', 'review-pages.json')
held = json.loads(rd(rp) or '{}')
for h in HELD:
    held.pop(h, None)
wr(rp, json.dumps(held, indent=1) if held else '{}')
print('hold released:', HELD)

# 2. Insights cards: clone every card of the previous article (Scan-to-BIM for surveyors, 2026-12-10) in front of itself
CARD = {
    'en': dict(file='en/insights.html', key='insights/scan-to-bim-partner-for-land-surveyors.html', new='insights/digitizing-analog-utility-maps-for-gis.html',
               title='Digitizing Analog Utility Maps for GIS: Costs &amp; 10 Pitfalls', label='GIS', date='26 Jan 2027',
               text='Realistic prices per map sheet and substation detail, a proven pilot and batch workflow, and the 10 most common pitfalls when moving analog utility plans into GIS.',
               tags='<li>GIS</li><li>Costs</li><li>DWG</li>',
               alt='Folded analog utility map turning into a clean colour-coded GIS layer over an aerial view', tabs=('All', 'Articles')),
    'de': dict(file='wissen.html', key='insights/scan-to-bim-partner-fuer-vermessungsbueros.html', new='insights/analoge-leitungsplaene-fuer-gis-digitalisieren.html',
               title='Analoge Netz- &amp; Trassenpläne für GIS digitalisieren: Kosten', label='GIS', date='26 Jan 2027',
               text='Realistische Preise pro Kartenblatt und Stationsdetail, ein bewährter Pilot- und Chargen-Ablauf und die 10 häufigsten Fehler bei der Überführung analoger Leitungspläne ins GIS.',
               tags='<li>GIS</li><li>Kosten</li><li>DWG</li>',
               alt='Gefalteter analoger Leitungsplan wird zur sauberen, farblich gegliederten GIS-Ebene über einem Luftbild', tabs=('Alle', 'Fachartikel')),
}
for lang, c in CARD.items():
    s = rd(c['file'])
    if c['new'] in s:
        print(c['file'], ': card already there')
        continue
    n = 0

    def transform(b):
        b = b.replace(c['key'], c['new'])
        b = b.replace('assets/img/services/3d-scan-to-bim.webp', 'assets/img/insights/analog-utility-maps-gis.webp')
        b = re.sub(r'(alt=")[^"]*"', lambda x: x.group(1) + c['alt'] + '"', b, count=1)
        b = re.sub(r'(<h3><a [^>]*>).*?(</a></h3>)', lambda x: x.group(1) + c['title'] + x.group(2), b, count=1, flags=re.S)
        b = re.sub(r'(</h3>\s*<p>).*?(</p>)', lambda x: x.group(1) + c['text'] + x.group(2), b, count=1, flags=re.S)
        b = b.replace('2026-12-10', '2027-01-26')
        b = re.sub(r'(<time datetime="2027-01-26">)[^<]*', lambda x: x.group(1) + c['date'], b)
        b = re.sub(r'(<span>|<span class="ins-rcard__label">)(3D &amp; BIM)(</span>)', lambda x: x.group(1) + c['label'] + x.group(3), b)
        b = re.sub(r'<ul class="post-card__tags">.*?</ul>', '<ul class="post-card__tags">' + c['tags'] + '</ul>', b, flags=re.S)
        return b.replace('id="post-surveyor-partner"', 'id="post-gis-utility-maps"').replace('data-topic="3d"', 'data-topic="formats"')

    # a card block = <article ...> ... key ... </article>; the new card goes in front of the old one
    pat = re.compile(r' *<article class="(?:ins-strip__card|ins-rcard|post-card)"(?:(?!</article>).)*?' + re.escape(c['key']) + r'.*?</article>', re.S)

    def both(m):
        global n
        n += 1
        return transform(m.group(0)) + '\n' + m.group(0)
    s = pat.sub(both, s)
    # tab counters: "All 4" / "Articles 3" -> +1
    for t in c['tabs']:
        s = re.sub(r'(>' + t + r' <small>)(\d+)(</small>)', lambda x: x.group(1) + str(int(x.group(2)) + 1) + x.group(3), s)
    wr(c['file'], s)
    print(c['file'], ': cards added:', n)

# 3. llms.txt
ll = rd('llms.txt')
if 'digitizing-analog-utility-maps-for-gis' not in ll:
    anchor = '- [What is CAD Digitalisation?]'
    add = ('- [Digitizing Analog Utility Maps for GIS: Costs & 10 Pitfalls](https://www.jds-sommer.de/en/insights/digitizing-analog-utility-maps-for-gis): '
           'typically EUR 350 to 650 net per map sheet (real-world average about EUR 440 per network plan plus about EUR 175 per route corridor map), '
           'substation detail insets at 1:250 EUR 200 to 1,150 net (average about EUR 560); 4-sheet pilot, batch delivery, 10 common pitfalls; DWG/DXF on ALK/ALKIS base maps\n'
           '- [Analoge Netz- & Trassenpläne für GIS digitalisieren: Kosten (German)](https://www.jds-sommer.de/insights/analoge-leitungsplaene-fuer-gis-digitalisieren)\n')
    assert anchor in ll
    wr('llms.txt', ll.replace(anchor, add + anchor, 1))
    print('llms.txt updated')

# 4. rebuild
run(os.path.join('tools', 'i18n', 'build_de.py'))
run(os.path.join('tools', 'seo', 'build_seo.py'))

# 5. dry run + guard
out = run(os.path.join('tools', 'deploy', 'deploy_main.py'), '--dry-run')
files = re.findall(r'^\s+(?:new|upd)\s+(\S+)', out, re.M)
for h in HELD:
    if h not in files:
        sys.exit(f'ABORT: {h} is not in the deploy list. Nothing uploaded.')
odd = [f for f in files if not f.endswith(SAFE_EXT)]
if len(files) > MAX_FILES or odd:
    sys.exit(f'ABORT: unexpected deploy list ({len(files)} files, unexpected: {odd}). Check by hand; nothing uploaded.')
print(f'dry run OK: {len(files)} files')
if DEPLOY:
    run(os.path.join('tools', 'deploy', 'deploy_main.py'))
    print('PUBLISHED. Now: submit both URLs in Google Search Console and commit main-manifest.json.')
else:
    print('Not uploaded (no --deploy).')
