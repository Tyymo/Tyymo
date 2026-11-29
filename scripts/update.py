"""Update profile assets using the GitHub REST API and stdlib only."""
import os, json, urllib.request, urllib.parse, datetime, html, re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
USER = os.environ.get('PROFILE_USER', 'Tyymo')
TOKEN = os.environ.get('GH_TOKEN', '')

def api(path):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'Tyymo-profile-dashboard'}
    if TOKEN:
        headers['Authorization'] = 'Bearer ' + TOKEN
    with urllib.request.urlopen(urllib.request.Request('https://api.github.com' + path, headers=headers), timeout=45) as response:
        return json.load(response)

def render(profile, repos):
    repos = [r for r in repos if not r.get('private')]
    own = [r for r in repos if not r.get('fork') and r['name'].lower() != USER.lower()]
    langs = Counter(r['language'] for r in own if r.get('language'))
    esc = lambda s: html.escape(str(s), quote=True)
    metrics = [('PUBLIC REPOS', len(repos)), ('ORIGINAL REPOS*', len(own)), ('STARS RECEIVED*', sum(r['stargazers_count'] for r in own)), ('FOLLOWERS', profile['followers'])]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="300" viewBox="0 0 920 300" role="img"><title>GitHub public statistics</title><rect x="1" y="1" width="918" height="298" rx="14" fill="#0F172A" stroke="#35405B"/><g font-family="monospace">', '<text x="24" y="30" fill="#C4B5FD" font-size="16" font-weight="bold">PUBLIC DASHBOARD // LIVE DATA</text>']
    for i, (label, value) in enumerate(metrics):
        x = 20 + i*225
        parts += [f'<rect x="{x}" y="45" width="205" height="85" rx="9" fill="#182238" stroke="#334155"/>', f'<text x="{x+15}" y="71" font-size="12" fill="#CBD5E1">{label}</text>', f'<text x="{x+15}" y="108" font-size="29" font-weight="bold" fill="#38BDF8">{value}</text>']
    parts.append('<text x="24" y="157" fill="#C4B5FD" font-size="15" font-weight="bold">PRIMARY LANGUAGES / ORIGINAL REPOS*</text>')
    total = sum(langs.values())
    colors = ['#38BDF8','#A78BFA','#34D399','#FBBF24','#FB7185']
    if total:
        top = langs.most_common(4)
        rest = total - sum(n for _, n in top)
        if rest: top.append(('Other', rest))
        x = 24
        for i, (lang, n) in enumerate(top):
            w = n/total*872
            parts.append(f'<rect x="{x:.2f}" y="174" width="{w:.2f}" height="13" fill="{colors[i]}"/>')
            x += w
            lx = 24 + (i%3)*293; ly = 211 + (i//3)*25
            parts.append(f'<circle cx="{lx+5}" cy="{ly-4}" r="4" fill="{colors[i]}"/><text x="{lx+15}" y="{ly}" fill="#E2E8F0" font-size="12">{esc(lang[:23])} · {n}</text>')
    else:
        parts.append('<text x="24" y="205" fill="#CBD5E1" font-size="14">No primary languages in original public repositories yet.</text>')
    date = datetime.datetime.now(datetime.timezone.utc).date()
    parts.append(f'<text x="24" y="280" font-size="11" fill="#94A3B8">* Excludes forks and the profile repository. Updated {date} UTC.</text></g></svg>')
    (ROOT/'profile/dashboard.svg').write_text(''.join(parts), encoding='utf-8')
    # Markdown labels are escaped; omit external descriptions to avoid injecting markup.
    def label(s): return re.sub(r'([\\`*_{}\[\]()#+.!|<>])', r'\\\1', str(s)).replace('\n',' ').replace('\r',' ')
    recent = sorted(own, key=lambda r: r.get('pushed_at') or '', reverse=True)[:4]
    forks = sorted([r for r in repos if r.get('fork')], key=lambda r: r.get('pushed_at') or '', reverse=True)[:3]
    lines = []
    if recent:
        lines.extend(['**Recently updated original repositories**', ''])
        for r in recent:
            url = 'https://github.com/' + urllib.parse.quote(USER, safe='') + '/' + urllib.parse.quote(r['name'], safe='')
            lines.append(f"- [{label(r['name'])}]({url}) — {label(r.get('language') or 'Repository')}")
    if forks:
        if lines: lines.append('')
        lines.extend(['**Recently updated forks** (projects originally created by others)', ''])
        for r in forks:
            url = 'https://github.com/' + urllib.parse.quote(USER, safe='') + '/' + urllib.parse.quote(r['name'], safe='')
            lines.append(f"- [{label(r['name'])}]({url}) — Fork")
    if not lines: lines.append('No public projects to list yet.')
    lines.extend(['', f'[Browse all repositories](https://github.com/{USER}?tab=repositories).'])
    readme = ROOT/'README.md'
    content = readme.read_text(encoding='utf-8')
    start, end = '<!-- RADAR:START -->', '<!-- RADAR:END -->'
    before, remainder = content.split(start, 1)
    _, after = remainder.split(end, 1)
    readme.write_text(before + start + '\n' + '\n'.join(lines) + '\n' + end + after, encoding='utf-8')

if __name__ == '__main__':
    profile = api('/users/' + urllib.parse.quote(USER, safe=''))
    repos = []
    for page in range(1, 1001):
        batch = api(f'/users/{urllib.parse.quote(USER, safe="")}/repos?type=owner&per_page=100&page={page}')
        repos.extend(batch)
        if len(batch) < 100: break
    else: raise RuntimeError('Repository pagination limit reached')
    render(profile, repos)
