"""Render local contribution cards from the GitHub GraphQL calendar."""
import json
import math
import os
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
QUERY = '''query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}'''


def get_days():
    request = Request('https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {
            'login': os.environ['PROFILE_USER']}}).encode(),
        headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                 'Content-Type': 'application/json', 'User-Agent': 'Tyymo-profile'})
    with urlopen(request, timeout=60) as response:
        data = json.load(response)
    if data.get('errors') or not data.get('data', {}).get('user'):
        raise RuntimeError('GitHub GraphQL calendar query failed: ' + str(data.get('errors', 'No user')))
    weeks = data['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return sorted((date.fromisoformat(d['date']), int(d['contributionCount']))
                  for w in weeks for d in w['contributionDays'])


def start(height, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}" role="img"><title>{title}</title>',
            f'<rect x="1" y="1" width="918" height="{height-2}" rx="14" fill="#151C30" stroke="#353C60"/>',
            '<g font-family="monospace">']


def text(x, y, value, size=14, color='#C4B5FD', anchor='start', weight='normal'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{value}</text>'


def render(days, out):
    if len(days) < 31 or any(b[0]-a[0] != timedelta(days=1) for a,b in zip(days, days[1:])):
        raise ValueError('Incomplete contribution calendar; keeping previous images.')
    days = days[-365:]
    counts = [n for _, n in days]
    run = longest = 0
    for n in counts:
        run = run+1 if n else 0
        longest = max(longest, run)
    metrics = [('CONTRIBUTIONS', sum(counts)), ('ACTIVE DAYS', sum(n > 0 for n in counts)),
               ('LONGEST STREAK', longest), ('BEST DAY', max(counts))]
    p = start(208, 'GitHub contribution achievements')
    p.append(text(24, 30, 'TYYMO // CONTRIBUTION MILESTONES', 16, '#A78BFA', weight='bold'))
    for i,(label,value) in enumerate(metrics):
        x = 20+225*i
        c = ['#22D3EE','#A78BFA','#818CF8','#C4B5FD'][i]
        p.append(f'<rect x="{x}" y="46" width="205" height="124" rx="10" fill="#1E293B" stroke="#353C60"/>')
        p.append(f'<g transform="translate({x+18} 65)" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"><path d="M4 0H22V10C22 17 18 21 13 21S4 17 4 10Z M4 3H0V9C0 13 2 15 6 15 M22 3H26V9C26 13 24 15 20 15 M13 21V27 M6 27H20"/></g>')
        p.append(text(x+53, 91, value, 29, c, weight='bold'))
        p.append(text(x+15, 140, label, 13))
    p.append(text(24, 192, f'Calendar: {days[0][0]} to {days[-1][0]} | GitHub contribution data', 11, '#94A3B8'))
    achievements = ''.join(p)+'</g></svg>'

    recent = days[-31:]
    step = max(1, math.ceil(max(n for _,n in recent)/4))
    left, right, top, bottom = 54, 890, 64, 249
    points = [(left+(right-left)*i/30, bottom-(bottom-top)*n/(4*step)) for i,(_,n) in enumerate(recent)]
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    p = start(300, 'GitHub contributions over the last 31 calendar days')
    p.append('<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#7C3AED" stop-opacity=".55"/><stop offset="1" stop-color="#7C3AED" stop-opacity=".04"/></linearGradient></defs>')
    p.append(text(24, 29, 'TYYMO // CONTRIBUTION ACTIVITY', 16, '#A78BFA', weight='bold'))
    p.append(text(24, 47, 'LAST 31 CALENDAR DAYS', 11, '#94A3B8'))
    p.append(text(890, 29, f'{sum(n for _,n in recent)} contributions', 13, '#22D3EE', 'end'))
    for i in range(5):
        y = bottom-(bottom-top)*i/4
        p.append(f'<path d="M{left} {y}H{right}" stroke="#353C60" stroke-dasharray="4 5"/>')
        p.append(text(left-9, y+4, i*step, 12, '#94A3B8', 'end'))
    p.append(f'<polygon points="{left},{bottom} {coords} {right},{bottom}" fill="url(#area)"/>')
    p.append(f'<polyline points="{coords}" fill="none" stroke="#22D3EE" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    for (x,y),(d,n) in zip(points,recent):
        p.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="#C4B5FD"><title>{d}: {n} contributions</title></circle>')
    for i in (0,7,14,21,30):
        p.append(text(points[i][0], 276, recent[i][0].strftime('%b %d'), 11, '#94A3B8', 'middle'))
    graph = ''.join(p)+'</g></svg>'
    out.mkdir(parents=True, exist_ok=True)
    (out/'achievements.svg').write_text(achievements, encoding='utf-8')
    (out/'activity-graph.svg').write_text(graph, encoding='utf-8')


if __name__ == '__main__':
    render(get_days(), ROOT/'profile')
