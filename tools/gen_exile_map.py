# -*- coding: utf-8 -*-
"""Draw Bahá'u'lláh's banishments as four minimal SVG maps, one per period.

Same style and geometry as gen_journey_map.py (Natural Earth 1:50m countries in
tools/sources/). Each map shows the whole route; the period's own places and
the leg that brought Him there are drawn in gold, earlier legs in a softer
gold, and later legs as a faint dashed line.

Writes slides/_exile-map-1.md … _exile-map-4.md, includable partials.
Run from the site directory:  python3 tools/gen_exile_map.py
"""
import json
import math

SRC = 'tools/sources/ne_50m_admin_0_countries.geojson'
PARTIAL = 'slides/_exile-map-%d.md'

LON0, LON1 = 24.2, 53.6
LAT0, LAT1 = 29.6, 43.4
WIDTH = 900.0
PAD = 22

CONTEXT = {'Iran', 'Iraq', 'Turkey', 'Syria', 'Jordan', 'Saudi Arabia',
           'Kuwait', 'Armenia', 'Azerbaijan', 'Georgia', 'Russia',
           'Turkmenistan', 'Lebanon', 'Israel', 'Palestine', 'Egypt', 'Cyprus',
           'N. Cyprus', 'Greece', 'Bulgaria', 'Romania', 'North Macedonia',
           'Macedonia', 'Serbia', 'Albania', 'Ukraine', 'Moldova', 'Kazakhstan'}

# name, lat, lon, label placement
PLACES = {
    'tihran':  ('Ṭihrán',         35.6892, 51.3890, 'above'),
    'baghdad': ('Baghdád',        33.3152, 44.3661, 'below'),
    'const':   ('Constantinople', 41.0082, 28.9784, 'below-right'),
    'adrian':  ('Adrianople',     41.6771, 26.5557, 'above'),
    'akka':    ('ʻAkká',          32.9270, 35.0818, 'right'),
}

# Each leg as (lat, lon) waypoints, roughly the way the exiles went.
LEGS = [
    # 1853: Ṭihrán to Baghdád over the mountains by Kirmánsháh.
    [(35.6892, 51.3890), (34.80, 48.52), (34.31, 47.06), (33.95, 45.60),
     (33.3152, 44.3661)],
    # 1863: overland to Sámsún, then by steamer to Constantinople.
    [(33.3152, 44.3661), (35.47, 44.39), (36.34, 43.13), (37.91, 40.23),
     (38.67, 39.22), (39.75, 37.02), (40.65, 35.83), (41.29, 36.33),
     (41.75, 34.0), (41.55, 31.0), (41.2, 29.3), (41.0082, 28.9784)],
    # Dec 1863: Constantinople to Adrianople.
    [(41.0082, 28.9784), (41.15, 27.80), (41.6771, 26.5557)],
    # 1868: to Gallipoli, then by sea by way of Alexandria to ʻAkká.
    [(41.6771, 26.5557), (41.05, 26.70), (40.41, 26.67), (39.9, 26.1),
     (38.6, 25.9), (36.9, 26.6), (35.6, 27.4), (33.2, 28.9), (31.2, 29.92),
     (31.6, 32.4), (32.4, 34.3), (32.927, 35.0818)],
]

# For each period: the places it is about, and the leg (if any) that led there.
PERIODS = {
    1: (['tihran'], None),
    2: (['baghdad'], 0),
    3: (['const', 'adrian'], [1, 2]),
    4: (['akka'], 3),
}

WATER = '#edf1f0'
LAND = '#f1ece1'
BORDER = '#ddd4c0'
PARCHMENT = '#faf7f0'
GOLD = '#9a7b32'
GOLD_SOFT = '#cdb98a'
INK = '#1c2331'
INK_FAINT = '#6f7889'
GREY = '#b9b3a6'

LAT_MID = (LAT0 + LAT1) / 2
KX = math.cos(math.radians(LAT_MID))
SCALE = (WIDTH - 2 * PAD) / ((LON1 - LON0) * KX)
HEIGHT = (LAT1 - LAT0) * SCALE + 2 * PAD


def project(lon, lat):
    return PAD + (lon - LON0) * KX * SCALE, PAD + (LAT1 - lat) * SCALE


def rings(geometry):
    if geometry['type'] == 'Polygon':
        return geometry['coordinates']
    out = []
    for poly in geometry['coordinates']:
        out.extend(poly)
    return out


def clip(points, edge, value, keep_greater):
    out = []
    for i in range(len(points)):
        cur, prv = points[i], points[i - 1]
        c_in = (cur[edge] >= value) if keep_greater else (cur[edge] <= value)
        p_in = (prv[edge] >= value) if keep_greater else (prv[edge] <= value)
        if c_in != p_in:
            span = cur[edge] - prv[edge]
            t = 0 if span == 0 else (value - prv[edge]) / span
            out.append((prv[0] + (cur[0] - prv[0]) * t,
                        prv[1] + (cur[1] - prv[1]) * t))
        if c_in:
            out.append(cur)
    return out


def path_for(geometry):
    parts = []
    m = 6
    for ring in rings(geometry):
        pts = [project(lon, lat) for lon, lat in ring]
        for edge, value, keep in ((0, -m, True), (0, WIDTH + m, False),
                                  (1, -m, True), (1, HEIGHT + m, False)):
            if not pts:
                break
            pts = clip(pts, edge, value, keep)
        if len(pts) >= 3:
            parts.append('M ' + ' L '.join('%.1f,%.1f' % p for p in pts) + ' Z')
    return ' '.join(parts)


def leg_path(leg):
    pts = [project(lon, lat) for lat, lon in leg]
    return 'M ' + ' L '.join('%.1f,%.1f' % p for p in pts)


def draw(period, land):
    here, current = PERIODS[period]
    current = [] if current is None else (
        current if isinstance(current, list) else [current])
    first_current = min(current) if current else 0

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.0f %.0f" '
           'class="journey-svg exile-svg" preserveAspectRatio="xMidYMid meet">'
           % (WIDTH, HEIGHT),
           '<rect width="100%%" height="100%%" fill="%s"/>' % WATER]
    svg.extend(land)

    for name, lon, lat in (('PERSIA', 49.6, 32.2),
                           ('OTTOMAN EMPIRE', 33.4, 38.1)):
        x, y = project(lon, lat)
        svg.append('<text x="%.1f" y="%.1f" class="map-country" fill="%s" '
                   'font-size="22" letter-spacing="4" text-anchor="middle">%s</text>'
                   % (x, y, INK_FAINT, name))

    for i, leg in enumerate(LEGS):
        d = leg_path(leg)
        if i in current:
            style = 'stroke="%s" stroke-width="4.2"' % GOLD
        elif period > 1 and i < first_current:
            style = 'stroke="%s" stroke-width="3"' % GOLD_SOFT
        else:
            style = 'stroke="%s" stroke-width="2.2" stroke-dasharray="7 7"' % GREY
        svg.append('<path d="%s" fill="none" %s stroke-linejoin="round" '
                   'stroke-linecap="round"/>' % (d, style))

    offsets = {
        'above': (0, -22, 'middle'),
        'below': (0, 40, 'middle'),
        'right': (16, 10, 'start'),
        'below-right': (14, 36, 'start'),
    }
    for key, (label, lat, lon, place) in PLACES.items():
        x, y = project(lon, lat)
        dx, dy, anchor = offsets[place]
        if key in here:
            svg.append('<circle cx="%.1f" cy="%.1f" r="9" fill="%s" stroke="%s" '
                       'stroke-width="3"/>' % (x, y, PARCHMENT, GOLD))
            svg.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s"/>' % (x, y, GOLD))
            svg.append('<text x="%.1f" y="%.1f" class="map-stop" fill="%s" '
                       'font-size="40" text-anchor="%s">%s</text>'
                       % (x + dx, y + dy + 2, INK, anchor, label))
        else:
            svg.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="%s" '
                       'stroke-width="1.6"/>' % (x, y, PARCHMENT, INK_FAINT))
            svg.append('<text x="%.1f" y="%.1f" class="map-city" fill="%s" '
                       'font-size="30" text-anchor="%s">%s</text>'
                       % (x + dx, y + dy, INK_FAINT, anchor, label))

    svg.append('</svg>')
    return '\n'.join(svg)


def main():
    data = json.load(open(SRC))
    land = []
    for feature in data['features']:
        if feature['properties'].get('NAME') in CONTEXT:
            d = path_for(feature['geometry'])
            if d:
                land.append('<path d="%s" fill="%s" stroke="%s" stroke-width="0.7"/>'
                            % (d, LAND, BORDER))
    for period in PERIODS:
        with open(PARTIAL % period, 'w') as f:
            f.write('```{=html}\n' + draw(period, land) + '\n```\n')
    print('wrote 4 maps (%.0f x %.0f)' % (WIDTH, HEIGHT))


if __name__ == '__main__':
    main()
