#!/usr/bin/env python3
"""Gerador do blog (estático, sem banco de dados).

Uso, a partir da raiz do repositório:
    python3 tools/blog.py build        # regenera tudo a partir de blog/src/*.json
    python3 tools/blog.py check        # valida os arquivos-fonte sem escrever nada

Artigos com "date" no futuro ficam agendados: não entram no site até o dia chegar.
O workflow .github/workflows/publicar-blog.yml roda este script todo dia e publica.

Cada artigo é um JSON em blog/src/<slug>.json com os campos:
    slug, title, seo_title (<=60), description (<=155), date (AAAA-MM-DD), category,
    quick_answer (40 a 60 palavras), body_html (h2/h3/p/ul/ol/table/blockquote),
    faq [{q, a}], keywords [..], updated (opcional)

O script escreve: blog/<slug>.html, blog/index.html (+ pagina-N.html), blog/feed.xml,
sitemap.xml, o bloco "## Blog" do llms.txt e os 3 últimos artigos na home (index.html).
Cada artigo vira uma página própria, então a home e o índice não ficam mais pesados.

Versões em inglês e espanhol: blog/src/en/<slug>.json e blog/src/es/<slug>.json, com os mesmos
campos e mais "pt" (o slug do artigo original). Saem em blog/en/ e blog/es/, com hreflang e
seletor de idioma. Nas versões EN/ES só aparecem artigos traduzidos.
"""
import glob, html, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://alexandreleite-mkt.vercel.app/"
BLOG = BASE + "blog/"
PER_PAGE = 12
CATS = {"SEO e IA": "c-blue", "Marketing": "c-green", "CRM e automação": "c-navy", "Jornalismo": "c-red", "Carreira": "c-navy", "Comunicação interna": "c-teal"}
MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
          "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]}
CAT_T = {"SEO e IA": {"en": "SEO and AI", "es": "SEO e IA"}, "Marketing": {"en": "Marketing", "es": "Marketing"}, "CRM e automação": {"en": "CRM and automation", "es": "CRM y automatización"},
         "Jornalismo": {"en": "Journalism", "es": "Periodismo"}, "Carreira": {"en": "Career", "es": "Carrera"}, "Comunicação interna": {"en": "Internal communications", "es": "Comunicación interna"}}
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
e = lambda s: html.escape(s, quote=True)


def data_br(d, lg="pt"):
    y, m, dd = map(int, d.split("-"))
    if lg == "en":
        return f"{MONTHS['en'][m - 1]} {dd}, {y}"
    if lg == "es":
        return f"{dd} de {MONTHS['es'][m - 1]} de {y}"
    return f"{dd} de {MESES[m - 1]} de {y}"


U = {
    "pt": dict(html="pt-BR", og="pt_BR", dir="", up="../", home="../", css="blog.css", skip="Pular para o conteúdo", port="Portfólio", contact="Contato",
               min="min de leitura", upd=" · atualizado em ", quick="Resposta rápida", toc="Neste artigo", faq="Perguntas frequentes", faqid="perguntas-frequentes",
               more="Continue lendo", crumbs="Você está em", nav="Navegação", results="Ver resultados", pages="Páginas", page="página", blogname="Blog de Alexandre Leite",
               bio="Profissional de marketing digital e jornalista em Contagem (MG). Trabalha com SEO, mídia paga, CRM e conteúdo há mais de 5 anos e cobre as Eleições 2026 para a Rádio Itatiaia.",
               foot_t="Vamos conversar?", foot_p="Estou aberto a oportunidades em marketing e jornalismo, remotas ou na região de Belo Horizonte.",
               idx_title="Blog de Alexandre Leite | SEO, IA, marketing e jornalismo",
               idx_desc="Artigos de Alexandre Leite sobre SEO, buscas com IA (AEO/GEO), marketing de conteúdo, CRM, comunicação interna e jornalismo, escritos a partir da prática.",
               idx_h1="SEO, IA, marketing, comunicação e jornalismo",
               idx_p="Textos curtos e práticos sobre o que eu faço no dia a dia: conteúdo que ranqueia, páginas que a IA cita, mídia paga, CRM e apuração.",
               job="Profissional de Marketing Digital e Jornalista", lang="Idioma"),
    "en": dict(html="en", og="en_US", dir="en/", up="../../", home="../../index-en.html", css="../blog.css", skip="Skip to content", port="Portfolio", contact="Contact",
               min="min read", upd=" · updated ", quick="Quick answer", toc="In this article", faq="Frequently asked questions", faqid="frequently-asked-questions",
               more="Keep reading", crumbs="You are here", nav="Navigation", results="See results", pages="Pages", page="page", blogname="Alexandre Leite's blog",
               bio="Digital marketing professional and journalist based in Contagem, Brazil. Five-plus years in SEO, paid media, CRM and content, and covered the 2026 Brazilian elections for Rádio Itatiaia.",
               foot_t="Let's talk", foot_p="I'm open to marketing and content roles, remote or in the Belo Horizonte area.",
               idx_title="Alexandre Leite's blog | SEO, AI search, marketing",
               idx_desc="Practical articles by Alexandre Leite on SEO, AI search (AEO/GEO), content marketing, CRM, lifecycle and AI workflows, written from hands-on work.",
               idx_h1="SEO, AI search, content and CRM",
               idx_p="Short, practical pieces on what I do every day: content that ranks, pages AI tools cite, CRM, lifecycle and AI workflows with human review.",
               job="Digital Marketing Professional and Journalist", lang="Language"),
    "es": dict(html="es", og="es_ES", dir="es/", up="../../", home="../../index-es.html", css="../blog.css", skip="Ir al contenido", port="Portafolio", contact="Contacto",
               min="min de lectura", upd=" · actualizado el ", quick="Respuesta rápida", toc="En este artículo", faq="Preguntas frecuentes", faqid="preguntas-frecuentes",
               more="Sigue leyendo", crumbs="Estás en", nav="Navegación", results="Ver resultados", pages="Páginas", page="página", blogname="Blog de Alexandre Leite",
               bio="Profesional de marketing digital y periodista en Contagem, Brasil. Más de 5 años en SEO, medios pagados, CRM y contenido, y cubrió las elecciones de 2026 en Brasil para Rádio Itatiaia.",
               foot_t="¿Hablamos?", foot_p="Estoy abierto a oportunidades en marketing y contenido, remotas o en la región de Belo Horizonte.",
               idx_title="Blog de Alexandre Leite | SEO, IA y marketing",
               idx_desc="Artículos prácticos de Alexandre Leite sobre SEO, búsquedas con IA (AEO/GEO), marketing de contenidos, CRM, ciclo de vida y flujos con IA.",
               idx_h1="SEO, búsquedas con IA, contenido y CRM",
               idx_p="Textos cortos y prácticos sobre lo que hago cada día: contenido que posiciona, páginas que la IA cita, CRM, ciclo de vida y flujos con IA con revisión humana.",
               job="Profesional de Marketing Digital y Periodista", lang="Idioma"),
}
LANGS = ["pt", "en", "es"]
TRANS = {}  # slug pt -> {lg: slug}


def cat(p, lg):
    return p["category"] if lg == "pt" else CAT_T[p["category"]][lg]


def lang_nav(lg, kind, pt_slug=None):
    """Seletor PT/EN/ES. Em artigo, só mostra idiomas que existem."""
    out = []
    for l2 in LANGS:
        if kind == "post":
            s2 = TRANS.get(pt_slug, {}).get(l2)
            if not s2:
                continue
            href = U[lg]["up"] + "blog/" + U[l2]["dir"] + s2 + ".html"
        else:
            href = U[lg]["up"] + "blog/" + U[l2]["dir"]
        cur = ' aria-current="true"' if l2 == lg else ""
        out.append(f'<a href="{href}" hreflang="{U[l2]["html"]}" lang="{U[l2]["html"]}"{cur}>{l2.upper()}</a>')
    return f'<span class="lang-sw" aria-label="{U[lg]["lang"]}">' + "".join(out) + "</span>" if len(out) > 1 else ""


def alternates(kind, pt_slug=None):
    o = []
    for l2 in LANGS:
        if kind == "post":
            s2 = TRANS.get(pt_slug, {}).get(l2)
            if not s2:
                continue
            o.append((l2, f"{BLOG}{U[l2]['dir']}{s2}.html"))
        else:
            o.append((l2, f"{BLOG}{U[l2]['dir']}"))
    if len(o) < 2:
        return ""
    tags = "".join(f'\n    <link rel="alternate" hreflang="{U[l]["html"]}" href="{u}">' for l, u in o)
    return tags + f'\n    <link rel="alternate" hreflang="x-default" href="{o[0][1]}">'



def slugify(t):
    t = re.sub(r"<[^>]+>", "", t).lower()
    for a, b in zip("áàâãéêíóôõúüç", "aaaaeeiooouuc"):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def load(lg="pt"):
    posts = []
    sub = "" if lg == "pt" else lg
    for f in glob.glob(os.path.join(ROOT, "blog", "src", sub, "*.json")):
        p = json.load(open(f, encoding="utf-8"))
        p["lg"] = lg
        assert p["slug"] == os.path.basename(f)[:-5], f"slug diferente do nome do arquivo: {f}"
        words = len(re.sub(r"<[^>]+>", " ", p["body_html"]).split()) + len(p["quick_answer"].split())
        p["read_min"] = max(2, round(words / 200))
        p["words"] = words
        posts.append(p)
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


def check(posts):
    probs = []
    for p in posts:
        s = p["slug"]
        if len(p["seo_title"]) > 60: probs.append(f"{s}: seo_title com {len(p['seo_title'])} caracteres (máx. 60)")
        if len(p["description"]) > 155: probs.append(f"{s}: description com {len(p['description'])} caracteres (máx. 155)")
        n = len(p["quick_answer"].split())
        if not 35 <= n <= 65: probs.append(f"{s}: quick_answer com {n} palavras (ideal 40 a 60)")
        if p["category"] not in CATS: probs.append(f"{s}: categoria desconhecida: {p['category']}")
        if not 3 <= len(p["faq"]) <= 8: probs.append(f"{s}: FAQ deve ter de 3 a 8 perguntas")
        if "<h1" in p["body_html"]: probs.append(f"{s}: body_html não pode ter h1")
        if p["body_html"].count("<h2") < 3: probs.append(f"{s}: use pelo menos 3 subtítulos h2")
        if not 600 <= p["words"] <= 1800: probs.append(f"{s}: {p['words']} palavras (ideal 800 a 1.400)")
        if "—" in p["body_html"]: probs.append(f"{s}: evite travessão no corpo")
    return probs


HEAD = """<!DOCTYPE html>
<html lang="{html}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <meta name="description" content="{desc}">
    <meta name="author" content="Alexandre Leite">
    <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
    <meta name="theme-color" content="#004488">
    <link rel="canonical" href="{url}">{alts}{rss}
    <meta property="og:type" content="{ogtype}">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{desc}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{base}assets/profile.jpg">
    <meta property="og:locale" content="{og}">
    <meta property="og:site_name" content="Alexandre Leite">
    <meta name="twitter:card" content="summary">
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%23004488'/%3E%3Ctext x='32' y='43' font-family='Arial,sans-serif' font-size='30' font-weight='700' text-anchor='middle' fill='white'%3EAL%3C/text%3E%3C/svg%3E">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="{css}">
    <script type="application/ld+json">{ld}</script>
</head>
<body>
    <a href="#main" class="skip-link">{skip}</a>
    <header class="navbar">
        <div class="wrap nav-row">
            <a href="{home}" class="brand">Alexandre Leite</a>
            <nav aria-label="{navl}">
                <a href="{home}">{port}</a>
                <a href="./"{cur}>Blog</a>
                <a href="{home}#contato" class="nav-cta">{contact}</a>{lsw}
            </nav>
        </div>
    </header>
"""

FOOT = """
    <footer class="foot">
        <div class="wrap">
            <p class="foot-title">{foot_t}</p>
            <p>{foot_p}</p>
            <p class="foot-links"><a href="{home}#contato">{contact}</a><a href="https://www.linkedin.com/in/alexandreleitemkt/" target="_blank" rel="noopener">LinkedIn</a><a href="{home}">{port}</a>{rssl}</p>
            <p class="foot-copy">&copy; {year} Alexandre Leite · Contagem, MG</p>
        </div>
    </footer>
</body>
</html>
"""

PERSON = {"@type": "Person", "@id": BASE + "#person", "name": "Alexandre Leite", "url": BASE, "image": BASE + "assets/profile.jpg",
          "jobTitle": "Profissional de Marketing Digital e Jornalista",
          "sameAs": ["https://www.linkedin.com/in/alexandreleitemkt/", "https://www.instagram.com/alexandreleite_mkt/", "https://www.itatiaia.com.br/autor/alexandre-leite/"]}


def head(lg, **k):
    u = U[lg]
    rss = f'\n    <link rel="alternate" type="application/rss+xml" title="Blog de Alexandre Leite" href="{BLOG}feed.xml">' if lg == "pt" else ""
    return HEAD.format(html=u["html"], og=u["og"], css=u["css"], skip=u["skip"], home=u["home"], navl=u["nav"], port=u["port"], contact=u["contact"], rss=rss, **k)


def foot(lg):
    u = U[lg]
    return FOOT.format(year=datetime.date.today().year, foot_t=u["foot_t"], foot_p=u["foot_p"], home=u["home"], contact=u["contact"], port=u["port"],
                       rssl='<a href="feed.xml">RSS</a>' if lg == "pt" else "")


def fix_links(body, lg):
    """Nas traduções, aponta links internos para a versão no mesmo idioma ou tira o link."""
    if lg == "pt":
        return body
    def rep(m):
        s2 = TRANS.get(m.group(2), {}).get(lg)
        return f'<a{m.group(1)}href="{s2}.html"' if s2 else "<a data-unlink"
    body = re.sub(r'<a([^>]*?)href="([a-z0-9-]+)\.html"', rep, body)
    body = re.sub(r'<a data-unlink[^>]*>(.*?)</a>', r"\1", body, flags=re.S)
    return body.replace('href="../#', f'href="{U[lg]["home"]}#').replace('href="../"', f'href="{U[lg]["home"]}"')


def card(p, prefix=""):
    lg = p["lg"]
    return (f'<a class="card" href="{prefix}{p["slug"]}.html"><span class="card-top {CATS[p["category"]]}">{e(cat(p, lg))}</span>'
            f'<span class="card-body"><strong>{e(p["title"])}</strong><span>{e(p["description"])}</span>'
            f'<small><time datetime="{p["date"]}">{data_br(p["date"], lg)}</time> · {p["read_min"]} {U[lg]["min"]}</small></span></a>')


def add_ids(body):
    toc = []

    def rep(m):
        text = re.sub(r"<[^>]+>", "", m.group(2))
        hid = slugify(text)[:60]
        toc.append((hid, text))
        return f'<h2 id="{hid}"{m.group(1)}>{m.group(2)}</h2>'

    return re.sub(r"<h2([^>]*)>(.*?)</h2>", rep, body, flags=re.S), toc


def post_page(p, older):
    lg = p["lg"]; u = U[lg]; pt_slug = p.get("pt", p["slug"])
    url = f"{BLOG}{u['dir']}{p['slug']}.html"
    blog_url = BLOG + u["dir"]
    body, toc = add_ids(fix_links(p["body_html"], lg))
    body = re.sub(r"<table", '<div class="table-wrap"><table', body).replace("</table>", "</table></div>")
    mod = p.get("updated", p["date"])
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BlogPosting", "@id": url + "#article", "headline": p["title"], "description": p["description"], "url": url,
         "mainEntityOfPage": url, "datePublished": p["date"], "dateModified": mod, "inLanguage": u["html"], "wordCount": p["words"],
         "articleSection": cat(p, lg), "keywords": ", ".join(p.get("keywords", [])), "image": BASE + "assets/profile.jpg",
         "author": {"@id": BASE + "#person"}, "publisher": {"@id": BASE + "#person"},
         "isPartOf": {"@type": "Blog", "@id": blog_url + "#blog", "name": u["blogname"], "url": blog_url}},
        dict(PERSON, jobTitle=u["job"]),
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": u["port"], "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": blog_url},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]},
        {"@type": "FAQPage", "@id": url + "#faq", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", f["a"])}} for f in p["faq"]]}]}
    o = [head(lg, title=e(p["seo_title"] + " | Alexandre Leite" if len(p["seo_title"]) <= 42 else p["seo_title"]), desc=e(p["description"]), url=url,
              base=BASE, ogtype="article", ld=json.dumps(ld, ensure_ascii=False), cur="", alts=alternates("post", pt_slug), lsw=lang_nav(lg, "post", pt_slug))]
    o.append(f'''    <main id="main">
        <article class="wrap post">
            <nav class="crumbs" aria-label="{u["crumbs"]}"><a href="{u["home"]}">{u["port"]}</a> › <a href="./">Blog</a> › <span>{e(cat(p, lg))}</span></nav>
            <span class="tag {CATS[p["category"]]}">{e(cat(p, lg))}</span>
            <h1>{e(p["title"])}</h1>
            <div class="byline">
                <img src="{u["up"]}assets/profile.jpg" alt="Alexandre Leite" width="44" height="44">
                <p><a href="{u["home"]}" rel="author">Alexandre Leite</a><span><time datetime="{p["date"]}">{data_br(p["date"], lg)}</time> · {p["read_min"]} {u["min"]}{u["upd"] + data_br(mod, lg) if mod != p["date"] else ""}</span></p>
            </div>
            <aside class="quick" aria-label="{u["quick"]}">
                <strong>{u["quick"]}</strong>
                <p>{p["quick_answer"]}</p>
            </aside>
            <nav class="toc" aria-label="{u["toc"]}">
                <strong>{u["toc"]}</strong>
                <ol>''')
    for hid, text in toc:
        o.append(f'                    <li><a href="#{hid}">{e(text)}</a></li>')
    o.append(f'                    <li><a href="#{u["faqid"]}">{u["faq"]}</a></li>\n                </ol>\n            </nav>\n            <div class="prose">')
    o.append(body)
    o.append(f'                <h2 id="{u["faqid"]}">{u["faq"]}</h2>')
    for f in p["faq"]:
        o.append(f'                <h3>{e(f["q"])}</h3>\n                <p>{f["a"]}</p>')
    o.append(f'''            </div>
            <aside class="author">
                <img src="{u["up"]}assets/profile.jpg" alt="Alexandre Leite" width="72" height="72" loading="lazy">
                <div>
                    <strong>Alexandre Leite</strong>
                    <p>{u["bio"]}</p>
                    <p class="author-links"><a href="{u["home"]}#resultados">{u["results"]}</a><a href="https://www.linkedin.com/in/alexandreleitemkt/" target="_blank" rel="noopener">LinkedIn</a><a href="{u["home"]}#contato">{u["contact"]}</a></p>
                </div>
            </aside>
        </article>''')
    if older:
        o.append(f'        <section class="wrap more">\n            <h2>{u["more"]}</h2>\n            <div class="grid">')
        o += ["                " + card(q) for q in older]
        o.append("            </div>\n        </section>")
    o.append("    </main>" + foot(lg))
    return "\n".join(o)


def index_page(posts, page, pages, lg="pt"):
    u = U[lg]; blog_url = BLOG + u["dir"]
    name = "index.html" if page == 1 else f"pagina-{page}.html"
    url = blog_url if page == 1 else blog_url + name
    title = u["idx_title"] + (f" ({u['page']} {page})" if page > 1 else "")
    desc = u["idx_desc"]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Blog", "@id": blog_url + "#blog", "name": u["blogname"], "url": blog_url, "description": desc, "inLanguage": u["html"],
         "author": {"@id": BASE + "#person"},
         "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f"{blog_url}{p['slug']}.html", "datePublished": p["date"]} for p in posts]},
        dict(PERSON, jobTitle=u["job"]),
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": u["port"], "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": blog_url}]}]}
    o = [head(lg, title=e(title), desc=e(desc), url=url, base=BASE, ogtype="website", ld=json.dumps(ld, ensure_ascii=False), cur=' aria-current="page"',
              alts=alternates("index") if page == 1 else "", lsw=lang_nav(lg, "index"))]
    o.append(f'''    <main id="main">
        <section class="wrap blog-head">
            <p class="eyebrow">Blog</p>
            <h1>{u["idx_h1"]}</h1>
            <p>{u["idx_p"]}</p>
        </section>
        <section class="wrap">
            <div class="grid">''')
    o += ["                " + card(p) for p in posts]
    o.append("            </div>")
    if pages > 1:
        o.append(f'            <nav class="pager" aria-label="{u["pages"]}">')
        for n in range(1, pages + 1):
            href = "./" if n == 1 else f"pagina-{n}.html"
            o.append(f'                <a href="{href}"{" aria-current=\"page\"" if n == page else ""}>{n}</a>')
        o.append("            </nav>")
    o.append("        </section>\n    </main>" + foot(lg))
    return name, "\n".join(o)


def write(rel, content):
    path = os.path.join(ROOT, rel)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != content:
        open(path, "w", encoding="utf-8").write(content)
        print("escrito:", rel)


def build_lang(posts, lg):
    d = "blog/" + U[lg]["dir"]
    os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    for i, p in enumerate(posts):
        same = [q for q in posts[i + 1:] if q["category"] == p["category"]]
        rest = [q for q in posts[i + 1:] if q["category"] != p["category"]]
        rel = (same + rest)[:3]
        rel += list(reversed(posts[:i]))[:3 - len(rel)]
        write(f"{d}{p['slug']}.html", post_page(p, rel))
    pages = max(1, -(-len(posts) // PER_PAGE))
    for n in range(1, pages + 1):
        name, content = index_page(posts[(n - 1) * PER_PAGE:n * PER_PAGE], n, pages, lg)
        write(d + name, content)


def build(posts, extra=None):
    extra = extra or {}
    for lg, tp in extra.items():
        build_lang(tp, lg)
    for i, p in enumerate(posts):
        same = [q for q in posts[i + 1:] if q["category"] == p["category"]]
        rest = [q for q in posts[i + 1:] if q["category"] != p["category"]]
        rel = (same + rest)[:3]
        rel += list(reversed(posts[:i]))[:3 - len(rel)]  # os mais antigos completam com os vizinhos mais novos (estável)
        write(f"blog/{p['slug']}.html", post_page(p, rel))
    pages = max(1, -(-len(posts) // PER_PAGE))
    for n in range(1, pages + 1):
        name, content = index_page(posts[(n - 1) * PER_PAGE:n * PER_PAGE], n, pages)
        write("blog/" + name, content)
    # RSS
    items = "".join(f"<item><title>{e(p['title'])}</title><link>{BLOG}{p['slug']}.html</link><guid>{BLOG}{p['slug']}.html</guid>"
                    f"<pubDate>{datetime.datetime.strptime(p['date'], '%Y-%m-%d').strftime('%a, %d %b %Y 12:00:00 -0300')}</pubDate>"
                    f"<description>{e(p['description'])}</description></item>\n" for p in posts[:30])
    write("blog/feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Blog de Alexandre Leite</title><link>{BLOG}</link>'
                           f"<description>SEO, buscas com IA, marketing, comunicação interna e jornalismo.</description><language>pt-BR</language>\n{items}</channel></rss>\n")
    # sitemap (mantém a data das páginas do portfólio que já estavam lá)
    sm_path = os.path.join(ROOT, "sitemap.xml")
    old = open(sm_path, encoding="utf-8").read() if os.path.exists(sm_path) else ""
    home = re.findall(r"  <url>\n    <loc>" + re.escape(BASE) + r"(?:index-e[ns]\.html)?</loc>.*?</url>\n", old, flags=re.S)
    urls = "".join(home) + f"  <url>\n    <loc>{BLOG}</loc>\n    <lastmod>{posts[0]['date'] if posts else datetime.date.today()}</lastmod>\n  </url>\n"
    urls += "".join(f"  <url>\n    <loc>{BLOG}{p['slug']}.html</loc>\n    <lastmod>{p.get('updated', p['date'])}</lastmod>\n  </url>\n" for p in posts)
    for lg, tp in extra.items():
        if tp:
            urls += f"  <url>\n    <loc>{BLOG}{U[lg]['dir']}</loc>\n    <lastmod>{tp[0]['date']}</lastmod>\n  </url>\n"
            urls += "".join(f"  <url>\n    <loc>{BLOG}{U[lg]['dir']}{p['slug']}.html</loc>\n    <lastmod>{p.get('updated', p['date'])}</lastmod>\n  </url>\n" for p in tp)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n")
    # llms.txt
    ll_path = os.path.join(ROOT, "llms.txt")
    ll = open(ll_path, encoding="utf-8").read().split("\n## Blog\n")[0].rstrip("\n")
    ll += f"\n\n## Blog\n- [Todos os artigos]({BLOG})\n" + "".join(f"- [{p['title']}]({BLOG}{p['slug']}.html): {p['description']}\n" for p in posts[:50])
    if extra.get("en"):
        ll += f"- [Blog in English]({BLOG}en/)\n" + "".join(f"- [{p['title']}]({BLOG}en/{p['slug']}.html): {p['description']}\n" for p in extra["en"][:50])
    if extra.get("es"):
        ll += f"- [Blog en español]({BLOG}es/)\n" + "".join(f"- [{p['title']}]({BLOG}es/{p['slug']}.html): {p['description']}\n" for p in extra["es"][:50])
    write("llms.txt", ll)
    # últimos 3 na home
    hp = os.path.join(ROOT, "index.html")
    h = open(hp, encoding="utf-8").read()
    cards = "\n".join(
        f'                    <a class="tile" href="blog/{p["slug"]}.html"><span class="tile-top tile-blue"><span>{e(p["category"])}</span></span>'
        f'<span class="tile-body"><strong>{e(p["title"])}</strong><small>{data_br(p["date"])} · {p["read_min"]} min de leitura</small><em>Ler artigo →</em></span></a>'
        for p in posts[:3])
    h2 = re.sub(r"<!--blog:start-->.*?<!--blog:end-->", lambda m: f"<!--blog:start-->\n{cards}\n<!--blog:end-->", h, flags=re.S)
    assert "<!--blog:start-->" in h2, "marcador do blog não encontrado em index.html"
    write("index.html", h2)


def hoje_brasil():
    """Data de hoje no horário de Brasília (artigos com data futura ficam agendados)."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat()
    except Exception:
        return (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).date().isoformat()


if __name__ == "__main__":
    todos = load()
    tr = {lg: load(lg) for lg in ("en", "es")}
    for lg, tp in tr.items():
        for p in tp:
            assert p.get("pt") in {q["slug"] for q in todos}, f"{lg}/{p['slug']}: campo pt aponta para artigo inexistente"
    probs = check(todos) + [f"{lg}/{x}" for lg, tp in tr.items() for x in check(tp)]
    for x in probs:
        print("ATENÇÃO:", x)
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        sys.exit(1 if probs else 0)
    hoje = hoje_brasil()
    posts = [p for p in todos if p["date"] <= hoje]
    agendados = [p for p in todos if p["date"] > hoje]
    live = {p["slug"] for p in posts}
    extra = {lg: [p for p in tp if p["date"] <= hoje and p["pt"] in live] for lg, tp in tr.items()}
    for p in posts:
        TRANS[p["slug"]] = {"pt": p["slug"]}
    for lg, tp in extra.items():
        for p in tp:
            TRANS[p["pt"]][lg] = p["slug"]
    build(posts, extra)
    print(f"traduções: {len(extra['en'])} em inglês, {len(extra['es'])} em espanhol.")
    print(f"{len(posts)} artigo(s) no blog.")
    for p in sorted(agendados, key=lambda p: p["date"]):
        print(f"agendado: {p['date']} · {p['slug']}")
