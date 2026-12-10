"""Write the SEO head tags of every page and the sitemap.

Each page gets a block between <!-- seo --> and <!-- /seo --> right after its
og:type tag: canonical URL, hreflang pairs, Open Graph / X card tags, PNG
icons, site verification tags, the analytics scripts and schema.org JSON-LD
(WebSite, WebPage, BreadcrumbList from the visible breadcrumb, Service with
prices on the service pages). The block is
rewritten on every run, so edit this file, not the pages. sitemap.xml lists
every page that is not noindex, with its language alternates.

German pages (the default language) sit in the site root, English pages in en/.

Usage (from the site folder):
    python tools/seo/build_seo.py

tools/i18n/build_de.py runs this automatically after rebuilding the German pages.
"""
import hashlib, html, json, os, posixpath, re, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(os.path.dirname(HERE))


def page_url(file):
    """Public path of a page, without .html: 'index.html' -> '', 'impressum.html' -> 'impressum',
    'en/index.html' -> 'en/', 'en/imprint.html' -> 'en/imprint'.
    The deployed site uses these clean URLs (the staging step strips .html from the links as well)."""
    if file.endswith('index.html'):
        return file[:-len('index.html')]
    return file[:-len('.html')] if file.endswith('.html') else file


def relative(file, target):
    """Relative href from page `file` to `target` (a path from the site root)."""
    return '../' * file.count('/') + target

# --- Settings: fill these in and rerun -------------------------------------
ORIGIN = 'https://www.jds-sommer.de/'
# Google Analytics 4 measurement ID ("G-..."). Set it and the cookie banner appears;
# GA4 only loads after a visitor accepts (assets/js/consent.js).
GA4_ID = 'G-ZPBSYJC3V3'
# Ahrefs Web Analytics key (the data-key of its snippet). Cookieless, so it loads without consent.
AHREFS_ANALYTICS_KEY = ''
# Content of the <meta name="ahrefs-site-verification"> tag from Ahrefs Site Audit / Webmaster Tools
AHREFS_VERIFICATION = ''
# Content of <meta name="google-site-verification">; not needed if Search Console is verified by DNS
GOOGLE_VERIFICATION = ''
X_HANDLE = '@JDS_Sommer'
# ---------------------------------------------------------------------------

# Every page: (file, language, key of its translation pair or None)
PAGES = [
    ('en/index.html', 'en', 'home'),
    ('index.html', 'de', 'home'),
    ('en/2d-cad-digitizing.html', 'en', '2d'),
    ('2d-cad-digitalisierung.html', 'de', '2d'),
    ('en/3d-bim-modeling.html', 'en', '3d'),
    ('3d-bim-modellierung.html', 'de', '3d'),
    ('en/3d-cad-reverse-engineering.html', 'en', '3dcad'),
    ('3d-cad-reverse-engineering.html', 'de', '3dcad'),
    ('en/as-built-facility-documentation.html', 'en', 'asbuilt'),
    ('bestandsdokumentation.html', 'de', 'asbuilt'),
    ('en/gis-infrastructure-data.html', 'en', 'gis'),
    ('gis-infrastrukturdaten.html', 'de', 'gis'),
    # Sub-service pages
    ('en/2d-cad-digitizing/paper-pdf-to-cad.html', 'en', 'sub-2d-paper-pdf-to-cad'),
    ('2d-cad-digitalisierung/papier-pdf-zu-cad.html', 'de', 'sub-2d-paper-pdf-to-cad'),
    ('en/2d-cad-digitizing/cafm-data-preparation.html', 'en', 'sub-2d-cafm'),
    ('2d-cad-digitalisierung/cafm-datenaufbereitung.html', 'de', 'sub-2d-cafm'),
    ('en/2d-cad-digitizing/point-cloud-to-2d-cad.html', 'en', 'sub-2d-point-cloud'),
    ('2d-cad-digitalisierung/punktwolke-zu-2d-cad.html', 'de', 'sub-2d-point-cloud'),
    ('en/2d-cad-digitizing/2d-cad-engineering-drawings.html', 'en', 'sub-2d-engineering-drawings'),
    ('2d-cad-digitalisierung/2d-cad-konstruktionszeichnungen.html', 'de', 'sub-2d-engineering-drawings'),
    ('en/2d-cad-digitizing/cad-restructuring-standardisation.html', 'en', 'sub-2d-restructuring'),
    ('2d-cad-digitalisierung/cad-umstrukturierung-standardisierung.html', 'de', 'sub-2d-restructuring'),
    ('en/3d-bim-modeling/scan-to-bim.html', 'en', 'sub-3d-scan-to-bim'),
    ('3d-bim-modellierung/scan-to-bim.html', 'de', 'sub-3d-scan-to-bim'),
    ('en/3d-bim-modeling/cad-to-bim.html', 'en', 'sub-3d-cad-to-bim'),
    ('3d-bim-modellierung/cad-to-bim.html', 'de', 'sub-3d-cad-to-bim'),
    ('en/3d-bim-modeling/as-built-bim-modelling.html', 'en', 'sub-3d-as-built'),
    ('3d-bim-modellierung/bestands-bim-modellierung.html', 'de', 'sub-3d-as-built'),
    ('en/3d-bim-modeling/industrial-facility-bim-modelling.html', 'en', 'sub-3d-industrial'),
    ('3d-bim-modellierung/bim-modellierung-industrieanlagen.html', 'de', 'sub-3d-industrial'),
    ('en/drawing-document-digitisation.html', 'en', 'docs'),
    ('zeichnungs-dokumentendigitalisierung.html', 'de', 'docs'),
    ('en/about-us.html', 'en', 'about'),
    ('ueber-uns.html', 'de', 'about'),
    ('en/contact.html', 'en', 'contact'),
    ('kontakt.html', 'de', 'contact'),
    ('en/insights.html', 'en', 'insights'),
    ('wissen.html', 'de', 'insights'),
    ('en/faq.html', 'en', 'faq'),
    ('faq.html', 'de', 'faq'),
    ('en/glossary.html', 'en', 'glossary'),
    ('glossar.html', 'de', 'glossary'),
    ('en/industries/index.html', 'en', 'industries'),
    ('branchen/index.html', 'de', 'industries'),
    ('en/industries/manufacturing.html', 'en', 'industries-manufacturing'),
    ('branchen/industrie-fertigung.html', 'de', 'industries-manufacturing'),
    ('en/industries/energy-utilities.html', 'en', 'industries-energy-utilities'),
    ('branchen/energie-versorgung.html', 'de', 'industries-energy-utilities'),
    ('en/industries/public-sector.html', 'en', 'industries-public-sector'),
    ('branchen/oeffentliche-hand.html', 'de', 'industries-public-sector'),
    ('en/industries/construction-architecture.html', 'en', 'industries-construction-architecture'),
    ('branchen/bauwesen-architektur.html', 'de', 'industries-construction-architecture'),
    ('en/industries/real-estate-facility-management.html', 'en', 'industries-real-estate-facility-management'),
    ('branchen/immobilien-facility-management.html', 'de', 'industries-real-estate-facility-management'),
    ('en/industries/healthcare.html', 'en', 'industries-healthcare'),
    ('branchen/gesundheitswesen.html', 'de', 'industries-healthcare'),
    ('en/industries/education-research.html', 'en', 'industries-education-research'),
    ('branchen/bildung-forschung.html', 'de', 'industries-education-research'),
    ('en/industries/transport-infrastructure.html', 'en', 'industries-transport-infrastructure'),
    ('branchen/verkehr-infrastruktur.html', 'de', 'industries-transport-infrastructure'),
    ('en/industries/heritage.html', 'en', 'industries-heritage'),
    ('branchen/denkmalschutz.html', 'de', 'industries-heritage'),
    ('en/insights/what-is-cad-digitalisation.html', 'en', 'article-what-is-cad'),
    ('wissen/was-ist-cad-digitalisierung.html', 'de', 'article-what-is-cad'),
    ('en/insights/preparing-drawings-for-digitalisation.html', 'en', 'article-preparing-drawings'),
    ('wissen/zeichnungen-fuer-die-digitalisierung-vorbereiten.html', 'de', 'article-preparing-drawings'),
    ('en/insights/how-much-does-scan-to-bim-cost.html', 'en', 'article-scan-to-bim-cost'),
    ('insights/was-kostet-scan-to-bim.html', 'de', 'article-scan-to-bim-cost'),
    ('en/insights/convert-pdf-to-dwg-cost.html', 'en', 'article-pdf-to-dwg-cost'),
    ('insights/pdf-in-dwg-umwandeln-kosten.html', 'de', 'article-pdf-to-dwg-cost'),
    ('en/insights/digitizing-analog-utility-maps-for-gis.html', 'en', 'article-gis-utility-maps'),
    ('insights/analoge-leitungsplaene-fuer-gis-digitalisieren.html', 'de', 'article-gis-utility-maps'),
    ('en/insights/scan-to-bim-partner-for-land-surveyors.html', 'en', 'article-surveyor-partner'),
    ('insights/scan-to-bim-partner-fuer-vermessungsbueros.html', 'de', 'article-surveyor-partner'),
    ('en/imprint.html', 'en', 'imprint'),
    ('impressum.html', 'de', 'imprint'),
    ('en/privacy-policy.html', 'en', 'privacy'),
    ('datenschutz.html', 'de', 'privacy'),
    ('en/terms-and-conditions.html', 'en', 'terms'),
    ('agb.html', 'de', 'terms'),
]
LOCALE = {'en': 'en_GB', 'de': 'de_DE'}
OG_IMAGE = {'en': 'assets/img/og/jds-sommer-en.png', 'de': 'assets/img/og/jds-sommer-de.png'}
OG_ALT = {'en': 'JDS Sommer: engineering data and BIM conversion from Frankfurt am Main',
          'de': 'JDS Sommer: Engineering-Daten und BIM-Konvertierung aus Frankfurt am Main'}
# Landing pages get their own 1200x630 card (assets/img/og/<card>-<lang>.png, rendered 2026-12-04
# with headless Chrome from a one-off HTML layout matching the company card); every other page uses the company card above.
OG_CARDS = {
    'scan-to-bim': {'en': 'Scan-to-BIM: point clouds to Revit and IFC BIM models, LOD 100 to 500',
                    'de': 'Scan to BIM: Punktwolken zu Revit- und IFC-BIM-Modellen, LOD 100 bis 500'},
    '2d-cad': {'en': '2D CAD digitisation: PDF and paper plans converted to DWG',
               'de': '2D-CAD-Digitalisierung: PDF und Papierpläne in DWG umwandeln'},
    'reverse-engineering': {'en': 'Reverse engineering: from 3D scan to parametric CAD model',
                            'de': 'Reverse Engineering: vom 3D-Scan zum parametrischen CAD-Modell'},
    'bestandsdokumentation': {'en': 'As-built and facility documentation, CAFM data in CAD',
                              'de': 'Bestands- und Facility-Dokumentation, CAFM-Bestandsdaten in CAD'},
}


# Insights articles that get their Article JSON-LD from here (headline = <title> without " | JDS Sommer",
# description = meta description), their own hero image and their own social card (1200x630).
ARTICLES = {
    'article-scan-to-bim-cost': {
        'published': '2026-12-04', 'modified': '2026-12-04',
        'hero': ('assets/img/insights/scan-to-bim-cost.webp', 1600, 900),
        'og': ('assets/img/og/scan-to-bim-cost.jpg', 1200, 630),
        'alt': {'en': 'Scan-to-BIM: laser scan point cloud of a commercial building turning into a clean BIM model with architecture and MEP',
                'de': 'Scan-to-BIM: Laserscan-Punktwolke eines Gewerbegebäudes wird zum klaren BIM-Modell mit Architektur und TGA'},
        'section': {'en': 'Scan-to-BIM', 'de': 'Scan-to-BIM'},
        'keywords': {'en': ['Scan-to-BIM cost', 'Scan-to-BIM pricing', 'point cloud to BIM', 'Level of Development', 'LOD 300', 'BIM modeling', 'MEP'],
                     'de': ['Scan-to-BIM Kosten', 'Was kostet Scan-to-BIM', 'Punktwolke zu BIM', 'Level of Development', 'LOD 300', 'BIM-Modellierung', 'TGA']},
    },
    'article-pdf-to-dwg-cost': {
        'published': '2026-12-07', 'modified': '2026-12-07',
        'about': 'PDF to DWG conversion (2D CAD digitization)',
        'hero': ('assets/img/insights/pdf-to-dwg-cost.webp', 1600, 900),
        'og': ('assets/img/og/pdf-to-dwg-cost.jpg', 1200, 630),
        'alt': {'en': 'PDF to DWG: a yellowed paper HVAC blueprint with handwritten notes turning into a crisp dark-navy CAD floor plan with glowing DWG layers',
                'de': 'PDF in DWG: ein vergilbter HKLS-Bauplan mit handschriftlichen Notizen wird zum präzisen CAD-Grundriss mit leuchtenden DWG-Layern'},
        'section': {'en': '2D CAD', 'de': '2D-CAD'},
        'keywords': {'en': ['convert PDF to DWG', 'PDF to DWG cost', 'paper drawing to CAD', '2D CAD digitization', 'DWG', 'DXF', 'DGN', 'Allplan', 'CAFM'],
                     'de': ['PDF in DWG umwandeln', 'PDF in DWG Kosten', 'Papierplan in CAD', '2D-CAD-Digitalisierung', 'DWG', 'DXF', 'DGN', 'Allplan', 'CAFM']},
    },
    'article-surveyor-partner': {
        'published': '2026-12-10', 'modified': '2026-12-10',
        'about': 'White-label Scan-to-BIM and CAD partnership for land surveying firms',
        'hero': ('assets/img/services/3d-scan-to-bim.webp', 1400, 788),
        'og': ('assets/img/og/scan-to-bim-surveyors.jpg', 1200, 630),
        'alt': {'en': 'Scan-to-BIM for surveyors: the laser scan point cloud of a historic brick building turning into a sectioned BIM model with floors, stairs and building services',
                'de': 'Scan-to-BIM für Vermessungsbüros: die Laserscan-Punktwolke eines historischen Backsteingebäudes wird zum aufgeschnittenen BIM-Modell mit Geschossen, Treppen und Haustechnik'},
        'section': {'en': 'Scan-to-BIM', 'de': 'Scan-to-BIM'},
        'keywords': {'en': ['Scan-to-BIM for surveyors', 'white-label BIM partner', 'point cloud to BIM outsourcing', 'land surveying', 'Revit', 'IFC', 'LOD 300', 'E57', 'RCP'],
                     'de': ['Scan-to-BIM Vermessungsbüro', 'White-Label CAD-Partner', 'Punktwolke auswerten lassen', 'ÖbVI', 'Revit', 'IFC', 'LOD 300', 'E57', 'RCP']},
    },
    # Scheduled flagship article (goes live 2027-01-26; held back via tools/deploy/review-pages.json until then)
    'article-gis-utility-maps': {
        'published': '2027-01-26', 'modified': '2027-01-26',
        'about': 'GIS digitization of analog utility maps (network and route plans)',
        'hero': ('assets/img/insights/analog-utility-maps-gis.webp', 1400, 788),
        'og': ('assets/img/og/analog-utility-maps-gis.jpg', 1200, 630),
        'alt': {'en': 'Digitizing analog utility maps for GIS: a folded, hand-annotated network map turning into a clean colour-coded GIS layer over an aerial street view',
                'de': 'Analoge Leitungspläne für GIS digitalisieren: ein gefalteter, handbeschrifteter Netzplan wird zur sauberen, farblich gegliederten GIS-Ebene über einem Luftbild'},
        'section': {'en': 'GIS & Infrastructure Data', 'de': 'GIS & Bestandsdaten'},
        'keywords': {'en': ['digitize analog utility maps', 'utility maps to GIS', 'network plan digitization', 'route corridor map', 'GIS data capture', 'substation detail', 'ALKIS', 'DWG', 'DXF'],
                     'de': ['analoge Leitungspläne digitalisieren', 'Netzpläne GIS digitalisieren', 'Trassenplan', 'Netzplan Digitalisierung', 'GIS-Datenerfassung', 'Stationsausschnitte', 'ALKIS', 'DWG', 'DXF']},
    },
}
AUTHOR = {'@type': 'Organization', '@id': ORIGIN + '#organization', 'name': 'JDS Sommer GmbH', 'url': ORIGIN}


def og_card(pair):
    if pair == '3d' or (pair or '').startswith('sub-3d-'):
        return 'scan-to-bim'
    if pair == '2d' or (pair or '').startswith('sub-2d-'):
        return '2d-cad'
    return {'3dcad': 'reverse-engineering', 'asbuilt': 'bestandsdokumentation'}.get(pair)


def og_image(pair, lang):
    if pair in ARTICLES:
        return ARTICLES[pair]['og'][0], ARTICLES[pair]['alt'][lang]
    card = og_card(pair)
    return (f'assets/img/og/{card}-{lang}.png', OG_CARDS[card][lang]) if card else (OG_IMAGE[lang], OG_ALT[lang])


# Company profiles for schema.org sameAs (Organization). Add the Google Business Profile
# (maps.app.goo.gl / g.page link) and Apple Business Connect (maps.apple.com place link) once the client sends them.
SAME_AS = ['https://www.linkedin.com/company/jds-sommer-gmbh',
           'https://www.facebook.com/jdssommer.gmbh/',
           'https://www.instagram.com/jds_sommer/']
# Target market: Germany and the DACH region
AREA_SERVED = [{'@type': 'Country', 'name': n} for n in ('Germany', 'Austria', 'Switzerland')]
BLOCK = re.compile(r'[ \t]*<!-- seo\b.*?<!-- /seo -->\n', re.S)
LASTMOD = os.path.join(HERE, 'lastmod.json')

# Schema.org: the company is described in full on the homepage (JSON-LD in index.html,
# translated with the page); every other node refers to it by this @id.
ORG = ORIGIN + '#organization'
SITE_ID = ORIGIN + '#website'
INLANG = {'en': 'en-GB', 'de': 'de'}


def offer(name, unit, price=None, min_price=None):
    spec = {'@type': 'UnitPriceSpecification', 'priceCurrency': 'EUR', 'valueAddedTaxIncluded': False, 'unitText': unit}
    spec.update({'price': price} if price is not None else {'minPrice': min_price})
    return {'@type': 'Offer', 'name': name, 'priceCurrency': 'EUR', 'priceSpecification': spec}


# Service pages: names, descriptions and prices as stated on the pages (net, plus VAT)
SERVICES = {
    '2d': {
        'en': {'name': '2D CAD digitalisation and drawing-to-CAD conversion', 'serviceType': 'CAD digitising',
               'description': 'Plans, drawings and scans from A4 to multiples of A0 converted into to-scale CAD files with correct dimensions, text, symbols, line types and layers. Output in AutoCAD DWG/DXF, MicroStation DGN or Allplan; delivery in 5 days, 3 days or 24 hours.',
               'offers': [offer('DWG-Basic', 'A0 drawing', price=49), offer('DWG-Premium', 'A0 drawing', price=75),
                          offer('DWG-Premium Plus', 'A0 drawing', min_price=99)]},
        'de': {'name': '2D-CAD-Digitalisierung und Zeichnung-zu-CAD-Konvertierung', 'serviceType': 'CAD-Digitalisierung',
               'description': 'Pläne, Zeichnungen und Scans von A4 bis zu einem Vielfachen von A0 werden in maßstabsgetreue CAD-Dateien mit korrekten Bemaßungen, Texten, Symbolen, Linientypen und Layern konvertiert. Ausgabe in AutoCAD DWG/DXF, MicroStation DGN oder Allplan; Lieferung in 5 Tagen, 3 Tagen oder 24 Stunden.',
               'offers': [offer('DWG-Basic', 'A0-Zeichnung', price=49), offer('DWG-Premium', 'A0-Zeichnung', price=75),
                          offer('DWG-Premium Plus', 'A0-Zeichnung', min_price=99)]},
    },
    '3dcad': {
        'en': {'name': '3D CAD modelling and reverse engineering', 'serviceType': '3D CAD modelling and reverse engineering',
               'description': 'Components, assemblies and machines reconstructed from high-resolution 3D scan data, STL meshes and engineering drawings as clean, editable 3D CAD models in STEP, IGES and native CAD formats. Physical parts up to 150 cm edge length are captured in-house with a ZEISS COMET structured-light scanner.',
               'offers': [offer('3D component modelling', 'component', min_price=250)]},
        'de': {'name': '3D-CAD-Modellierung und Reverse Engineering', 'serviceType': '3D-CAD-Modellierung und Reverse Engineering',
               'description': 'Bauteile, Baugruppen und Maschinen aus hochauflösenden 3D-Scandaten, STL-Netzen und Konstruktionszeichnungen, rekonstruiert zu sauberen, editierbaren 3D-CAD-Modellen in STEP, IGES und nativen CAD-Formaten. Physische Bauteile bis 150 cm Kantenlänge erfassen wir im eigenen Haus per 3D-Streifenlichtscanner (ZEISS COMET).',
               'offers': [offer('3D-Bauteilmodellierung', 'Bauteil', min_price=250)]},
    },
    '3d': {
        'en': {'name': '3D BIM modelling and Scan-to-BIM', 'serviceType': 'BIM modelling',
               'description': 'Laser scan point clouds, 2D as-built plans and engineering documents turned into structured, intelligent BIM models (LOD 100 to LOD 500) for architecture, structure, MEP and industrial facilities, in Revit, IFC, Allplan or Archicad to your EIR, BEP and modelling guidelines.',
               'offers': [offer('As-built BIM of a detached house or single storey (LOD 200-300)', 'building or storey', min_price=950),
                          offer('Multi-storey residential, office or administrative building', 'building', min_price=2400)]},
        'de': {'name': '3D-BIM-Modellierung und Scan-to-BIM', 'serviceType': 'BIM-Modellierung',
               'description': 'Laserscan-Punktwolken, 2D-Bestandspläne und Konstruktionsunterlagen werden zu strukturierten, intelligenten BIM-Modellen (LOD 100 bis LOD 500) für Architektur, Tragwerk, TGA und Industrieanlagen, in Revit, IFC, Allplan oder Archicad nach Ihren AIA-, BAP- und Modellierungsrichtlinien.',
               'offers': [offer('Bestands-BIM Einfamilienhaus / Einzelnes Bestandsgeschoss (LOD 200–300)', 'Gebäude oder Geschoss', min_price=950),
                          offer('Mehrgeschossiges Wohn-, Büro- oder Verwaltungsgebäude', 'Gebäude', min_price=2400)]},
    },
    # Sub-service pages: prices only where the approved parent page states them
    'sub-2d-paper-pdf-to-cad': {
        'en': {'name': 'Paper and PDF to CAD conversion', 'serviceType': 'CAD digitising',
               'description': 'Paper drawings, PDFs and scans from A4 to multiples of A0 converted into to-scale, editable 2D CAD files in DWG, DXF, DGN or Allplan, with dimensions, text, symbols and layers to your standard.',
               'offers': [offer('DWG-Basic', 'A0 drawing', price=49), offer('DWG-Premium', 'A0 drawing', price=75),
                          offer('DWG-Premium Plus', 'A0 drawing', min_price=99)]},
        'de': {'name': 'Umwandlung von Papier- und PDF-Plänen in CAD', 'serviceType': 'CAD-Digitalisierung',
               'description': 'Papierzeichnungen, PDFs und Scans von A4 bis zu einem Vielfachen von A0 werden zu maßstabsgetreuen, editierbaren 2D-CAD-Dateien in DWG, DXF, DGN oder Allplan, mit Bemaßungen, Texten, Symbolen und Layern nach Ihrem Standard.',
               'offers': [offer('DWG-Basic', 'A0-Zeichnung', price=49), offer('DWG-Premium', 'A0-Zeichnung', price=75),
                          offer('DWG-Premium Plus', 'A0-Zeichnung', min_price=99)]},
    },
    'sub-2d-cafm': {
        'en': {'name': 'CAFM data preparation', 'serviceType': 'CAFM data preparation',
               'description': 'Existing 2D CAD floor plans prepared to your CAFM guideline: closed room polygons along the inner room edges, room numbers, usage types and area attributes, ready to import as DWG, DXF or DGN.'},
        'de': {'name': 'CAFM-Datenaufbereitung', 'serviceType': 'CAFM-Datenaufbereitung',
               'description': 'Vorhandene 2D-CAD-Grundrisse nach Ihrer CAFM-Richtlinie aufbereitet: geschlossene Raumpolygone entlang der Rauminnenkanten, Raumnummern, Nutzungsarten und Flächenattribute, importfertig als DWG, DXF oder DGN.'},
    },
    'sub-2d-point-cloud': {
        'en': {'name': 'Point cloud to 2D CAD', 'serviceType': 'Scan-to-CAD',
               'description': 'Registered point clouds and laser scans (E57, RCP, RCS) turned into exact 2D CAD floor plans, sections and elevations in DWG, DXF or DGN.'},
        'de': {'name': 'Punktwolke zu 2D-CAD', 'serviceType': 'Scan-to-CAD',
               'description': 'Registrierte Punktwolken und Laserscans (E57, RCP, RCS) werden zu exakten 2D-CAD-Grundrissen, Schnitten und Ansichten in DWG, DXF oder DGN.'},
    },
    'sub-2d-engineering-drawings': {
        'en': {'name': '2D CAD engineering drawings', 'serviceType': 'CAD digitising',
               'description': 'Mechanical and production drawings on paper, PDF or scan redrawn as exact 2D CAD files with all views, dimensions, tolerances, title block and parts list.',
               'offers': [offer('DWG-Basic', 'A0 drawing', price=49)]},
        'de': {'name': '2D-CAD-Konstruktionszeichnungen', 'serviceType': 'CAD-Digitalisierung',
               'description': 'Maschinenbau- und Fertigungszeichnungen auf Papier, als PDF oder Scan als exakte 2D-CAD-Dateien mit allen Ansichten, Bemaßungen, Toleranzen, Schriftfeld und Stückliste.',
               'offers': [offer('DWG-Basic', 'A0-Zeichnung', price=49)]},
    },
    'sub-2d-restructuring': {
        'en': {'name': 'CAD restructuring and standardisation', 'serviceType': 'CAD standardisation',
               'description': 'Existing DWG, DXF and DGN files restructured to your CAD guideline with uniform layers, line styles, fonts, dimension styles and title blocks.'},
        'de': {'name': 'CAD-Umstrukturierung und Standardisierung', 'serviceType': 'CAD-Standardisierung',
               'description': 'Vorhandene DWG-, DXF- und DGN-Dateien nach Ihrer CAD-Richtlinie umstrukturiert, mit einheitlichen Layern, Linienstilen, Schriften, Bemaßungsstilen und Schriftfeldern.'},
    },
    'sub-3d-scan-to-bim': {
        'en': {'name': 'Scan-to-BIM services', 'serviceType': 'BIM modelling',
               'description': 'Registered point clouds and laser scans (E57, RCP, RCS) turned into structured BIM models for architecture, structure and MEP, LOD 100 to LOD 500, in Revit, IFC, Allplan or Archicad to your EIR and BEP.',
               'offers': [offer('As-built BIM of a detached house or single storey (LOD 200-300)', 'building or storey', min_price=950),
                          offer('Multi-storey residential, office or administrative building', 'building', min_price=2400)]},
        'de': {'name': 'Scan-to-BIM-Dienstleistungen', 'serviceType': 'BIM-Modellierung',
               'description': 'Registrierte Punktwolken und Laserscans (E57, RCP, RCS) werden zu strukturierten BIM-Modellen für Architektur, Tragwerk und TGA, LOD 100 bis LOD 500, in Revit, IFC, Allplan oder Archicad nach Ihren AIA und BAP.',
               'offers': [offer('Bestands-BIM Einfamilienhaus / Einzelnes Bestandsgeschoss (LOD 200–300)', 'Gebäude oder Geschoss', min_price=950),
                          offer('Mehrgeschossiges Wohn-, Büro- oder Verwaltungsgebäude', 'Gebäude', min_price=2400)]},
    },
    'sub-3d-cad-to-bim': {
        'en': {'name': 'CAD-to-BIM services', 'serviceType': 'BIM modelling',
               'description': 'Existing 2D CAD plans, floor plans, sections and elevations turned into parametric, component-based BIM models in Revit, IFC, Allplan or Archicad.'},
        'de': {'name': 'CAD-to-BIM-Dienstleistungen', 'serviceType': 'BIM-Modellierung',
               'description': 'Vorhandene 2D-CAD-Pläne, Grundrisse, Schnitte und Ansichten werden zu parametrischen, bauteilorientierten BIM-Modellen in Revit, IFC, Allplan oder Archicad.'},
    },
    'sub-3d-as-built': {
        'en': {'name': 'As-built BIM modelling', 'serviceType': 'BIM modelling',
               'description': 'As-built BIM models of existing buildings from laser scans, existing plans and survey data, for conversion, refurbishment, space management and CAFM.',
               'offers': [offer('As-built BIM of a detached house or single storey (LOD 200-300)', 'building or storey', min_price=950),
                          offer('Multi-storey residential, office or administrative building', 'building', min_price=2400)]},
        'de': {'name': 'Bestands-BIM-Modellierung', 'serviceType': 'BIM-Modellierung',
               'description': 'Bestands-BIM-Modelle aus Laserscans, Bestandsplänen und Aufmaßdaten, für Umbau, Sanierung, Flächenmanagement und CAFM.',
               'offers': [offer('Bestands-BIM Einfamilienhaus / Einzelnes Bestandsgeschoss (LOD 200–300)', 'Gebäude oder Geschoss', min_price=950),
                          offer('Mehrgeschossiges Wohn-, Büro- oder Verwaltungsgebäude', 'Gebäude', min_price=2400)]},
    },
    'sub-3d-industrial': {
        'en': {'name': 'Industrial facility BIM modelling', 'serviceType': 'BIM modelling',
               'description': 'Production halls, plant rooms, pipe racks and process plants modelled as structured 3D BIM models, from a clearance model to a detailed plant twin.'},
        'de': {'name': 'BIM-Modellierung von Industrieanlagen', 'serviceType': 'BIM-Modellierung',
               'description': 'Produktionshallen, Technikzentralen, Rohrleitungstrassen und verfahrenstechnische Anlagen als strukturierte 3D-BIM-Modelle, vom Störkantenmodell bis zum Anlagenzwilling.'},
    },
}


def text(v):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', v))).strip()


def crumbs(file, s):
    """BreadcrumbList items from the page's visible <nav class="crumbs">."""
    m = re.search(r'<nav class="crumbs"[^>]*>(.*?)</nav>', s, re.S)
    if not m:
        return []
    items = [(text(name), ORIGIN + page_url(posixpath.normpath(posixpath.join(posixpath.dirname(file), href))))
             for href, name in re.findall(r'<a href="([^"#]*)"[^>]*>(.*?)</a>', m.group(1))]
    cur = re.search(r'aria-current="page"[^>]*>(.*?)</span>', m.group(1), re.S)
    if cur:
        items.append((text(cur.group(1)), ORIGIN + page_url(file)))
    return items


def schema(file, lang, pair, s):
    url = ORIGIN + page_url(file)
    title = text(re.search(r'<title>(.*?)</title>', s, re.S).group(1))
    desc = re.search(r'<meta name="description" content="([^"]*)"', s)
    home = page_url(file) in ('', 'en/')
    page = {'@type': 'WebPage', '@id': url + '#webpage', 'url': url, 'name': title, 'inLanguage': INLANG[lang],
            'isPartOf': {'@id': SITE_ID}, 'primaryImageOfPage': ORIGIN + og_image(pair, lang)[0]}
    if desc:
        page['description'] = html.unescape(desc.group(1))
    graph = [{'@type': 'WebSite', '@id': SITE_ID, 'url': ORIGIN, 'name': 'JDS Sommer',
              'alternateName': 'JDS SOMMER GmbH', 'inLanguage': ['en-GB', 'de'], 'publisher': {'@id': ORG}}, page]
    if home:
        page['about'] = {'@id': ORG}
    else:
        # The full company node lives on the homepage; this keeps the reference resolvable here
        graph.append({'@type': 'ProfessionalService', '@id': ORG, 'name': 'JDS SOMMER GmbH', 'url': ORIGIN,
                      'logo': ORIGIN + 'assets/img/jds-logo-512.png', 'areaServed': AREA_SERVED, 'sameAs': SAME_AS})
    trail = crumbs(file, s)
    if len(trail) > 1:
        page['breadcrumb'] = {'@id': url + '#breadcrumb'}
        graph.append({'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': n, 'item': u} for i, (n, u) in enumerate(trail, 1)]})
    # FAQPage from the visible FAQ, unless the page carries its own FAQPage script (home, 2D, 3D, FAQ page)
    faqs = re.findall(r'<details class="faq__item"[^>]*>\s*<summary><span>(.*?)</span>.*?<div class="faq__a">(.*?)</div>\s*</details>', s, re.S)
    if faqs and '"FAQPage"' not in s:
        graph.append({'@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': INLANG[lang], 'isPartOf': {'@id': url + '#webpage'},
                      'mainEntity': [{'@type': 'Question', 'name': text(q), 'acceptedAnswer': {'@type': 'Answer', 'text': text(a)}}
                                     for q, a in faqs]})
    if pair in SERVICES:
        sv = SERVICES[pair][lang]
        page['mainEntity'] = {'@id': url + '#service'}
        node = {'@type': 'Service', '@id': url + '#service', 'url': url, 'name': sv['name'],
                'serviceType': sv['serviceType'], 'description': sv['description'], 'inLanguage': INLANG[lang],
                'provider': {'@id': ORG}, 'areaServed': AREA_SERVED, 'image': ORIGIN + og_image(pair, lang)[0]}
        if sv.get('offers'):
            node['offers'] = sv['offers']
        graph.append(node)
    if pair in ARTICLES:
        a = ARTICLES[pair]
        img = lambda p, w, h: {'@type': 'ImageObject', 'url': ORIGIN + p, 'width': w, 'height': h}
        page['mainEntity'] = {'@id': url + '#article'}
        # Quick Answer box and title: the parts voice assistants and AI answers should read out
        page['speakable'] = {'@type': 'SpeakableSpecification', 'cssSelector': ['.article-hero__title', '.quick-answer__text']}
        page['primaryImageOfPage'] = img(*a['hero'])
        graph.append({'@type': 'Article', '@id': url + '#article', 'url': url,
                      'headline': re.sub(r'\s*\|\s*JDS Sommer$', '', title),
                      'description': page.get('description', ''), 'inLanguage': INLANG[lang],
                      'image': [img(*a['hero']), img(*a['og'])],
                      'datePublished': a['published'], 'dateModified': a['modified'],
                      'author': AUTHOR, 'publisher': AUTHOR,
                      'articleSection': a['section'][lang], 'keywords': ', '.join(a['keywords'][lang]),
                      'about': {'@type': 'Service', 'name': a.get('about', 'Scan-to-BIM'), 'provider': {'@id': ORG}},
                      'mainEntityOfPage': {'@id': url + '#webpage'}, 'isPartOf': {'@id': SITE_ID}})
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, indent=1)
    return '<script type="application/ld+json">\n' + data.replace('</', '<\\/') + '\n  </script>'


def strip_block(s):
    return BLOCK.sub('', s)


def block(file, lang, pair, s):
    url = ORIGIN + page_url(file)
    alts = {l: ORIGIN + page_url(f) for f, l, p in PAGES if pair and p == pair}
    rel = lambda p: relative(file, p)
    esc = lambda v: html.escape(v, quote=True)
    t = ['<!-- seo: written by tools/seo/build_seo.py, edit it there -->',
         f'<link rel="canonical" href="{url}">']
    if len(alts) > 1:
        t += [f'<link rel="alternate" hreflang="{l}" href="{u}">' for l, u in alts.items()]
        t.append(f'<link rel="alternate" hreflang="x-default" href="{alts["de"]}">')
    t += [f'<meta property="og:url" content="{url}">',
          '<meta property="og:site_name" content="JDS Sommer">',
          f'<meta property="og:locale" content="{LOCALE[lang]}">']
    t += [f'<meta property="og:locale:alternate" content="{LOCALE[l]}">' for l in alts if l != lang]
    img, alt = og_image(pair, lang)
    kind = 'image/jpeg' if img.endswith('.jpg') else 'image/png'
    t += [f'<meta property="og:image" content="{ORIGIN + img}">',
          f'<meta property="og:image:type" content="{kind}">',
          '<meta property="og:image:width" content="1200">',
          '<meta property="og:image:height" content="630">',
          f'<meta property="og:image:alt" content="{esc(alt)}">',
          '<meta name="twitter:card" content="summary_large_image">']
    if pair in ARTICLES:
        a = ARTICLES[pair]
        t += [f'<meta property="article:published_time" content="{a["published"]}">',
              f'<meta property="article:modified_time" content="{a["modified"]}">',
              f'<meta property="article:section" content="{esc(a["section"][lang])}">']
    t += [
          f'<meta name="twitter:site" content="{X_HANDLE}">',
          f'<link rel="icon" type="image/png" sizes="48x48" href="{rel("assets/img/favicon-48.png")}">',
          f'<link rel="apple-touch-icon" href="{rel("assets/img/apple-touch-icon.png")}">']
    if GOOGLE_VERIFICATION:
        t.append(f'<meta name="google-site-verification" content="{esc(GOOGLE_VERIFICATION)}">')
    if AHREFS_VERIFICATION:
        t.append(f'<meta name="ahrefs-site-verification" content="{esc(AHREFS_VERIFICATION)}">')
    if AHREFS_ANALYTICS_KEY:
        t.append(f'<script src="https://analytics.ahrefs.com/analytics.js" data-key="{esc(AHREFS_ANALYTICS_KEY)}" async></script>')
    if GA4_ID:
        t.append(f'<script defer src="{rel("assets/js/consent.js")}" data-ga4="{esc(GA4_ID)}"></script>')
    t.append(schema(file, lang, pair, s))
    t.append('<!-- /seo -->')
    return ''.join(f'  {x}\n' for x in t)


def sitemap(indexed):
    # lastmod only moves when a page's content changes, so rebuilding alone does not touch it
    try:
        known = json.load(open(LASTMOD, encoding='utf-8'))
    except FileNotFoundError:
        known = {}
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for file, lang, pair, digest in indexed:
        url = ORIGIN + page_url(file)
        if known.get(url, [None])[0] != digest:
            known[url] = [digest, date.today().isoformat()]
        out += ['  <url>', f'    <loc>{url}</loc>', f'    <lastmod>{known[url][1]}</lastmod>']
        alts = [(l, ORIGIN + page_url(f)) for f, l, p, _ in indexed if pair and p == pair]
        if len(alts) > 1:
            out += [f'    <xhtml:link rel="alternate" hreflang="{l}" href="{u}"/>' for l, u in alts]
            out.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{dict(alts)["de"]}"/>')
        out.append('  </url>')
    out.append('</urlset>')
    open(os.path.join(SITE, 'sitemap.xml'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
    json.dump(known, open(LASTMOD, 'w', encoding='utf-8'), indent=1)


def review_pages():
    """Pages built for review only (tools/deploy/review-pages.json): kept out of the sitemap until published."""
    try:
        return set(json.load(open(os.path.join(SITE, 'tools', 'deploy', 'review-pages.json'), encoding='utf-8')))
    except FileNotFoundError:
        return set()


def main():
    indexed = []
    review = review_pages()
    for file, lang, pair in PAGES:
        path = os.path.join(SITE, file)
        s = strip_block(open(path, encoding='utf-8').read())
        s, n = re.subn(r'(<meta property="og:type"[^>]*>\n)', lambda m: m.group(1) + block(file, lang, pair, s), s, count=1)
        assert n == 1, f'{file}: no og:type tag to put the SEO block after'
        open(path, 'w', encoding='utf-8', newline='').write(s)
        if file not in review and not re.search(r'<meta name="robots" content="[^"]*noindex', s):
            indexed.append((file, lang, pair, hashlib.sha1(strip_block(s).encode()).hexdigest()[:12]))
        print('seo block:', file)
    sitemap(indexed)
    print('wrote sitemap.xml:', len(indexed), 'URLs')


if __name__ == '__main__':
    main()
