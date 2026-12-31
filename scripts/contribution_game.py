"""Draws a looping arcade game: a pixel spaceship shoots down every contribution block.
Used by contribution_city.py, which supplies the days as (week, weekday, date, count, level)."""
import random

COLORS = ['#231e48', '#5a45a6', '#7a5be0', '#a487ff', '#d6c7ff']
SHIP = ['.....w.....', '.....w.....', '....wvw....', '....wvw....', '.r.wwvww.r.', '.w.wwwww.w.', 'wwwwpwpwwww', 'ww.wpppw.ww', 'w...p.p...w']
INK = {'w': '#ece7ff', 'v': '#6ee2ff', 'p': '#8f6bff', 'r': '#ff6b81'}


def game(days, phone):
    if phone:                                            # the last six months fit a phone at a readable size
        first = max(d[0] for d in days) - 25
        days = [(d[0] - first, *d[1:]) for d in days if d[0] >= first]
    weeks = max(d[0] for d in days) + 1
    W, H, pitch, top, px = (276, 212, 9.5, 48, 2) if phone else (832, 262, 14.6, 58, 3)
    size = pitch * .8; left = (W - weeks * pitch + pitch - size) / 2
    X = lambda w: left + w * pitch
    Y = lambda d: top + d * pitch
    ship_y = H - 9 * px - 20; muzzle = ship_y - 4
    speed, bullet, gap = (190, 420, .17) if phone else (420, 520, .17)

    # Plan the flight: sweep right clearing the lower half of each column, then sweep back for the rest.
    cols = {}
    for w, d, date, n, lv in days:
        if n:
            cols.setdefault(w, []).append((d, n, max(lv, 1)))
    go, back = [], []
    for w in sorted(cols):
        c = sorted(cols[w], reverse=True); half = (len(c) + 1) // 2
        go.append((w, c[:half])); back.append((w, c[half:]))
    home = X(0) + size / 2; x = home; t = .8; path = [(0, x), (t, x)]; shots = []; score = 0
    for w, c in go + back[::-1]:
        if not c:
            continue
        cx = X(w) + size / 2; t += abs(cx - x) / speed; x = cx; path.append((t, x))
        for d, n, lv in c:
            shots.append((t, t + (muzzle - Y(d) - size) / bullet, w, d, n, lv)); t += gap
        path.append((t, x))
    clear = max([s[1] for s in shots] or [t]) + .5
    t = max(t, clear) + abs(x - home) / speed; path.append((t, home))
    refill = max(clear + 2.2, t); total = refill + weeks * .02 + 1; path.append((total, home))
    k = lambda v: f'{min(v / total, 1):.5f}'.rstrip('0').rstrip('.') or '0'
    loop = f'dur="{total:.2f}s" repeatCount="indefinite"'
    show = lambda a, b: f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{k(a)};{k(b)}" calcMode="discrete" {loop}/>'

    rnd = random.Random(11); o = ''
    for _ in range(24 if phone else 64):
        o += f'<circle class="w{rnd.randrange(4)}" cx="{rnd.uniform(8, W - 8):.0f}" cy="{rnd.uniform(8, H - 8):.0f}" r="{rnd.choice((.5, .7, 1))}" fill="#fff" fill-opacity=".5"/>'
    r = size * .18
    o += '<path d="' + ''.join(f'M{X(w):.1f} {Y(d):.1f}h{size:.1f}v{size:.1f}h-{size:.1f}z' for w, d, *_ in days) + f'" fill="{COLORS[0]}"/>'
    font = 'font-family="Consolas,Menlo,monospace" font-weight="700"'; fs = 11 if phone else 15
    hud = lambda v, tail='': f'<text x="{left + (44 if phone else 62):.1f}" y="{30 if phone else 36}" {font} font-size="{fs}" fill="#fff"{tail}'
    bursts = bullets = scores = ''; times = [0]
    for fire, hit, w, d, n, lv in shots:
        bx, by, cx, cy = X(w), Y(d), X(w) + size / 2, Y(d) + size / 2
        o += (f'<rect x="{bx:.1f}" y="{by:.1f}" width="{size:.1f}" height="{size:.1f}" rx="{r:.1f}" fill="{COLORS[lv]}">'
              f'<animate attributeName="opacity" values="1;0;1" keyTimes="0;{k(hit)};{k(refill + w * .02)}" calcMode="discrete" {loop}/></rect>')
        bw = 2 if phone else 3; bl = 6 if phone else 10
        bullets += (f'<rect x="{cx - bw / 2:.1f}" y="{muzzle:.1f}" width="{bw}" height="{bl}" fill="#ffd27a" opacity="0">'
                    f'<animate attributeName="y" values="{muzzle:.1f};{muzzle:.1f};{by + size - 2:.1f};{by + size - 2:.1f}" keyTimes="0;{k(fire)};{k(hit)};1" {loop}/>{show(fire, hit)}</rect>')
        q = size * .16; e = ''.join(f'M{a * size * .42 - q / 2:.1f} {b * size * .42 - q / 2:.1f}h{q:.1f}v{q:.1f}h-{q:.1f}z'
                                    for a, b in ((-1, -1), (0, -1.3), (1, -1), (1.3, 0), (1, 1), (0, 1.3), (-1, 1), (-1.3, 0)))
        end = hit + .32
        bursts += (f'<g transform="translate({cx:.1f} {cy:.1f})" opacity="0">{show(hit, end)}<path d="{e}" fill="{"#ffd27a" if lv < 3 else "#ff9ad5"}">'
                   f'<animateTransform attributeName="transform" type="scale" values=".5;.5;2;2" keyTimes="0;{k(hit)};{k(end)};1" {loop}/></path></g>')
    done = sorted(shots, key=lambda s: s[1]); hi = sum(s[4] for s in done); running = 0
    for i, s in enumerate(done):
        running += s[4]; until = done[i + 1][1] if i + 1 < len(done) else refill
        scores += hud(running, f' opacity="0">{running}{show(s[1], until)}</text>')
    first_hit = done[0][1] if done else total
    scores += hud(0, f'>0<animate attributeName="opacity" values="1;0;1" keyTimes="0;{k(first_hit)};{k(refill)}" calcMode="discrete" {loop}/></text>')
    ty = 30 if phone else 36
    labels = (f'<text x="{left:.1f}" y="{ty}" {font} font-size="{fs}" fill="#a98bff">SCORE</text>'
              f'<text x="{W - left:.1f}" y="{ty}" text-anchor="end" {font} font-size="{fs}" fill="#a98bff">HI-SCORE <tspan fill="#ffd27a">{hi}</tspan></text>')
    gy = top + 3.5 * pitch
    message = (f'<g opacity="0">{show(clear, refill)}<text x="{W / 2}" y="{gy + fs * .3:.1f}" text-anchor="middle" {font} font-size="{fs * 1.9:.0f}" fill="#fff" letter-spacing="3">ALL CLEAR</text>'
               f'<text x="{W / 2}" y="{gy + fs * 1.9:.1f}" text-anchor="middle" {font} font-size="{fs * .85:.1f}" fill="#ffd27a">{hi} contributions</text></g>')
    body = ''
    for ch, c in INK.items():
        body += '<path d="' + ''.join(f'M{(i - 5.5) * px:g} {j * px}h{px}v{px}h-{px}z' for j, row in enumerate(SHIP) for i, z in enumerate(row) if z == ch) + f'" fill="{c}"/>'
    flame = f'<path d="M{-1.5 * px:g} {9 * px}h{px}v{2 * px}h-{px}zM{.5 * px:g} {9 * px}h{px}v{2 * px}h-{px}z" fill="#ffb347"><animate attributeName="opacity" values="1;.25;.8;.4" dur=".3s" calcMode="discrete" repeatCount="indefinite"/></path>'
    ship = (f'<g transform="translate({home:.1f} {ship_y})"><animateTransform attributeName="transform" type="translate" values="'
            + ';'.join(f'{x:.1f} {ship_y}' for _, x in path) + '" keyTimes="' + ';'.join(k(t) for t, _ in path[:-1]) + f';1" {loop}/>{flame}{body}</g>')
    box = f'x="2" y="2" width="{W - 4}" height="{H - 4}" rx="{16 if phone else 20}"'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#1c1642"/><stop offset=".5" stop-color="#15112f"/><stop offset="1" stop-color="#100f1f"/></linearGradient></defs>
<style>.w0{{animation:t 5s ease-in-out infinite}}.w1{{animation:t 7s ease-in-out 1.5s infinite}}@keyframes t{{0%,70%,100%{{opacity:1}}85%{{opacity:.25}}}}</style>
<rect {box} fill="url(#g)"/>{o}{labels}{scores}{bullets}{bursts}{message}{ship}<rect {box} fill="none" stroke="#8f74ff" stroke-opacity=".4"/></svg>
''', dict(blocks=len(shots), score=hi, seconds=round(total, 1), clear=round(clear, 1))
