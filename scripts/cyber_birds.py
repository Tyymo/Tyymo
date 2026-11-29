"""Generate a self-contained animated contribution arcade SVG."""
from pathlib import Path
from datetime import timedelta
from xml.sax.saxutils import escape
from activity import get_days

ROOT = Path(__file__).resolve().parents[1]
COLORS = ['#4338CA', '#6366F1', '#A78BFA', '#C4B5FD']


def render(days):
    days = sorted(days)[-31:]
    if len(days) != 31 or any(b[0]-a[0] != timedelta(days=1) for a,b in zip(days, days[1:])):
        raise ValueError('Expected 31 consecutive contribution days')
    groups = [days[i:i+7] for i in range(0, 31, 7)]
    active = [i for i,g in enumerate(groups) if any(n for _,n in g)]
    total = sum(n for _,n in days)
    duration = max(5, len(active)*2.6+2)
    hits = {g: (0.7+i*2.6, 2.0+i*2.6) for i,g in enumerate(active)}
    def fmt(t): return f'{t/duration:.6f}'
    def visibility(a,b):
        if a == 0:
            times = f'0;{fmt(b)};1'; values = '1;0;0'
        elif b >= duration:
            times = f'0;{fmt(a)};1'; values = '0;1;1'
        else:
            times = f'0;{fmt(a)};{fmt(b)};1'; values = '0;1;0;0'
        return f'<animate attributeName="opacity" values="{values}" keyTimes="{times}" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/>'
    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="350" viewBox="0 0 920 350" role="img">',
         '<title>Cyber Birds — animated GitHub contribution arcade</title>',
         f'<desc>{total} contributions over 31 days, from {days[0][0]} to {days[-1][0]}. Animated replay, not an interactive game.</desc>',
         '''<defs>
          <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#151C30"/><stop offset="1" stop-color="#080C18"/></linearGradient>
          <linearGradient id="bird"><stop stop-color="#A78BFA"/><stop offset="1" stop-color="#22D3EE"/></linearGradient>
          <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" stroke="#64748B" stroke-opacity=".09" fill="none"/></pattern>
          <clipPath id="frame"><rect x="1" y="1" width="918" height="348" rx="14"/></clipPath>
          <g id="player"><path d="M-15 -3L-30 -11L-24 4L-30 12L-12 8" fill="#6366F1"/><circle r="19" fill="url(#bird)" stroke="#C4B5FD" stroke-width="1.5"/><path d="M-7 -10L-1 -21L5 -14" fill="#A78BFA"/><path d="M15 -2L29 5L15 12Z" fill="#FBBF24"/><circle cx="7" cy="1" r="6" fill="#F8FAFC"/><circle cx="9" cy="2" r="2.8" fill="#151C30"/><path d="M0 -8L12 -4" stroke="#151C30" stroke-width="4" stroke-linecap="round"/><path d="M-10 2Q-18 10 -3 13" fill="none" stroke="#4338CA" stroke-width="2"/></g>
          </defs><g clip-path="url(#frame)"><rect width="920" height="350" fill="url(#sky)"/><rect width="920" height="350" fill="url(#grid)"/>''']
    def text(x,y,s,size=13,color='#C4B5FD',anchor='start'):
        return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" text-anchor="{anchor}" font-family="monospace">{escape(str(s))}</text>'
    p += [text(24,30,'CYBER BIRDS // CONTRIBUTION SMASH',20),text(24,51,f'{days[0][0]} — {days[-1][0]}  |  31 DAYS',12,'#94A3B8'), text(895,51,f'TOTAL: {total}',13,'#94A3B8','end')]
    for i in range(40):
        p.append(f'<circle cx="{(i*137+45)%900+10}" cy="{(i*73+23)%180+65}" r="1" fill="#A78BFA" opacity=".25"/>')
    p += ['<path d="M0 291H920V350H0Z" fill="#111827"/><path d="M0 291H920" stroke="#6366F1" stroke-width="2"/>', '<path d="M100 290V222L80 189M100 222L121 189" fill="none" stroke="#818CF8" stroke-width="10" stroke-linecap="round"/><path d="M80 189L100 207L121 189" stroke="#22D3EE" stroke-width="3" fill="none"/>', '<use href="#player" x="100" y="199" opacity=".6"/>']
    for i,g in enumerate(groups):
        x = 400+103*i
        p.append(text(x+34,310,f'W{i+1:02}',11,'#94A3B8','middle'))
        p.append(text(x+34,326,f'{sum(n for _,n in g)} pts',11,'#C4B5FD','middle'))
        for j,(d,n) in enumerate(g):
            y=267-j*25
            if not n:
                p.append(f'<rect x="{x}" y="{y}" width="68" height="22" rx="4" fill="#1E293B" stroke="#353C60" opacity=".52"><title>{d}: 0 contributions</title></rect>')
                continue
            impact = hits[i][1]
            t1,t2,t3=fmt(impact),fmt(impact+.42+j*.035),fmt(impact+.72+j*.035)
            c=COLORS[min(3,n-1)]
            p.append(f'<g><title>{d}: {n} contributions</title><rect x="{x}" y="{y}" width="68" height="22" rx="4" fill="{c}" stroke="#C4B5FD" stroke-opacity=".5"/>{text(x+34,y+15,n,12,"#FFFFFF","middle")}<animateTransform attributeName="transform" type="translate" values="0 0;0 0;{18+j*3} {22+j*7};{32+j*5} {75+j*9};{32+j*5} {75+j*9}" keyTimes="0;{t1};{t2};{t3};1" dur="{duration}s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;1;.6;0;0" keyTimes="0;{t1};{t2};{t3};1" dur="{duration}s" repeatCount="indefinite"/></g>')
        if i in hits:
            launch,impact = hits[i]
            # Arc sampled with a quadratic curve; the endpoint is the centre of the target tower.
            target_y=267-25*max(j for j,(_,n) in enumerate(g) if n)+11
            start=(100,199); control=((100+x+34)/2,25); end=(x+34,target_y)
            coords=[]; times=[]
            for j in range(13):
                t=j/12; u=1-t
                coords.append(f'{u*u*start[0]+2*u*t*control[0]+t*t*end[0]:.2f} {u*u*start[1]+2*u*t*control[1]+t*t*end[1]:.2f}')
                times.append(fmt(launch+(impact-launch)*t))
            p.append(f'<g opacity="0">{visibility(launch,impact+.025)}<use href="#player"/><animateTransform attributeName="transform" type="translate" values="'+ ';'.join([coords[0]]+coords+[coords[-1]])+'" keyTimes="'+';'.join(['0']+times+['1'])+f'" dur="{duration}s" repeatCount="indefinite"/></g>')
            for k in range(8):
                dx=[-36,-24,0,24,36,22,-22,0][k]; dy=[0,-25,-40,-25,0,22,22,38][k]
                p.append(f'<circle cx="{end[0]}" cy="{end[1]}" r="3" fill="{COLORS[k%4]}" opacity="0">{visibility(impact,impact+.42)}<animateTransform attributeName="transform" type="translate" values="0 0;0 0;{dx} {dy};{dx} {dy}" keyTimes="0;{fmt(impact)};{fmt(impact+.42)};1" dur="{duration}s" repeatCount="indefinite"/></circle>')
    score=0; a=0
    for i in active+[None]:
        b=hits[i][1] if i is not None else duration
        if not active: p.append(text(895,30,'SCORE: 0',18,'#22D3EE','end'))
        else: p.append(f'<g opacity="{1 if a==0 else 0}">{text(895,30,f"SCORE: {score}",18,"#22D3EE","end")}{visibility(a,b)}</g>')
        if i is not None: score+=sum(n for _,n in groups[i]); a=b
    p.append(text(24,316,'AUTOPLAY REPLAY',12,'#22D3EE'))
    p.append(text(24,333,'1 point = 1 contribution',11,'#94A3B8'))
    if not active: p.append(text(460,100,'READY FOR THE NEXT CONTRIBUTION',18,'#A78BFA','middle'))
    p.append('</g><rect x="1" y="1" width="918" height="348" rx="14" fill="none" stroke="#353C60"/></svg>')
    return '\n'.join(p)

if __name__ == '__main__':
    svg = render(get_days())
    out = ROOT/'profile'/'cyber-birds.svg'
    out.parent.mkdir(exist_ok=True)
    out.write_text(svg, encoding='utf-8')
