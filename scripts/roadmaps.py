"""Render roadmaps.html from content/roadmaps.json. Called by build.py."""
from html import escape
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT/'content/roadmaps.json').read_text())
HEADING = 'Six-month tech roadmaps where every month ends in proof'
TITLE = 'Proof-first tech roadmaps | Adebanji Adelowo'
DESCRIPTION = 'Free six-month roadmaps for AI engineering, machine learning engineering and scientific machine learning, with checks to pass each month.'


def bars(items, scale):
    return ''.join(
        f'<div class="bar{" hi" if b.get("best") else ""}"><span>{escape(b["label"])}</span>'
        f'<i style="width:{b["value"]/scale*100:.1f}%"></i><b>{escape(b["text"])}</b></div>\n' for b in items)


def month(route, number, m):
    key = f'{route}-{number}'
    resources = ''.join(
        f'<li><a href="{escape(DATA["resources"][r]["url"])}">{escape(DATA["resources"][r]["title"])}</a></li>' for r in m['resources'])
    checks = ''.join(
        f'<label class="c"><input type="checkbox" id="{key}-{i}"><span>{escape(c)}</span></label>\n' for i, c in enumerate(m['checks']))
    return f'''<article class="month" id="{key}" data-label="{escape(m['label'])}">
<div class="num" aria-hidden="true">{number}</div><div><header><h3>{escape(m['title'])}</h3><p>{escape(m['outcome'])}</p></header>
<div class="cols"><div><h4>Learn</h4><ul>{resources}</ul></div><div><h4>Build</h4><p>{escape(m['build'])}</p></div>
<div class="gate"><h4>Move on when all three are true</h4>
{checks}<label class="link">Your proof: {escape(m['proof'].lower())}<input type="url" id="{key}-url" placeholder="https://"></label></div></div></div></article>
'''


def roadmap(r):
    facts = ''.join(f'<div><h3>{escape(f["label"])}</h3><p>{escape(f["text"])}</p></div>' for f in r['facts'])
    months = ''.join(month(r['id'], i, m) for i, m in enumerate(r['months'], 1))
    e = r['example']
    return f'''<section class="roadmap" id="{r['id']}" aria-labelledby="{r['id']}-name">
<div class="band"><div class="in"><h2 id="{r['id']}-name">{escape(r['name'])} roadmap</h2><p class="gap">{escape(r['description'])}</p>
<div class="facts">{facts}</div>
<div class="months">
{months}</div>
<div class="save" hidden><button class="act" type="button">Copy my evidence list</button><span role="status"></span></div>
<p class="small gap">Ticks and links are kept in this browser only. Nobody else can see them.</p></div></div>
<div class="band wash"><div class="in"><h2>What this looks like in a real project</h2>
<div class="ex"><div><h3>{escape(e['title'])}</h3><p class="gap">{escape(e['description'])}</p><p class="gap">{escape(e['lesson'])}</p><p class="gap"><a href="{escape(e['code'])}">See the code and full results</a></p></div>
<div><h4>{escape(e['measure'])}</h4>
{bars(e['bars'], e['scale'])}<h4 class="gap">What didn’t work</h4><p>{escape(e['failure'])}</p></div></div></div></div>
</section>
'''


def render(template, base):
    tabs = ''.join(f'<a href="#{r["id"]}">{escape(r["name"])}</a>' for r in DATA['roadmaps'])
    market = bars(DATA['market'], 75)
    content = (ROOT/'content/roadmaps.html').read_text()
    for key, value in {'heading': escape(HEADING), 'tabs': tabs, 'roadmaps': ''.join(map(roadmap, DATA['roadmaps'])), 'market': market}.items():
        content = content.replace('{{'+key+'}}', value)
    for key, value in {'title': TITLE, 'description': DESCRIPTION, 'canonical': base+'roadmaps.html', 'base': base, 'content': content}.items():
        template = template.replace('{{'+key+'}}', value)
    return '\n'.join(line.rstrip() for line in template.splitlines())+'\n'
