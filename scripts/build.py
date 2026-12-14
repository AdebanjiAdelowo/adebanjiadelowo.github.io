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
# The flagship section on the home page shows 'mixing', the M.Sc. thesis; these follow it as cards.
FEATURED = ['photoacoustic', 'navier-stokes', 'pino-darcy']
MOVED = {'research': 'projects'}  # old pages that now forward to another page
ROADMAPS = 'https://proof-first-roadmaps.vercel.app/'  # separate site; roadmaps.html forwards to it
NAV = [('index','Home'),('projects','Research & Projects'),('experience','Experience'),('about','About'),('cv','CV'),('contact','Contact')]
# Plain-language wording for the home page; the project index and case studies keep the technical text.
HOME_TEXT = {
    'photoacoustic': {
        'purpose': 'Can a trained network sharpen a medical image when there are too few sensors?',
        'summary': 'On simulated images like the ones it was trained on, the learned method clearly beat the classical one. With 64 sensors, it fell behind on thin shapes it had never seen. A model can look excellent until the images change.',
        'image': 'images/photoacoustic/home_examples.png',
        'image_alt': 'True image, classical reconstruction and learned reconstruction of a blob, a disc and a thin curved vessel; the learned result matches the blob but blurs the disc and the vessel, which it was not trained on',
        'image_caption': 'True image, classical result and one learned method (a diffusion model); only the blob (top) was like its training images'},
    'navier-stokes': {
        'purpose': 'Can a small model replace an expensive flow simulation?',
        'summary': 'It reproduced the flows it was built from almost perfectly, but failed on new ones, with a typical error close to 100%. Fitting known data well was no guarantee of predicting anything new.',
        'image_caption': 'Full simulation (top) and small model (bottom) on a flow it was built from'},
    'pino-darcy': {
        'purpose': 'Does teaching a neural network the physics make it more accurate?',
        'summary': 'In this test, yes. After I corrected a mismatch between the original example and its data, adding the governing equation to training cut the average error by 21.6%. A repeat on different hardware gave 21.5%. Both used one benchmark.',
        'image_caption': 'Error for each training run, on two types of hardware'},
}
FLAGSHIP = ('<section class="flagship" aria-labelledby="flagship"><p class="eyebrow">Flagship project · M.Sc. thesis</p>'
    '<h2 id="flagship">What is the fastest way to stir a fluid?</h2>'
    '<p>Stirring spreads dye through water, or heat through air. With a limit on how strongly you can stir, the shape of the flow matters. My master’s thesis at the University of L’Aquila studied how fast mixing can be, and simulated a strategy that picks the best stirring motion at every instant.</p>'
    '<div class="flagship-body"><figure><a class="figure-link" href="./images/thesis/home_frames.png" aria-label="Open figure at full resolution">{image}</a><figcaption>Four patches of dye (red and blue) stretched into thin threads; t is time in the simulation.</figcaption></figure>'
    '<ul class="flagship-stats"><li><strong>8 pattern sizes</strong><span>simulated and compared with a proven limit on how fast any flow can mix</span></li><li><strong>5 grid sizes</strong><span>in a later check: over matching time windows, the fitted result barely changed</span></li><li><strong>No single rate</strong><span>mixing speed depended on the starting pattern and changed over time</span></li></ul></div>'
    '<p>The theory sets a speed limit; it does not promise that this strategy reaches it. I wrote the Python solver as a port of Gautam Iyer’s MATLAB code, then added tests and the finer-grid study after the thesis.</p>'
    '<div class="cta-row"><a class="btn btn-primary" href="./projects/mixing.html">Read the case study</a><a class="btn btn-outline" href="https://github.com/AdebanjiAdelowo/Master-Thesis">View code and thesis ↗</a></div></section>')
HOME_WORK = [
    ('Applied AI · Document search', 'Multimodal Visual RAG', 'https://github.com/AdebanjiAdelowo/multimodal-visual-rag', 'Can AI find the right page in a textbook full of charts and tables?',
     'Across 1,360 pages, a small image-based search model did not beat searching the text. A larger one did, scoring 0.739 on a standard ranking measure (nDCG@10), against 0.689 for the best text-only search.', 'View code and results ↗'),
]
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

GENAI_PROJECTS = "<section class=\"home-section\" aria-labelledby=\"genai-projects\"><h2 id=\"genai-projects\">Generative AI &amp; LLM Applications</h2><p>I have also been experimenting with retrieval-augmented generation. I check whether the right evidence is retrieved, whether answers are supported by it, and where the systems fail. These are research projects, not production deployments.</p><div class=\"project-grid\"><article class=\"project-card\"><div class=\"card-body\"><p class=\"eyebrow\">Multimodal RAG · Document understanding</p><h3>Multimodal Visual RAG</h3><p class=\"card-purpose\">Can a question-answering system find useful evidence across pages that mix text, charts, tables and images?</p><p>I compared text-based retrieval with visual and hybrid approaches, then checked how well the answers were grounded in the source pages. On 1,360 textbook pages and 215 questions, the result depended on the visual model: a small one did not beat searching the text, while a larger one, ColQwen2, did (nDCG@10 0.739 against 0.689 for hybrid text search and 0.664 for dense text search).</p><p class=\"project-status\">Research evaluation · corpus-specific results</p><a class=\"section-link\" href=\"https://github.com/AdebanjiAdelowo/multimodal-visual-rag\" aria-label=\"View code and results: Multimodal Visual RAG\">View code and results ↗</a></div></article><article class=\"project-card\"><div class=\"card-body\"><p class=\"eyebrow\">Legal RAG · Citation verification</p><h3>Legal Research RAG</h3><p class=\"card-purpose\">I wanted to see how reliably a retrieval system could find case law and support its summaries with citations.</p><p>I tested keyword, dense and hybrid retrieval, along with reranking, jurisdiction and date filters, citation checks and abstention. Across 2,000 queries, BM25 scored 0.176 nDCG@10, while normalized-score hybrid retrieval reached 0.186. Checking whether a citation exists worked well; checking whether it truly supports a claim and knowing when to abstain were harder.</p><p class=\"project-status\">Research implementation · not legal advice; no citator</p><a class=\"section-link\" href=\"https://github.com/AdebanjiAdelowo/legal-research-rag\" aria-label=\"View code and results: Legal Research RAG\">View code and results ↗</a></div></article></div></section>"
ADDITIONAL_PROJECTS = "<section class=\"home-section\" aria-labelledby=\"additional-projects\"><h2 id=\"additional-projects\">Additional projects</h2><p>Here are a few other projects I have worked on. The linked repositories have more detail about their current state.</p><ul><li><a href=\"https://github.com/AdebanjiAdelowo/darcy-inverse-problem\">Darcy inverse problem</a> — PDE-constrained and Bayesian inversion</li><li>Topology optimisation — finite elements and SIMP</li><li>DSA learning portal — educational software</li><li>FinBERT distillation — 19% smaller model and up to 1.46× faster inference in the reported evaluation</li></ul></section>"


def theme_cards(slugs):
    return ''.join(card(CARDS[slug]) for slug in slugs)

def home():
    work=''.join(f'''<article class="project-card"><div class="card-body"><p class="eyebrow">{escape(kind)}</p>
    <h3><a href="{href}">{escape(title)}</a></h3>
    <p class="card-purpose">{escape(purpose)}</p><p>{escape(summary)}</p><a class="section-link" href="{href}" aria-label="{escape(link.rstrip(' →↗'))}: {escape(title)}">{link}</a></div></article>''' for kind,title,href,purpose,summary,link in HOME_WORK)
    selected=''.join(card({**CARDS[slug],**HOME_TEXT[slug]}) for slug in FEATURED)
    total=len(CARDS)
    themes=''.join(f'<div><h3><a href="./projects.html#{tid}">{escape(title)}</a></h3><p>{escape(intro)} ({len(slugs)} projects)</p></div>' for tid,_,title,intro,slugs in THEMES)
    return ('<p class="hero-role">Applied Mathematician &amp; Machine Learning Engineer</p>'
        '<p class="hero-statement">I develop mathematical and machine-learning methods to model complex physical systems.</p>'
        '<p class="lede">I build computational models and test their accuracy, reliability and efficiency under challenging conditions. My background is in applied mathematics, and my research spans numerical PDEs, fluid dynamics, reduced-order modelling, scientific machine learning and physics-based AI.</p>'
        '<div class="cta-row hero-actions"><a href="#flagship" class="btn btn-primary">See my work</a><a href="./cv.html" class="btn btn-outline">View CVs</a><a href="./contact.html" class="btn btn-outline">Contact me</a></div>'
        '<p class="availability">I am interested in research, PhD and engineering roles where I can put my mathematics and software experience to work.</p>'
        +FLAGSHIP.replace('{image}',image('images/thesis/home_frames.png','Six simulation frames from t = 0 to t = 1.3 in which four square patches of red and blue dye are stretched into thin curved threads'))+
        f'<section class="home-section" aria-labelledby="selected-work"><div class="section-heading"><h2 id="selected-work">More selected work</h2><a href="./projects.html">All {total} case studies by theme →</a></div><div class="project-grid">'+selected+work+'</div></section>'
        '<section class="home-section audience-paths" aria-labelledby="explore-by-goal"><h2 id="explore-by-goal">Find what you need</h2><div class="audience-grid">'
        '<article class="audience-card"><h3>Researchers &amp; PhD supervisors</h3><p>Numerical PDEs, inverse problems and scientific machine learning. Each case study gives the question, how I checked the result and where the conclusion stops holding.</p><a class="section-link" href="./projects.html">Research &amp; projects →</a> <a class="section-link" href="./research-outputs.html">Research outputs →</a> <a class="section-link" href="./cv.html#academic-cv">Academic CV →</a></article>'
        '<article class="audience-card"><h3>ML &amp; software engineering teams</h3><p>Python, PyTorch, SQL, FastAPI, Docker and AWS, from data pipelines to tested models.</p><a class="section-link" href="./experience.html">Professional experience →</a> <a class="section-link" href="./skills.html">Skills →</a> <a class="section-link" href="./cv.html#industry-cv">Industry CV →</a></article>'
        '</div></section>'
        '<section class="home-section" aria-labelledby="research-themes"><h2 id="research-themes">Research themes</h2><div class="theme-list">'+themes+'</div></section>'
        '<section class="home-section" aria-labelledby="background"><h2 id="background">Background</h2><p>M.Sc. in Mathematical Engineering, University of L’Aquila; B.Sc. in Mathematics, Obafemi Awolowo University.</p><a href="./about.html">More about me →</a></section><section class="contact-panel" aria-labelledby="collaboration"><h2 id="collaboration">Have a question, a role or a research idea?</h2><a class="btn btn-primary" href="./contact.html">Get in touch</a></section>')

def project_index():
    listed=[slug for *_,slugs in THEMES for slug in slugs]
    assert sorted(listed)==sorted(CARDS) and len(listed)==len(set(listed)), 'every project card must appear in exactly one theme'
    jump='<nav class="research-jump" aria-label="Project themes"><strong>Jump to a theme</strong><ul>'+''.join(f'<li><a href="#{tid}">{escape(title)}</a></li>' for tid,_,title,_,_ in THEMES)+'<li><a href="#genai-projects">Generative AI &amp; LLM applications</a></li><li><a href="#additional-projects">Additional projects</a></li></ul></nav>'
    groups=''
    for tid,group,title,intro,slugs in THEMES:
        extra='<p><a class="section-link" href="./physicsnemo.html">All five PhysicsNeMo studies, with interim results and next experiments →</a></p>' if tid=='scientific-ml' else ''
        groups+=f'<section class="project-group" aria-labelledby="{tid}"><div class="section-heading"><h2 id="{tid}">{escape(title)}</h2><p class="project-count">{len(slugs)} projects</p></div><p>{escape(intro)}</p><div class="project-grid">'+theme_cards(slugs)+'</div>'+extra+'</section>'
    return f'<p class="lede">I started in applied mathematics, and I still begin by asking what the equations say and how a result can be checked. Here are {len(CARDS)} research problems, grouped by theme. Each case study starts from a plain question, explains what I tried and how I checked it, and links to the code.</p><p><a class="section-link" href="./research-outputs.html">Theses and research software →</a> <a class="section-link" href="./cv.html#academic-cv">Academic CV →</a></p>'+jump+groups+GENAI_PROJECTS+ADDITIONAL_PROJECTS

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
 'index':('Adebanji Adelowo','Applied mathematician and machine learning engineer developing mathematical and machine-learning methods to model complex physical systems.'),
 'cv':('CV','Download my industry CV for machine learning, data science, and engineering roles.'),
 'projects':('Research & Projects','Numerical simulation, inverse problems, scientific ML, and engineering case studies with evaluation settings and limitations.'),
 'physicsnemo-pino-darcy':('PINO Darcy','PhysicsNeMo PINO Darcy study: experimental scope, results, figures and next steps.'),
 'physicsnemo-fno-darcy':('FNO Darcy','PhysicsNeMo FNO Darcy study: experimental scope, results, figures and next steps.'),
 'physicsnemo-meshgraphnet-vortex':('MeshGraphNet Vortex','PhysicsNeMo MeshGraphNet Vortex study: experimental scope, results, figures and next steps.'),
 'physicsnemo-stokes-meshgraphnet':('Stokes MeshGraphNet','PhysicsNeMo Stokes MeshGraphNet study: experimental scope, results, figures and next steps.'),
 'physicsnemo-cavity-pinns':('Lid-driven cavity PINNs','PhysicsNeMo Lid-driven cavity PINNs study: experimental scope, results, figures and next steps.'),
 'physicsnemo':('PhysicsNeMo Research','Five PhysicsNeMo studies with interim results and next experimental steps.'),
 'research':('Research','Research and projects are now together on one page.'),
 'about':('About','Adebanji Adelowo: mathematics in Nigeria, mathematical engineering in Italy, and machine learning for engineering and science.'),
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
    for slug,label in NAV:
        href=root+(slug+'.html')
        attrs=' aria-current="page"' if active==slug else ''
        links.append(f'<li><a href="{href}"{attrs}>{escape(label)}</a></li>')
    # Replace legacy project anchors with direct case-study routes, preserving index anchors externally.
    for slug in BY_SLUG:
        content=content.replace(f'href="./projects.html#{slug}"',f'href="./projects/{slug}.html"') if not nested else content
    if nested:
        content=re.sub(r'(href|src)="\./',r'\1="../',content)
    title='Adebanji Adelowo | Machine Learning & Applied Mathematics' if home_page else heading+' | Adebanji Adelowo'
    before_title=f'<a class="breadcrumb" href="{root}projects.html">← Projects</a>' if nested else ''
    if home_page:
        before_title='<img class="home-avatar" src="./images/profile/adebanji_avatar.webp" alt="Cartoon avatar with glasses" width="320" height="320" decoding="async">'
        aliases={'selected-work':['research-projects-h'], 'research-themes':['areas-h','interests-h'], 'background':['industry','applied-projects-h','about-h','profile-h'], 'collaboration':['contact-h']}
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
        page=render(slug+'.html',heading,description,content,slug,slug=='index')
        if slug in MOVED:
            target=MOVED[slug]+'.html'
            page=page.replace(BASE+slug+'.html',BASE+target).replace('<meta charset="UTF-8">',f'<meta charset="UTF-8">\n<meta http-equiv="refresh" content="0; url=./{target}">',1)
        result[slug+'.html']=page
    for p in PROJECTS:
        name='projects/'+p['slug']+'.html'
        result[name]=render(name,p['title'],p['result'],case_study(p),'projects')
    urls=[BASE+('' if name=='index.html' else name) for name in result if name.removesuffix('.html') not in MOVED]
    result['sitemap.xml']='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{url}</loc></url>\n' for url in urls)+'</urlset>\n'
    result['roadmaps.html']=(ROOT/'templates/roadmaps.html').read_text().replace('{{target}}',ROADMAPS)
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
