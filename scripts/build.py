"""Render the static portfolio from shared templates and editable content.

Run `python3 scripts/build.py` after editing content or templates.
Run `python3 scripts/build.py --check` to verify generated files are current.
No third-party dependencies are required. GitHub Pages serves the generated HTML.
"""
from pathlib import Path
from html import escape
import argparse
import json
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://adebanjiadelowo.github.io/'
PROJECTS = json.loads((ROOT/'content/projects.json').read_text())
BY_SLUG = {p['slug']: p for p in PROJECTS}
# PhysicsNeMo studies keep their own pages; these entries only add them to the project cards.
STUDIES = json.loads((ROOT/'content/studies.json').read_text())
CARDS = {p['slug']: p for p in PROJECTS + STUDIES}
THEMES = [
    ('inverse-imaging', 'inverse', 'Inverse problems, imaging and data assimilation',
     'Recovering what cannot be measured directly: images from too few sensors, material maps from photon counts, particle distributions from magnetic signals and the state of a chaotic system from noisy observations.',
     ['photoacoustic', 'spectral-ct', 'mrxi', 'image-inpainting', 'lorenz96']),
    ('scientific-ml', 'learning', 'Scientific machine learning and model reduction',
     'When can a smaller or learned model stand in for a full numerical solver? I compare reduced models, neural operators, graph networks and physics-informed networks against verified references.',
     ['burgers-rom', 'pino-darcy', 'sbinn', 'fno-darcy', 'meshgraphnet-vortex', 'cavity-pinns']),
    ('numerical-pdes', 'numerical', 'Numerical PDEs and fluid dynamics',
     'Solvers I built and checked against convergence rates, manufactured solutions and published benchmarks, from turbulence and cylinder flow to the mixing problem of my M.Sc. thesis.',
     ['navier-stokes', 'cylinder-flow', 'mixing']),
]
FEATURED = ['photoacoustic', 'pino-darcy', 'burgers-rom', 'spectral-ct', 'navier-stokes', 'lorenz96']
SIZES = json.loads((ROOT/'content/image-sizes.json').read_text())
TEMPLATE = (ROOT/'templates/base.html').read_text()

def image(path, alt, cls='', lazy=True):
    dimensions = SIZES.get(path)
    size = f' width="{dimensions[0]}" height="{dimensions[1]}"' if dimensions else ''
    loading = ' loading="lazy"' if lazy else ''
    return f'<img src="./{path}" alt="{escape(alt)}" class="{cls}"{size}{loading} decoding="async">'

def status_line(p):
    badge = p.get('badge')
    label = f'<span class="status-badge status-{badge.lower().replace(" ", "-")}">{escape(badge)}</span>' if badge else ''
    return f'<p class="project-status">{label}{escape(p["status"])}</p>'

def card(p, featured=False):
    href = p.get('href', f"./projects/{p['slug']}.html")
    illustration = ''
    if featured and p['image']:
        label = {'navier-stokes': 'Full-order vorticity at t = 3', 'darcy': 'Reconstructed log permeability', 'topology-optimization': 'Optimised material layout'}.get(p['slug'], p['image_caption'])
        illustration = f'<div class="card-visual"><div class="thumbnail thumbnail-{p["slug"]}">{image(p["image"], label)}</div><p class="thumbnail-caption">{label}</p></div>'
    elif p['image']:
        illustration = f'<a class="project-preview" href="{href}">{image(p["image"], p["image_alt"])}<span>{escape(p["image_caption"])}</span></a>'
    return f'''<article class="project-card{' featured-card' if featured else ''}" id="{p['slug']}" data-group="{p['group']}">
    {illustration}<div class="card-body"><p class="eyebrow">{escape(p['category'])}</p>
    <h3><a href="{href}">{escape(p['title'])}</a></h3>
    <p class="card-purpose">{escape(p['purpose'])}</p><p>{escape(p.get('summary') or p['result'])}</p><a class="section-link" href="{href}" aria-label="Read case study: {escape(p['title'])}">Read case study →</a></div></article>'''

def order_project_lists(content):
    ranks = {p['slug']: i for i, p in enumerate(PROJECTS)}
    urls = {p['code'].rstrip('/'): p['slug'] for p in PROJECTS}
    def reorder(match):
        items = re.findall(r'<li\b[^>]*>.*?</li>', match.group(2), re.S)
        def priority(item):
            local = re.search(r'href="\./projects/([^"/]+)\.html"', item)
            if local:
                return ranks.get(local.group(1), len(ranks))
            external = re.search(r'href="([^"]+)"', item)
            return ranks.get(urls.get(external.group(1).rstrip('/'), ''), len(ranks)) if external else len(ranks)
        return match.group(1) + '\n' + '\n'.join(sorted(items, key=priority)) + '\n</ul>'
    return re.sub(r'(<ul[^>]*class="[^"]*\bproject-order\b[^"]*"[^>]*>)(.*?)</ul>', reorder, content, flags=re.S)

def visual_gallery(slugs):
    items=[]
    for p in PROJECTS:
        if p['slug'] not in slugs:
            continue
        slug=p['slug']
        items.append(f'<a class="gallery-item" href="./projects/{slug}.html">{image(p["image"], p["image_alt"])}<span>{escape(p["title"])}</span></a>')
    return '<div class="visual-gallery">'+''.join(items)+'</div>'

GENAI_PROJECTS = "<section class=\"home-section\" aria-labelledby=\"genai-projects\"><h2 id=\"genai-projects\">Generative AI &amp; LLM Applications</h2><p>I have also been experimenting with retrieval-augmented generation. I check whether the right evidence is retrieved, whether answers are supported by it, and where the systems fail. These are research projects, not production deployments.</p><div class=\"project-grid\"><article class=\"project-card\"><div class=\"card-body\"><p class=\"eyebrow\">Multimodal RAG · Document understanding</p><h3>Multimodal Visual RAG</h3><p class=\"card-purpose\">Can a question-answering system find useful evidence across pages that mix text, charts, tables and images?</p><p>I compared text-based retrieval with visual and hybrid approaches, then checked how well the answers were grounded in the source pages. On the textbook corpus I tested, the text-hybrid baseline was strong; adding visual retrieval did not give a meaningful improvement. The GPU experiments are still pending.</p><p class=\"project-status\">Research evaluation · corpus-specific results</p></div></article><article class=\"project-card\"><div class=\"card-body\"><p class=\"eyebrow\">Legal RAG · Citation verification</p><h3>Legal Research RAG</h3><p class=\"card-purpose\">I wanted to see how reliably a retrieval system could find case law and support its summaries with citations.</p><p>I tested keyword, dense and hybrid retrieval, along with reranking, jurisdiction and date filters, citation checks and abstention. Across 2,000 queries, BM25 scored 0.176 nDCG@10, while normalized-score hybrid retrieval reached 0.186. Checking whether a citation exists worked well; checking whether it truly supports a claim and knowing when to abstain were harder.</p><p class=\"project-status\">Research implementation · not legal advice; no citator</p></div></article></div></section>"
ADDITIONAL_PROJECTS = "<section class=\"home-section\" aria-labelledby=\"additional-projects\"><h2 id=\"additional-projects\">Additional projects</h2><p>Here are a few other projects I have worked on. The linked repositories have more detail about their current state.</p><ul><li><a href=\"https://github.com/AdebanjiAdelowo/darcy-inverse-problem\">Darcy inverse problem</a> — PDE-constrained and Bayesian inversion</li><li>Topology optimisation — finite elements and SIMP</li><li>DSA learning portal — educational software</li><li>FinBERT distillation — 19% smaller model and up to 1.46× faster inference in the reported evaluation</li></ul></section>"


def theme_cards(slugs):
    return ''.join(card(CARDS[slug]) for slug in slugs)

def home():
    selected=theme_cards(FEATURED)
    total=len(CARDS)
    themes=''.join(f'<div><h3><a href="./projects.html#{tid}">{escape(title)}</a></h3><p>{escape(intro)} ({len(slugs)} projects)</p></div>' for tid,_,title,intro,slugs in THEMES)
    return ('<p class="hero-role">Applied Mathematician &amp; Machine Learning Engineer</p><p class="lede">I studied mathematics before moving into machine learning and software engineering, and I work where numerical methods meet real data: verifying solvers, testing learned models and building the software around them. I care about more than whether a model produces a good result—I want to understand why it works, how reliably it performs and where it breaks down.</p><p class="availability">I am interested in research, PhD and engineering roles where I can put my mathematics and software experience to work.</p>'
        '<div class="cta-row hero-actions"><a href="./projects.html" class="btn btn-primary">Explore research projects</a><a href="./cv.html" class="btn btn-outline">View CVs</a><a href="./contact.html" class="btn btn-outline">Contact me</a></div>'
        '<section class="home-section audience-paths" aria-labelledby="explore-by-goal"><h2 id="explore-by-goal">Explore by interest</h2><div class="audience-grid">'
        '<article class="audience-card"><h3>Researchers &amp; PhD supervisors</h3><p>I work on numerical PDEs, inverse problems and scientific machine learning. Each case study states the question, how I checked the result and where the conclusion stops holding.</p><a class="section-link" href="./research.html">Research overview →</a> <a class="section-link" href="./research-outputs.html">Research outputs →</a> <a class="section-link" href="./cv.html#academic-cv">Academic CV →</a></article>'
        '<article class="audience-card"><h3>ML &amp; software engineering teams</h3><p>At Intuos I built flight-phase classifiers on aircraft telemetry (F1 0.98) and telemetry tools with a monitoring dashboard used by more than 200 people; at N-and Italia I predicted vending-machine delivery failures from more than 5 million transactions. My industry CV has the details.</p><a class="section-link" href="./experience.html">Professional experience →</a> <a class="section-link" href="./cv.html#industry-cv">Industry CV →</a></article>'
        '<article class="audience-card audience-card-wide"><h3>Curious about the work?</h3><p>Every project starts from a plain question: can a scanner tell iodine from calcium, can a network learn how blood sugar responds to a meal, does a cheaper model still predict the flow? Pick a question that interests you and follow it.</p><a class="section-link" href="./projects.html">Browse projects by theme →</a> <a class="section-link" href="./contact.html">Ask me about it →</a></article>'
        '</div></section>'
        f'<section class="home-section" aria-labelledby="selected-work"><div class="section-heading"><h2 id="selected-work">Selected research</h2><a href="./projects.html">All {total} projects by theme →</a></div><div class="project-grid">'+selected+'</div></section>'
        '<section class="home-section" aria-labelledby="research-themes"><h2 id="research-themes">Research themes</h2><div class="theme-list">'+themes+'</div></section>'
        '<section class="home-section" aria-labelledby="industry"><h2 id="industry">Professional experience</h2><p>In industry, I have built models, data-processing tools and software for aviation and other operational problems.</p><a href="./experience.html">Professional experience →</a></section><section class="home-section" aria-labelledby="background"><h2 id="background">Background</h2><p>M.Sc. in Mathematical Engineering, University of L’Aquila; B.Sc. in Mathematics, Obafemi Awolowo University.</p><a href="./education.html">Education →</a></section><section class="contact-panel" aria-labelledby="collaboration"><h2 id="collaboration">Research and collaboration</h2><a class="btn btn-primary" href="./contact.html">Get in touch</a></section>')

def project_index():
    listed=[slug for *_,slugs in THEMES for slug in slugs]
    assert sorted(listed)==sorted(CARDS) and len(listed)==len(set(listed)), 'every project card must appear in exactly one theme'
    jump='<nav class="research-jump" aria-label="Project themes"><strong>Jump to a theme</strong><ul>'+''.join(f'<li><a href="#{tid}">{escape(title)}</a></li>' for tid,_,title,_,_ in THEMES)+'<li><a href="#genai-projects">Generative AI &amp; LLM applications</a></li><li><a href="#additional-projects">Additional projects</a></li></ul></nav>'
    groups=''
    for tid,group,title,intro,slugs in THEMES:
        extra='<p><a class="section-link" href="./physicsnemo.html">All five PhysicsNeMo studies, with interim results and next experiments →</a></p>' if tid=='scientific-ml' else ''
        groups+=f'<section class="project-group" aria-labelledby="{tid}"><div class="section-heading"><h2 id="{tid}">{escape(title)}</h2><p class="project-count">{len(slugs)} projects</p></div><p>{escape(intro)}</p><div class="project-grid">'+theme_cards(slugs)+'</div>'+extra+'</section>'
    return f'<p class="lede">Here are {len(CARDS)} research problems I have worked through, grouped by theme. Each case study starts from a plain question, explains what I tried and how I checked the results, and links to the code.</p>'+jump+groups+GENAI_PROJECTS+ADDITIONAL_PROJECTS

def case_study(p):
    detail=(ROOT/f"content/projects/{p['slug']}.html").read_text()
    # Supply dimensions and a direct full-resolution view for existing figures.
    def figure(match):
        attrs=match.group(1)
        src=re.search(r'src="([^"]+)"',attrs).group(1)
        local=src.removeprefix('./')
        if local in SIZES:
            w,h=SIZES[local]
            attrs+=f' width="{w}" height="{h}"'
        else:
            attrs+=' class="external-figure"'
        attrs+=' decoding="async"'
        return f'<a class="figure-link" href="{src}" aria-label="Open figure at full resolution"><img {attrs}></a>'
    detail=re.sub(r'<img\s+([^>]*?)/?>',figure,detail)
    detail=detail.replace('</figcaption>',' <span class="figure-hint">Select figure to enlarge.</span></figcaption>')
    # Consistent headings without changing research findings or their caveats.
    headings = {'Problem': 'Research question', 'Approach': 'Methodology', 'Verification': 'Experimental setup and verification', 'Key finding': 'Quantitative findings', 'Result': 'Quantitative findings', 'Diagnosis': 'Failure analysis'}
    for old, new in headings.items():
        detail = detail.replace(f'>{old}</h2>', f'>{new}</h2>')
    if 'Experimental setup and verification</h2>' not in detail:
        detail = '<div class="research-facet"><h2 class="facet-label">Experimental setup and verification</h2><p>The methods, results and linked repository explain how I ran and checked this study. The findings have not been independently verified beyond what is documented there.</p></div>' + detail
    if 'Quantitative findings</h2>' not in detail:
        detail = '<div class="research-facet"><h2 class="facet-label">Quantitative findings</h2><p>' + escape(p['result']) + '</p></div>' + detail
    if 'Limitations</h2>' not in detail:
        detail += '<div class="research-facet"><h2 class="facet-label">Limitations</h2><p>These results apply to the configurations and datasets I tested; I would not assume they carry over unchanged to other settings.</p></div>'
    detail += '<div class="research-facet"><h2 class="facet-label">Reproducibility</h2><p>I have linked the source code and available experiment records so others can inspect how the work was done. The findings are specific to the setup described here.</p></div>'
    prefix=f'''<p class="eyebrow case-category">{escape(p['category'])}</p>
<div class="contribution"><h2>My contribution</h2><p>{escape(p['contribution'])}</p></div>
{status_line(p)}
<p class="case-result">{escape(p['result'])}</p>
<div class="cta-row"><a class="btn btn-primary" href="{escape(p['code'])}">View source code ↗</a><a class="btn btn-outline" href="./projects.html#{p['slug']}">All projects</a></div>'''
    return prefix+detail+f'<p class="back-link"><a href="./projects.html#{p["slug"]}">← Back to project index</a></p>'

PAGES={
 'index':('Adebanji Adelowo','Machine learning engineer and applied mathematician building data systems, ML applications, and scientific computing software.'),
 'cv':('CV','Download my industry CV for machine learning, data science, and engineering roles.'),
 'projects':('Projects','Numerical simulation, inverse problems, scientific ML, and engineering case studies with evaluation settings and limitations.'),
 'physicsnemo-pino-darcy':('PINO Darcy','PhysicsNeMo PINO Darcy study: experimental scope, results, figures and next steps.'),
 'physicsnemo-fno-darcy':('FNO Darcy','PhysicsNeMo FNO Darcy study: experimental scope, results, figures and next steps.'),
 'physicsnemo-meshgraphnet-vortex':('MeshGraphNet Vortex','PhysicsNeMo MeshGraphNet Vortex study: experimental scope, results, figures and next steps.'),
 'physicsnemo-stokes-meshgraphnet':('Stokes MeshGraphNet','PhysicsNeMo Stokes MeshGraphNet study: experimental scope, results, figures and next steps.'),
 'physicsnemo-cavity-pinns':('Lid-driven cavity PINNs','PhysicsNeMo Lid-driven cavity PINNs study: experimental scope, results, figures and next steps.'),
 'physicsnemo':('PhysicsNeMo Research','Five PhysicsNeMo studies with interim results and next experimental steps.'),
 'research':('Research','Research in numerical PDEs, inverse problems, uncertainty quantification, reduced-order modelling, and scientific machine learning.'),
 'experience':('Experience','Professional experience in data science, machine learning, aviation analytics, and engineering software.'),
 'education':('Education','Mathematics and mathematical engineering education, thesis work, academic awards, and mentorship.'),
 'skills':('Skills','Mathematical methods, scientific computing, machine learning, and software engineering skills.'),
 'contact':('Contact','Contact Adebanji Adelowo about research, collaboration, scientific computing, and machine learning roles.'),
 'research-outputs':('Research Outputs','Theses and open-source research software in applied mathematics, numerical simulation, and scientific ML.'),
}

def render(filename,heading,description,content,active='',home_page=False):
    content=order_project_lists(content)
    nested='/' in filename
    root='../' if nested else './'
    links=[]
    for slug,label in [('index','Home'),('research','Research'),('projects','Projects'),('experience','Experience'),('cv','CV'),('contact','Contact')]:
        href=root+(slug+'.html')
        attrs=' aria-current="page"' if active==slug else ''
        links.append(f'<li><a href="{href}"{attrs}>{label}</a></li>')
    # Replace legacy project anchors with direct case-study routes, preserving index anchors externally.
    for slug in BY_SLUG:
        content=content.replace(f'href="./projects.html#{slug}"',f'href="./projects/{slug}.html"') if not nested else content
    if nested:
        content=re.sub(r'(href|src)="\./',r'\1="../',content)
    title='Adebanji Adelowo | Machine Learning & Applied Mathematics' if home_page else heading+' | Adebanji Adelowo'
    before_title=f'<a class="breadcrumb" href="{root}projects.html">← Projects</a>' if nested else ''
    if home_page:
        before_title='<img class="home-avatar" src="./images/profile/adebanji_avatar.webp" alt="Cartoon avatar with glasses" width="320" height="320" decoding="async">'
        aliases={'selected-work':['research-projects-h'], 'research-themes':['areas-h','interests-h'], 'industry':['applied-projects-h'], 'background':['about-h','profile-h'], 'collaboration':['contact-h']}
        for target,old_ids in aliases.items():
            marker=''.join(f'<span id="{old}" class="anchor-alias"></span>' for old in old_ids)
            content=re.sub(r'(<section[^>]+aria-labelledby="'+target+r'">)',lambda m: marker+m.group(1),content)
    values=dict(title=escape(title),description=escape(description),canonical=BASE+('' if home_page else filename),root=root,navigation=''.join(links),body_class='home' if home_page else ('case-study' if nested else ''),heading=escape(heading),before_title=before_title,content=content)
    result=TEMPLATE
    for key,value in values.items():result=result.replace('{{'+key+'}}',value)
    return "\n".join(line.rstrip() for line in result.splitlines())+"\n"

def outputs():
    result={}
    for slug,(heading,description) in PAGES.items():
        content=home() if slug=='index' else project_index() if slug=='projects' else (ROOT/f'content/{slug}.html').read_text()
        result[slug+'.html']=render(slug+'.html',heading,description,content,slug,slug=='index')
    for p in PROJECTS:
        name='projects/'+p['slug']+'.html'
        result[name]=render(name,p['title'],p['result'],case_study(p),'projects')
    urls=[BASE+('' if name=='index.html' else name) for name in result]
    result['sitemap.xml']='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{url}</loc></url>\n' for url in urls)+'</urlset>\n'
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    stale=[]
    rendered=outputs()
    for filename,text in rendered.items():
        path=ROOT/filename
        if args.check:
            if not path.exists() or path.read_text()!=text:stale.append(filename)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(text)
    if stale:raise SystemExit('Generated files are stale: '+', '.join(stale))
    print(('Checked' if args.check else 'Rendered')+f' {len(rendered)-1} HTML pages and sitemap.')
