"""Reusable "latest insights" carousel for the home page and the solution pages.

Source of truth: the article cards (<article class="post-card" data-type data-topic data-date>)
on the Insights page: en/insights.html for English, wissen.html for German. Whatever is published
there (blog posts, articles and, once they go live, case studies) is pulled into a carousel block
and written into the pages listed in PAGES below. The block reuses the existing carousel
(`data-ins-row` in main.js, `.ins-row` / `.ins-rcard` in style.css), so it needs no new JS or CSS.

Each page gets the cards that match its topic first (newest first), topped up with the latest
other posts so the carousel is never nearly empty. The home page shows the latest posts of all topics.

The block sits between <!-- latest-insights --> markers directly before the FAQ section and is
rewritten on every run, so the script can be run any number of times.

Usage (from the site folder):
    python tools/seo/build_latest.py
It also runs at the end of tools/i18n/build_de.py. To add the block to another page, add a line
to PAGES (the page must have a <section class="section faq"> to insert before).

Case studies: they stay out of the carousel as long as the Insights page does not list them.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(os.path.dirname(HERE))
sys.stdout.reconfigure(encoding='utf-8')

START, END = '<!-- latest-insights -->', '<!-- /latest-insights -->'
ANCHOR = re.compile(r'^( *)<section class="section faq"', re.M)
# Industry pages: the carousel goes before the "Related industries" section. Their old hand-written
# insights section is replaced by the generated block.
ANCHOR_IND = re.compile(r'^( *)<section class="section ind-overview ind-related"', re.M)
LEGACY = re.compile(r'[ ]*<!-- INSIGHTS & ARTICLES -->\n[ ]*<section class="section ind-insights">.*?</section>\n\n?', re.S)
MIN_CARDS = 4      # topic matches are topped up to this many cards
MAX_CARDS = 8

# English page -> German page, topics (None = all), and the heading per language
PAGES = {
    'index.html': ('index.html', None, {
        'en': ('Insights', 'Latest <em>insights</em> from our team.',
               'Blog posts and in-depth articles on CAD digitalisation, Scan-to-BIM and engineering data.'),
        'de': ('Wissen', 'Aktuelle <em>Einblicke</em> aus unserem Team.',
               'Blogbeiträge und Fachartikel zu CAD-Digitalisierung, Scan-to-BIM und Engineering-Daten.')}),
    '2d-cad-digitizing.html': ('2d-cad-digitalisierung.html', ['2d', 'process'], {
        'en': ('Related insights', 'Know-how on <em>2D CAD</em> digitalisation.', 'Articles and practical tips related to this service.'),
        'de': ('Passende Beiträge', 'Praxiswissen zur <em>2D-CAD</em>-Digitalisierung.', 'Artikel und praktische Tipps zu dieser Leistung.')}),
    '3d-bim-modeling.html': ('3d-bim-modellierung.html', ['3d'], {
        'en': ('Related insights', 'Know-how on <em>3D and BIM</em> modelling.', 'Articles and practical tips related to this service.'),
        'de': ('Passende Beiträge', 'Praxiswissen zur <em>3D- und BIM</em>-Modellierung.', 'Artikel und praktische Tipps zu dieser Leistung.')}),
    '3d-cad-reverse-engineering.html': ('3d-cad-reverse-engineering.html', ['3d'], {
        'en': ('Related insights', 'Know-how on <em>3D CAD</em> modelling.', 'Articles and practical tips related to this service.'),
        'de': ('Passende Beiträge', 'Praxiswissen zur <em>3D-CAD</em>-Modellierung.', 'Artikel und praktische Tipps zu dieser Leistung.')}),
    'as-built-facility-documentation.html': ('bestandsdokumentation.html', ['3d', '2d'], {
        'en': ('Related insights', 'Know-how on <em>as-built</em> documentation.', 'Articles and practical tips related to this service.'),
        'de': ('Passende Beiträge', 'Praxiswissen zur <em>Bestandsdokumentation</em>.', 'Artikel und praktische Tipps zu dieser Leistung.')}),
    'gis-infrastructure-data.html': ('gis-infrastrukturdaten.html', ['formats'], {
        'en': ('Related insights', 'Know-how on <em>GIS and infrastructure</em> data.', 'Articles and practical tips related to this service.'),
        'de': ('Passende Beiträge', 'Praxiswissen zu <em>GIS- und Infrastrukturdaten</em>.', 'Artikel und praktische Tipps zu dieser Leistung.')}),
    'drawing-document-digitisation.html': ('zeichnungs-dokumentendigitalisierung.html', ['2d', 'process'], {
        'en': ('Related insights', 'Know-how on <em>drawing</em> digitisation.', 'Articles and practical tips related to this service.'),
        'de': ('Passende Beiträge', 'Praxiswissen zur <em>Zeichnungs</em>digitalisierung.', 'Artikel und praktische Tipps zu dieser Leistung.')}),
    # Industry pages (carousel before "Related industries", replaces the old hand-written section)
    'industries/index.html': ('branchen/index.html', None, {'en': ('Insights & articles', 'Know-how for <em>every industry</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>jede Branche</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}),
    'industries/manufacturing.html': ('branchen/industrie-fertigung.html', ['2d', 'formats'], {'en': ('Insights & articles', 'Know-how for <em>manufacturing</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>Industrie und Fertigung</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/energy-utilities.html': ('branchen/energie-versorgung.html', ['3d', 'formats'], {'en': ('Insights & articles', 'Know-how for <em>energy and utilities</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>Energie und Versorgung</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/public-sector.html': ('branchen/oeffentliche-hand.html', ['2d', 'formats'], {'en': ('Insights & articles', 'Know-how for <em>the public sector</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>die öffentliche Hand</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/construction-architecture.html': ('branchen/bauwesen-architektur.html', ['3d', '2d'], {'en': ('Insights & articles', 'Know-how for <em>construction and architecture</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>Bauwesen und Architektur</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/real-estate-facility-management.html': ('branchen/immobilien-facility-management.html', ['2d', '3d'], {'en': ('Insights & articles', 'Know-how for <em>real estate and facility management</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>Immobilien und Facility Management</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/healthcare.html': ('branchen/gesundheitswesen.html', ['2d', 'process'], {'en': ('Insights & articles', 'Know-how for <em>healthcare</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>das Gesundheitswesen</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/education-research.html': ('branchen/bildung-forschung.html', ['2d', 'process'], {'en': ('Insights & articles', 'Know-how for <em>education and research</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>Bildung und Forschung</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/transport-infrastructure.html': ('branchen/verkehr-infrastruktur.html', ['3d', 'formats'], {'en': ('Insights & articles', 'Know-how for <em>transport and infrastructure</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>Verkehr und Infrastruktur</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
    'industries/heritage.html': ('branchen/denkmalschutz.html', ['3d', '2d'], {'en': ('Insights & articles', 'Know-how for <em>heritage conservation</em>.', 'Articles and practical tips on turning existing documentation into usable data.'),
        'de': ('Wissen & Fachartikel', 'Know-how für <em>den Denkmalschutz</em>.', 'Fachartikel und praktische Tipps, wie sich vorhandene Dokumentation in nutzbare Daten verwandelt.')}, ANCHOR_IND),
}
SOURCE = {'en': 'en/insights.html', 'de': 'wissen.html'}
UI = {'en': dict(prev='Previous', next='Next', all='All insights', soon='Coming soon'),
      'de': dict(prev='Zurück', next='Weiter', all='Alle Beiträge', soon='Demnächst')}
ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>'


def read(rel):
    return open(os.path.join(SITE, rel), encoding='utf-8').read()


def cards(lang):
    """Published posts from the Insights page, newest first."""
    s = read(SOURCE[lang])
    out = []
    for m in re.finditer(r'<article class="post-card"([^>]*)>(.*?)</article>', s, re.S):
        attrs, body = m.groups()
        a = lambda k: (re.search(k + r'="([^"]*)"', attrs) or [None, ''])[1]
        g = lambda rx: (re.search(rx, body, re.S) or [None, ''])[1].strip()
        out.append(dict(
            id=a('id'), type=a('data-type'), topic=a('data-topic'), date=a('data-date'),
            img=g(r'<img ([^>]*?)/?>'), badge=g(r'class="post-card__badge">([^<]*)<'),
            time=g(r'(<time[^>]*>[^<]*</time>)'), href=g(r'<h3><a href="([^"]*)"'),
            title=g(r'<h3><a [^>]*>(.*?)</a></h3>'), text=g(r'</h3>\s*<p>(.*?)</p>'),
            cta=g(r'class="ins-rcard__cta">([^<]*?)\s*<i')))
    return sorted(out, key=lambda c: c['date'], reverse=True)


def pick(all_cards, topics):
    if not topics:
        return all_cards[:MAX_CARDS]
    first = [c for c in all_cards if c['topic'] in topics]
    rest = [c for c in all_cards if c not in first]
    return (first + rest[:max(0, MIN_CARDS - len(first))])[:MAX_CARDS]


def rebase(v, depth):
    """A URL from the Insights page as seen from a page `depth` folders deeper."""
    return v if not v or depth == 0 or re.match(r'^(https?:|mailto:|tel:|data:|#|/)', v) else '../' * depth + v


def render(lang, topics, head, posts, depth=0):
    eyebrow, h2, lead = head
    ui = UI[lang]
    out = ['    ' + START,
           '    <section class="section ind-insights latest-insights">',
           '      <div class="container ins-row" data-ins-row data-row-auto>',
           '        <div class="ind-insights__head" data-reveal>',
           '          <header class="section-head">',
           f'            <p class="eyebrow"><span class="eyebrow__line"></span>{eyebrow}</p>',
           f'            <h2 class="h2">{h2}</h2>',
           f'            <p class="section-head__lead">{lead}</p>',
           '          </header>',
           '          <div class="ins-row__btns">',
           f'            <button type="button" class="ins-arrow" data-row-prev aria-label="{ui["prev"]}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>',
           f'            <button type="button" class="ins-arrow" data-row-next aria-label="{ui["next"]}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>',
           '          </div>',
           '        </div>',
           '        <div class="ins-row__track" data-row-track data-reveal>']
    for c in posts:
        out += [f'          <article class="ins-rcard" data-type="{c["type"]}" data-topic="{c["topic"]}" data-date="{c["date"]}">',
                '            <div class="ins-rcard__media">',
                '              <img ' + re.sub(r'src="([^"]*)"', lambda m: 'src="' + rebase(m.group(1), depth) + '"', c["img"]) + '>',
                '            </div>',
                '            <div class="ins-rcard__body">',
                f'              <p class="ins-rcard__meta"><span class="ins-rcard__label">{c["badge"]}</span>{c["time"]}</p>',
                f'              <h3><a href="{rebase(c["href"], depth)}" class="post-card__link">{c["title"]}</a></h3>',
                f'              <p>{c["text"]}</p>',
                f'              <span class="ins-rcard__cta">{c["cta"]} <i class="ins-rcard__go" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></i></span>',
                '            </div>',
                '          </article>']
    href = rebase('insights.html' if lang == 'en' else 'wissen.html', depth)
    out += ['        </div>',
            f'        <p class="ind-insights__all" data-reveal><a href="{href}" class="btn btn--ghost">{ui["all"]} {ARROW}</a></p>',
            '      </div>',
            '    </section>',
            '    ' + END, '']
    return '\n'.join(out) + '\n'


def strip(s):
    """Remove the block (used by build_de.py so the English copy is not treated as page text)."""
    return re.sub(r'[ ]*' + re.escape(START) + r'.*?' + re.escape(END) + r'\n\n?', '', s, flags=re.S)


def apply(rel, lang, topics, head, posts, anchor=ANCHOR):
    path = os.path.join(SITE, rel)
    s = strip(open(path, encoding='utf-8').read())
    s = LEGACY.sub('', s) if anchor is ANCHOR_IND else s
    m = anchor.search(s)
    if not m:
        print('  no anchor section in', rel, '- skipped')
        return False
    depth = rel.count('/') - (1 if lang == 'en' else 0)   # folders below the Insights page
    new = s[:m.start()] + render(lang, topics, head[lang], posts, depth) + s[m.start():]
    if new == open(path, encoding='utf-8').read():
        return False
    open(path, 'w', encoding='utf-8', newline='').write(new)
    return True


def main():
    data = {lang: cards(lang) for lang in ('en', 'de')}
    assert data['en'] and len(data['en']) == len(data['de']), 'Insights page cards differ between en and de'
    n = 0
    for en, (de, topics, head, *anc) in PAGES.items():
        for lang, rel in (('en', 'en/' + en), ('de', de)):
            if not os.path.exists(os.path.join(SITE, rel)):
                continue
            changed = apply(rel, lang, topics, head, pick(data[lang], topics), *anc)
            n += changed
            print(('updated ' if changed else 'unchanged ') + rel)
    print(f'latest-insights: {n} page(s) written, {len(data["en"])} posts in the feed')


if __name__ == '__main__':
    main()
