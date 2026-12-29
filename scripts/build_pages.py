"""Generate the HTML pages from the Turtle files. Run from anywhere:

    python scripts/build_pages.py

Every <ontology>/<ontology>.ttl and <ontology>/v*/<ontology>.ttl gets an index.html
beside it, and the list of ontologies in the root index.html is rebuilt.
"""
import re
import sys
from html import escape
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import DC, DCTERMS, OWL, RDF, RDFS, SH, SKOS

ROOT = Path(__file__).resolve().parent.parent

CSS = """
:root{color-scheme:light dark;--bg:#fff;--fg:#1d2228;--muted:#5c6670;--line:#dfe3e8;--soft:#f5f7f9;--link:#0b5cad}
@media(prefers-color-scheme:dark){:root{--bg:#15181c;--fg:#e6e9ec;--muted:#9aa5b1;--line:#30363d;--soft:#1d2126;--link:#7ab7ff}}
*{box-sizing:border-box}html{scroll-padding-top:1rem}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,sans-serif}
main{max-width:56rem;margin:0 auto;padding:2.5rem 1.25rem 5rem}
h1{font-size:2.1rem;line-height:1.2;margin:0 0 .5rem}h2{margin:3rem 0 1rem;padding-bottom:.3rem;border-bottom:1px solid var(--line)}
h3{margin:0 0 .25rem;font-size:1.1rem}a{color:var(--link)}p{margin:.4rem 0}
.lead{font-size:1.1rem;color:var(--muted)}.muted{color:var(--muted)}
code,pre{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.88em}code{overflow-wrap:anywhere}
pre{background:var(--soft);border:1px solid var(--line);border-radius:6px;padding:1rem;overflow-x:auto}
dl{display:grid;grid-template-columns:max-content 1fr;gap:.3rem 1.25rem;margin:1.25rem 0}dt{color:var(--muted)}dd{margin:0;min-width:0}
.term{padding:1.1rem 0;border-top:1px solid var(--line)}.term:target,tr:target{background:var(--soft);outline:2px solid var(--link);outline-offset:4px}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;margin:.75rem 0;font-size:.94rem}
th,td{text-align:left;vertical-align:top;padding:.45rem .75rem .45rem 0;border-top:1px solid var(--line)}th{color:var(--muted);font-weight:500;border-top:0}
ul.tree,ul.tree ul{list-style:none;padding-left:1.25rem;border-left:1px solid var(--line)}ul.tree{padding-left:0;border:0}ul.tree li{margin:.35rem 0}
nav{margin-bottom:1rem}nav a{margin-right:1rem}h2+.term{border-top:0;padding-top:0}
"""


def page(title, body, head=""):
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{escape(title)}</title>\n'
            f"{head}<style>{CSS}</style>\n</head>\n<body>\n<main>\n{body}\n</main>\n</body>\n</html>\n")


class Doc:
    def __init__(self, ttl):
        self.g = Graph().parse(ttl, format="turtle")
        self.ont = next(self.g.subjects(RDF.type, OWL.Ontology))
        self.ns = str(self.g.value(self.ont, URIRef("http://purl.org/vocab/vann/preferredNamespaceUri")))
        self.prefix = str(self.g.value(self.ont, URIRef("http://purl.org/vocab/vann/preferredNamespacePrefix")))
        self.title = self.text(self.ont, DCTERMS.title)
        self.description = self.text(self.ont, DCTERMS.description)
        self.version = self.text(self.ont, OWL.versionInfo)

    def text(self, s, p, lang="en"):
        vals = list(self.g.objects(s, p))
        hit = [v for v in vals if getattr(v, "language", None) == lang] or [v for v in vals if not getattr(v, "language", None)]
        return str(hit[0]) if hit else ""

    def own(self, *kinds):
        found = {s for k in kinds for s in self.g.subjects(RDF.type, k) if str(s).startswith(self.ns)}
        return sorted(found, key=lambda s: self.local(s).lower())

    def local(self, iri):
        return str(iri)[len(self.ns):]

    def link(self, iri):
        if str(iri).startswith(self.ns):
            return f'<a href="#{self.local(iri)}"><code>{self.prefix}:{self.local(iri)}</code></a>'
        try:
            short = self.g.namespace_manager.curie(iri, generate=False)
        except (KeyError, ValueError):
            short = str(iri)
        return f'<a href="{escape(str(iri))}"><code>{escape(short)}</code></a>'

    def name(self, s):
        return escape(self.text(s, RDFS.label) or self.text(s, SKOS.prefLabel) or self.local(s))

    def licence(self):
        url = str(self.g.value(self.ont, DCTERMS.license))
        m = re.search(r"creativecommons.org/licenses/([a-z-]+)/([\d.]+)", url)
        label = f"CC {m[1].upper()} {m[2]}" if m else "CC0 1.0" if "publicdomain/zero" in url else url
        return f'<a href="{escape(url)}">{escape(label)}</a>'

    def value(self, f):
        g, allowed = self.g, self.g.value(f, SH["in"])
        if allowed is not None:
            return "One of: " + ", ".join(escape(str(v)) for v in g.items(allowed))
        if (cls := g.value(f, SH["class"])) is not None:
            return self.link(cls)
        if (dt := g.value(f, SH.datatype)) is not None:
            return "Text with a language" if dt == RDF.langString else self.link(dt)
        return "An address (IRI)"

    def how_many(self, f):
        low, high = (self.g.value(f, p) for p in (SH.minCount, SH.maxCount))
        low, high = int(low or 0), int(high) if high is not None else None
        out = str(low) if low == high else f"{low} to {high}" if high is not None else f"{low} or more"
        return out + (", one per language" if self.g.value(f, SH.uniqueLang) else "")

    def field_note(self, f):
        note = self.text(f, SH.description) or self.text(self.g.value(f, SH.path), RDFS.comment)
        least = self.g.value(f, SH.minInclusive)
        return escape(note) + (f" Minimum {least}." if least is not None else "")

    def tree(self, parent=None):
        g = self.g
        level = [c for c in g.subjects(SKOS.inScheme, None) if g.value(c, SKOS.broader) == parent]
        if not level:
            return ""
        items = "".join(
            f'<li><a href="#{self.local(c)}">{escape(self.text(c, SKOS.prefLabel))}</a> '
            f'<span class="muted">{escape(self.text(c, SKOS.prefLabel, "ja-Latn") or self.text(c, SKOS.prefLabel, "ja-latn"))} '
            f'<span lang="ja">{escape(self.text(c, SKOS.prefLabel, "ja"))}</span></span>{self.tree(c)}</li>'
            for c in sorted(level, key=lambda c: self.text(c, SKOS.prefLabel)))
        css = ' class="tree"' if parent is None else ""
        return f"<ul{css}>{items}</ul>"

    def html(self, name, archived):
        g, up = self.g, "../" if archived else ""
        classes = self.own(RDFS.Class, OWL.Class)
        props = self.own(RDF.Property, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty)
        fields = self.own(SH.PropertyShape)
        schemes = [s for s in self.own(SKOS.ConceptScheme)]
        others = sorted({s for s in g.subjects() if str(s).startswith(self.ns)} - {*classes, *props, *fields, *schemes, self.ont})
        viri, tree = g.value(self.ont, OWL.versionIRI), self.tree()
        sections = [("categories", tree), ("classes", classes), ("properties", props), ("fields", fields), ("other", others)]
        b = [f'<nav><a href="{up}../">All ontologies</a>' + (f'<a href="../">Latest version</a>' if archived else "") + "</nav>",
             f"<h1>{escape(self.title)}</h1><p class=\"lead\">{escape(self.description)}</p>", "<dl>"]
        rows = [("Address", f"<code>{escape(str(self.ont))}</code>"),
                ("Version", f'<a href="{escape(str(viri))}">{escape(self.version)}</a>'),
                ("Author", escape(", ".join(map(str, g.objects(self.ont, DC.creator))))),
                ("Created", escape(self.text(self.ont, DCTERMS.created))),
                ("Licence", self.licence()),
                ("Download", f'<a href="{name}.ttl">Turtle ({name}.ttl)</a>'),
                ("Prefix", f"<code>@prefix {self.prefix}: &lt;{escape(self.ns)}&gt; .</code>")]
        b += [f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows] + ["</dl>",
              "<nav>" + "".join(f'<a href="#{i}">{i.capitalize()}</a>' for i, found in sections if found) + "</nav>"]
        if tree:
            b += ['<h2 id="categories">Categories</h2>']
            b += [f'<p id="{self.local(s)}">{escape(self.text(s, SKOS.prefLabel))} <code>{self.prefix}:{self.local(s)}</code></p>' for s in schemes]
            b += [tree]
        if classes:
            b += ['<h2 id="classes">Classes</h2>']
        for c in classes:
            parents = [self.link(p) for p in sorted(g.objects(c, RDFS.subClassOf)) if isinstance(p, URIRef)]
            own = sorted(g.objects(c, SH.property), key=lambda f: self.text(f, SH.name))
            b += [f'<section class="term" id="{self.local(c)}"><h3>{self.name(c)}</h3><p><code>{self.prefix}:{self.local(c)}</code></p>',
                  f"<p>{escape(self.text(c, RDFS.comment))}</p>"]
            if parents:
                b += [f'<p class="muted">A kind of {", ".join(parents)}. {"Fields of its parents apply too." if fields else ""}</p>']
            if own:
                b += ['<div class="scroll"><table><tr><th>Field</th><th>Value</th><th>How many</th></tr>']
                b += [f'<tr><td><a href="#{self.local(f)}">{escape(self.text(f, SH.name))}</a></td><td>{self.value(f)}</td><td>{self.how_many(f)}</td></tr>' for f in own]
                b += ["</table></div>"]
            b += ["</section>"]
        if props:
            b += ['<h2 id="properties">Properties</h2>']
        b += [f'<section class="term" id="{self.local(p)}"><h3>{self.name(p)}</h3><p><code>{self.prefix}:{self.local(p)}</code></p><p>{escape(self.text(p, RDFS.comment))}</p></section>' for p in props]
        if fields:
            b += ['<h2 id="fields">Fields</h2><p>The rules (SHACL property shapes) that say which values each class accepts.</p>',
                  '<div class="scroll"><table><tr><th>Field</th><th>Property</th><th>Value</th><th>How many</th><th>Notes</th></tr>']
            b += [f'<tr id="{self.local(f)}"><td>{escape(self.text(f, SH.name))}<br><code class="muted">{self.local(f)}</code></td><td>{self.link(g.value(f, SH.path))}</td><td>{self.value(f)}</td><td>{self.how_many(f)}</td><td>{self.field_note(f)}</td></tr>' for f in fields]
            b += ["</table></div>"]
        if others:
            b += ['<h2 id="other">Other terms</h2>']
            b += [f'<section class="term" id="{self.local(o)}"><h3>{self.name(o)}</h3><p><code>{self.prefix}:{self.local(o)}</code></p>'
                  f'<p>{escape(self.text(o, RDFS.comment) or self.text(o, SKOS.definition))}</p></section>' for o in others]
        out = page(f"{self.title} {self.version}", "\n".join(b),
                   f'<link rel="alternate" type="text/turtle" href="{name}.ttl">\n<meta name="description" content="{escape(self.description)}">\n')
        ids = re.findall(r'\bid="([^"]+)"', out)
        missing = {str(s) for s in g.subjects() if str(s).startswith(self.ns) and self.local(s) not in ids}
        if missing or len(ids) != len(set(ids)):
            sys.exit(f"Stopped: terms without an anchor {sorted(missing)}, or repeated anchors")
        return out


items = []
for ttl in sorted(ROOT.glob("*/*.ttl")):
    name = ttl.parent.name
    if ttl.stem != name:
        continue
    for t in [ttl, *sorted(ttl.parent.glob(f"v*/{name}.ttl"))]:
        doc = Doc(t)
        (t.parent / "index.html").write_text(doc.html(name, archived=t != ttl), encoding="utf-8")
        print("wrote", (t.parent / "index.html").relative_to(ROOT))
    latest = Doc(ttl)
    items.append(f'<section class="term"><h3><a href="{name}/">{escape(latest.title)}</a></h3><p>{escape(latest.description)}</p>'
                 f'<p class="muted">Version {escape(latest.version)} · <a href="{name}/{name}.ttl">Turtle</a></p></section>')
(ROOT / "index.html").write_text(page("Ontologies by André Santos",
    '<h1>Ontologies</h1><p class="lead">Ontologies published by André Santos.</p>' + "".join(items)
    + '<p><a href="https://github.com/andrefs/ontologies">Source on GitHub</a></p>'), encoding="utf-8")
print("wrote index.html")
