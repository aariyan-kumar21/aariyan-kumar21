"""Draws the contribution city and the spaceship game (city, city-m, game, game-m .svg) from live GitHub data.
Usage: python scripts/contribution_city.py USER OUT_DIR   (GITHUB_TOKEN is optional but gives exact numbers)"""
import datetime as dt, html, json, os, random, re, sys, urllib.parse, urllib.request

from contribution_game import game

USER, OUT = sys.argv[1:3]
TOKEN = os.environ.get('GITHUB_TOKEN')


def get(url, body=None):
    h = {'User-Agent': 'contribution-city', 'Accept': 'application/vnd.github+json'}
    if TOKEN and url.startswith('https://api.github.com/'):
        h['Authorization'] = 'Bearer ' + TOKEN
    data = json.dumps(body).encode() if body else None
    return urllib.request.urlopen(urllib.request.Request(url, data, h), timeout=30).read().decode()


def from_graphql():
    q = '''query($u:String!){user(login:$u){
      repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount}}
      contributionsCollection{totalCommitContributions totalIssueContributions totalPullRequestContributions
        totalPullRequestReviewContributions restrictedContributionsCount
        contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}'''
    r = json.loads(get('https://api.github.com/graphql', {'query': q, 'variables': {'u': USER}}))
    if r.get('errors'):
        raise RuntimeError(r['errors'])
    u = r['data']['user']; c = u['contributionsCollection']; cal = c['contributionCalendar']
    lv = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
    days = [(w, d['weekday'], d['date'], d['contributionCount'], lv[d['contributionLevel']])
            for w, wk in enumerate(cal['weeks']) for d in wk['contributionDays']]
    return days, dict(total=cal['totalContributions'], commits=c['totalCommitContributions'],
                      prs=c['totalPullRequestContributions'], issues=c['totalIssueContributions'],
                      reviews=c['totalPullRequestReviewContributions'], private=c['restrictedContributionsCount'],
                      repos=u['repositories']['totalCount'],
                      stars=sum(n['stargazerCount'] for n in u['repositories']['nodes']))


def from_public():
    page = get(f'https://github.com/users/{USER}/contributions')
    tips = {k: v for k, v in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', page)}
    days = []
    for td in re.findall(r'<td[^>]*data-date[^>]*>', page):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', td)); d, w = map(int, a['id'].split('-')[-2:])
        n = re.match(r'([\d,]+) contribution', tips.get(a['id'], ''))
        days.append((w, d, a['data-date'], int(n[1].replace(',', '')) if n else 0, int(a['data-level'])))
    days.sort(key=lambda x: x[2]); since = days[0][2]
    find = lambda kind, q: json.loads(get(f'https://api.github.com/search/{kind}?per_page=1&q=' + urllib.parse.quote(q)))['total_count']
    repos = [r for r in json.loads(get(f'https://api.github.com/users/{USER}/repos?per_page=100')) if not r['fork']]
    return days, dict(total=sum(d[3] for d in days), commits=find('commits', f'author:{USER} author-date:>={since}'),
                      prs=find('issues', f'type:pr author:{USER} created:>={since}'),
                      issues=find('issues', f'type:issue author:{USER} created:>={since}'),
                      reviews=find('issues', f'type:pr reviewed-by:{USER} -author:{USER} created:>={since}'), private=0,
                      repos=len(repos), stars=sum(r['stargazers_count'] for r in repos))


def streaks(days):
    best = run = 0
    for d in days:
        run = run + 1 if d[3] else 0; best = max(best, run)
    counts = [d[3] for d in days]
    if counts and not counts[-1]:
        counts.pop()                                    # today may simply not have started yet
    cur = 0
    while counts and counts.pop():
        cur += 1
    return cur, best


ICONS = {  # 16px line icons
    'commits': '<circle cx="8" cy="8" r="3"/><path d="M1 8h4M11 8h4"/>',
    'prs': '<circle cx="4" cy="3.5" r="1.8"/><circle cx="4" cy="12.5" r="1.8"/><circle cx="12" cy="12.5" r="1.8"/><path d="M4 5.3v5.4M12 10.7V6a2.5 2.5 0 00-2.5-2.5H8M9.8 1.5l-2 2 2 2"/>',
    'issues': '<circle cx="8" cy="8" r="6.2"/><circle cx="8" cy="8" r="1" fill="currentColor"/>',
    'reviews': '<path d="M1 8s2.6-4.5 7-4.5S15 8 15 8s-2.6 4.5-7 4.5S1 8 1 8z"/><circle cx="8" cy="8" r="2"/>',
    'private': '<rect x="3" y="7" width="10" height="7" rx="1.5"/><path d="M5 7V5a3 3 0 016 0v2"/>',
    'active': '<rect x="2" y="3" width="12" height="11" rx="1.5"/><path d="M2 6.5h12M5 1.5V4M11 1.5V4"/>',
    'busiest': '<path d="M3 14V9M8 14V2M13 14V6"/>',
    'best': '<path d="M5 2h6v4.5a3 3 0 01-6 0zM5 3H2.5c0 2.5 1 3.7 2.6 4M11 3h2.5c0 2.5-1 3.7-2.6 4M8 9.5V12M5 14h6"/>',
    'streak': '<path d="M8 1.5c.5 3 4 4.200 4 8a4 4 0 01-8 0c0-1.700.8-2.700 1.700-3.500.2 1.200.8 1.700 1.300 1.800C7.300 5.500 6.800 3.500 8 1.500z"/>',
    'repos': '<path d="M3 12.500V3a1.500 1.500 0 011.500-1.500H13v13H4.500A1.500 1.500 0 013 13a1.500 1.500 0 011.500-1.500H13"/>',
    'stars': '<path d="M8 1.500l2 4.200 4.500.6-3.300 3.200.8 4.600L8 11.900l-4 2.200.8-4.600L1.500 6.300 6 5.700z"/>'}
TOP = ['#2b2553', '#5a45a6', '#7a5be0', '#a487ff', '#d6c7ff']
LEFT = ['#1d1940', '#36296e', '#4a3694', '#6349bd', '#8468d8']
RIGHT = ['#241f49', '#46368a', '#6048b8', '#8167df', '#ad95f5']


def city(days, ox, oy, tx, ty, tall, labels):
    P = lambda w, d, z=0: (ox + (w - d) * tx, oy + (w + d) * ty - z)
    poly = lambda pts: 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + 'z'
    weeks = max(d[0] for d in days) + 1; top = max(max(d[3] for d in days), 1); g = .07; o = ''
    slab = tx * .7                                       # the ground the city stands on
    o += f'<path d="{poly([P(-.4, 7.4), P(weeks + .4, 7.4), P(weeks + .4, 7.4, -slab), P(-.4, 7.4, -slab)])}" fill="#17133a"/>'
    o += f'<path d="{poly([P(weeks + .4, 7.4), P(weeks + .4, -.4), P(weeks + .4, -.4, -slab), P(weeks + .4, 7.4, -slab)])}" fill="#1e1948"/>'
    o += f'<path d="{poly([P(-.4, -.4), P(weeks + .4, -.4), P(weeks + .4, 7.4), P(-.4, 7.4)])}" fill="#1b1740"/>'
    o += '<path d="' + ''.join(poly([P(w + g, d + g), P(w + 1 - g, d + g), P(w + 1 - g, d + 1 - g), P(w + g, d + 1 - g)])
                               for w, d, *_ in days) + f'" fill="{TOP[0]}"/>'
    if labels:
        seen = None
        for w, d, date, *_ in days:
            m = date[:7]
            if d == 0 and m != seen:
                if seen and w < weeks - 1:
                    x, y = P(w + .5, 7.4); o += f'<text x="{x - 5:.1f}" y="{y + 15:.1f}" text-anchor="end" font-size="9.500" fill="#8f86c4">{dt.date.fromisoformat(date):%b}</text>'
                seen = m
    peak = max(days, key=lambda d: d[3])
    for w, d, date, n, lv in sorted(days, key=lambda d: (d[0] + d[1], d[0])):
        if not n:
            continue
        lv = max(lv, 1); z = tall * (.06 + .94 * (n / top) ** .62)
        A, R, B, L = P(w + g, d + g), P(w + 1 - g, d + g), P(w + 1 - g, d + 1 - g), P(w + g, d + 1 - g)
        up = lambda p, h=z: (p[0], p[1] - h)
        o += (f'<path d="{poly([up(L), up(B), B, L])}" fill="{LEFT[lv]}"/><path d="{poly([up(B), up(R), R, B])}" fill="{RIGHT[lv]}"/>'
              f'<path d="{poly([up(A), up(R), up(B), up(L)])}" fill="{TOP[lv]}"/>')
        rnd = random.Random(date); lit = ''              # lit windows, the same ones every time for a given day
        step = tx * .72; h = step * .5; k = step * .55
        while k + h < z - step * .25:
            for a, b in ((L, B), (B, R)):
                for u in (.17, .58):
                    if rnd.random() < .5:
                        q = lambda t, e: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - e)
                        lit += poly([q(u, k + h), q(u + .25, k + h), q(u + .25, k), q(u, k)])
            k += step
        if lit:
            o += f'<path class="w{rnd.randrange(4)}" d="{lit}" fill="#ffd27a"/>'
        if date == peak[2]:                              # rooftop beacon on the busiest day
            x, y = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2 - z; m = tx * 1.3
            o += (f'<path d="M{x:.1f} {y:.1f}v-{m:.1f}" stroke="#e9e2ff" stroke-width="1.200"/><circle cx="{x:.1f}" cy="{y - m:.1f}" r="2" fill="#ff6b81"/>'
                  f'<circle cx="{x:.1f}" cy="{y - m:.1f}" r="2" fill="none" stroke="#ff6b81"><animate attributeName="r" values="2;11" dur="2.200s" repeatCount="indefinite"/><animate attributeName="stroke-opacity" values=".9;0" dur="2.200s" repeatCount="indefinite"/></circle>')
    return o


def draw(days, s, phone):
    cur, best = streaks(days); busy = max(days, key=lambda d: d[3]); plural = lambda n: f'{n} day' + ('' if n == 1 else 's')
    rows = [('commits', 'Commits', s['commits']), ('prs', 'Pull requests', s['prs']), ('issues', 'Issues', s['issues']),
            ('reviews', 'Code reviews', s['reviews'])]
    if s['private']:
        rows.append(('private', 'Private', s['private']))
    rows += [('active', 'Active days', sum(1 for d in days if d[3])), ('busiest', 'Busiest day', busy[3]),
             ('streak', 'Current streak', plural(cur)), ('best', 'Longest streak', plural(best)),
             ('repos', 'Public repos', s['repos']), ('stars', 'Stars earned', s['stars'])]
    f = lambda v: f'{v:,}' if isinstance(v, int) else v
    if phone:
        W = 276; x0, x1, y0, dy = 20, 256, 312, 25; H = y0 + dy * len(rows) + 6
        art = city(days, 42, 122, 4.0, 2.300, 46, False); moon = (228, 40, 13); fs = 12.6
    else:
        W = 832; x0, x1, y0, dy = 32, 246, 138, 27; H = max(446, y0 + dy * len(rows) + 14)
        art = city(days, 352, 122, 8.500, 4.700, 92, True); moon = (752, 66, 21); fs = 13.5
    rnd = random.Random(7); stars = ''
    for _ in range(26 if phone else 60):
        x, y = rnd.uniform(W * (.05 if phone else .36), W - 14), rnd.uniform(14, H * (.3 if phone else .55))
        if (phone and x < 170 and y < 78) or (not phone and y > 104 + max(0, x - 352) * .5):
            continue                                     # keep stars off the text, the months and the city
        stars += f'<circle class="w{rnd.randrange(4)}" cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice((.6, .8, 1.1))}" fill="#fff" fill-opacity=".7"/>'
    mx, my, mr = moon; t = ''
    for i, (k, label, v) in enumerate(rows):
        y = y0 + i * dy
        t += (f'<g transform="translate({x0} {y - 12})" stroke="#a98bff" color="#a98bff" stroke-width="1.400" stroke-linecap="round" stroke-linejoin="round">{ICONS[k]}</g>'
              f'<text x="{x0 + 26}" y="{y}" font-size="{fs}" fill="#bdb6e0">{label}</text><text x="{x1}" y="{y}" text-anchor="end" font-size="{fs + .5}" font-weight="700" fill="#fff">{f(v)}</text>')
        if i < len(rows) - 1:
            t += f'<path d="M{x0} {y + 8.500}H{x1}" stroke="#fff" stroke-opacity=".07"/>'
    big = (f'<text x="{x0}" y="{52 if phone else 72}" font-size="{34 if phone else 46}" font-weight="800" fill="#fff" letter-spacing="-1">{f(s["total"])}</text>'
           f'<text x="{x0}" y="{70 if phone else 94}" font-size="{12 if phone else 13.5}" font-weight="600" fill="#a98bff">contributions in the last year</text>')
    q = f'x="2" y="2" width="{W - 4}" height="{H - 4}" rx="{16 if phone else 20}"'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs><clipPath id="c"><rect {q}/></clipPath><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#1c1642"/><stop offset=".5" stop-color="#181438"/><stop offset="1" stop-color="#100f1f"/></linearGradient><radialGradient id="m" gradientUnits="userSpaceOnUse" cx="{mx}" cy="{my}" r="{mr * 9}"><stop stop-color="#b79cff" stop-opacity=".32"/><stop offset="1" stop-color="#7a5be0" stop-opacity="0"/></radialGradient></defs>
<style>text{{font-family:"Segoe UI",system-ui,-apple-system,Helvetica,Arial,sans-serif}}.w0{{animation:t 5s ease-in-out infinite}}.w1{{animation:t 7s ease-in-out 1.500s infinite}}.w2{{animation:t 9s ease-in-out 3s infinite}}@keyframes t{{0%,70%,100%{{opacity:1}}85%{{opacity:.25}}}}@media (prefers-reduced-motion:reduce){{.w0,.w1,.w2{{animation:none}}}}</style>
<g fill="none"><g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#g)"/><rect width="{W}" height="{H}" fill="url(#m)"/>{stars}<circle cx="{mx}" cy="{my}" r="{mr}" fill="#fdf1c9"/><circle cx="{mx - mr * .3:.1f}" cy="{my - mr * .2:.1f}" r="{mr * .2:.1f}" fill="#ecdca8"/><circle cx="{mx + mr * .35:.1f}" cy="{my + mr * .3:.1f}" r="{mr * .15:.1f}" fill="#ecdca8"/>{art}</g>{big}{t}<rect {q} stroke="#8f74ff" stroke-opacity=".4"/></g></svg>
'''


if TOKEN:
    days, stats = from_graphql()
else:
    days, stats = from_public()
if len(days) < 300:
    sys.exit(f'only {len(days)} days of data came back, keeping the old drawing')
os.makedirs(OUT, exist_ok=True)
for name, phone in (('city', False), ('city-m', True)):
    with open(f'{OUT}/{name}.svg', 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(draw(days, stats, phone))
    art, info = game(days, phone); print(name.replace('city', 'game'), info)
    with open(f"{OUT}/{name.replace('city', 'game')}.svg", 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(art)
print(len(days), 'days', stats, 'streaks', streaks(days))
