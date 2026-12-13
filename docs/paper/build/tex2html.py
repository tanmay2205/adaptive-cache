"""Convert docs/paper/manuscript.tex (the subset it uses) + references.bib to HTML for PDF printing.
Usage: python tex2html.py manuscript.tex references.bib authors.json out.html
"""
import json, re, sys, html

TWOCOL = "--twocol" in sys.argv
sys.argv = [a for a in sys.argv if a != "--twocol"]
tex_path, bib_path, auth_path, out_path = sys.argv[1:5]
tex = open(tex_path, encoding="utf-8").read()
bib = open(bib_path, encoding="utf-8").read()
authors = json.load(open(auth_path, encoding="utf-8"))

# ---------- bib ----------
entries = {}
for m in re.finditer(r"@(\w+)\{(\w+),(.*?)\n\}", bib, re.S):
    typ, key, body = m.groups()
    f = {}
    for fm in re.finditer(r"(\w+)\s*=\s*\{(.*?)\}\s*,?\s*(?=\n\s*\w+\s*=|\n?$)", body, re.S):
        f[fm.group(1).lower()] = fm.group(2).strip()
    # simpler robust field parse
    for fm in re.finditer(r"(\w+)\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", body):
        f[fm.group(1).lower()] = fm.group(2).strip()
    entries[key] = (typ, f)

def detex(s):
    s = s.replace("{\\i}", "ı").replace('{\\"u}', "ü").replace("\\&", "&")
    s = re.sub(r"[{}]", "", s)
    return s

def short_name(n):
    n = detex(n).strip()
    parts = n.split()
    if len(parts) == 1:
        return parts[0]
    last = parts[-1]
    inits = "".join(p[0] for p in re.split(r"[\s.]+", " ".join(parts[:-1])) if p)
    return f"{last} {inits}"

def fmt_ref(key):
    typ, f = entries[key]
    au = ", ".join(short_name(a) for a in f.get("author", "").split(" and "))
    t = detex(f.get("title", ""))
    y = f.get("year", "")
    out = f"{html.escape(au)} ({y}) {html.escape(t)}. "
    if typ == "article":
        out += f"{html.escape(f.get('journal',''))} {f.get('volume','')}"
        if f.get("number"): out += f"({f['number']})"
        if f.get("pages"): out += f":{f['pages'].replace('--','–')}"
        out += ". "
    elif typ == "inproceedings":
        out += f"In: {html.escape(detex(f.get('booktitle','')))}"
        if f.get("pages"): out += f", pp {f['pages'].replace('--','–')}"
        out += ". "
    elif typ == "techreport":
        out += f"Technical report {html.escape(f.get('number',''))}, {html.escape(f.get('institution',''))}. "
    elif typ == "misc":
        out += f"{html.escape(f.get('note',''))}. "
    if f.get("doi"):
        d = f["doi"]; out += f'<a href="https://doi.org/{d}">https://doi.org/{d}</a>'
    elif f.get("url"):
        out += f'<a href="{f["url"]}">{f["url"]}</a>'
    return out

# ---------- tex ----------
body = tex.split("\\begin{document}", 1)[1].split("\\end{document}", 1)[0]
body = re.sub(r"(?<!\\)%.*", "", body)          # comments

def grab(cmd, s):
    m = re.search(r"\\" + cmd + r"(?:\[[^\]]*\])?\{", s)
    i = m.end(); depth = 1; j = i
    while depth:
        if s[j] == "{": depth += 1
        elif s[j] == "}": depth -= 1
        j += 1
    return s[i:j-1]

title = grab("title", body)
abstract = grab("abstract", body)
keywords = grab("keywords", body)
main = body.split("\\maketitle", 1)[1]

# section numbering and labels
labels = {}; sec = 0; sub = 0; tab = 0; fig = 0
def number_pass(s):
    global sec, sub, tab, fig
    for m in re.finditer(r"\\(section|subsection)\{.*?\}\\label\{(.*?)\}|\\begin\{(table\*?|figure\*?)\}|\\label\{((?:tab|fig):.*?)\}", s):
        if m.group(1) == "section": sec += 1; sub = 0; labels[m.group(2)] = str(sec)
        elif m.group(1) == "subsection": sub += 1; labels[m.group(2)] = f"{sec}.{sub}"
        elif m.group(3):
            if m.group(3).startswith("table"): tab += 1
            else: fig += 1
        elif m.group(4):
            labels[m.group(4)] = str(tab if m.group(4).startswith("tab") else fig)
number_pass(main)

cite_order = []
def cite(m):
    nums = []
    for k in m.group(1).split(","):
        k = k.strip()
        if k not in cite_order: cite_order.append(k)
        nums.append(cite_order.index(k) + 1)
    return "[" + ", ".join(map(str, nums)) + "]"

def inline(s):
    s = s.replace("\\\\", "<br>")
    s = re.sub(r"\\cite\{(.*?)\}", cite, s)
    s = re.sub(r"\\ref\{(.*?)\}", lambda m: labels.get(m.group(1), "??"), s)
    s = re.sub(r"\\textbf\{(.*?)\}", r"<b>\1</b>", s)
    s = re.sub(r"\\emph\{(.*?)\}", r"<i>\1</i>", s)
    s = re.sub(r"\$2\^\{-6\}\$", "2<sup>−6</sup>", s)
    s = s.replace("\\%", "%").replace("~", "&nbsp;").replace("``", "“").replace("''", "”")
    s = s.replace("---", "—").replace("--", "–").replace("\\ ", " ").replace("\\&", "&amp;")
    s = re.sub(r"\\label\{.*?\}", "", s)
    return s

FIG_SVG = open(sys.argv[5], encoding="utf-8").read() if len(sys.argv) > 5 else ""

def table_html(block):
    cap = inline(grab("caption", block))
    rows = re.search(r"\\toprule(.*?)\\botrule", block, re.S).group(1)
    rows = rows.replace("\\midrule", "\\\\MID")
    out = ['<table>']
    head = True
    for r in rows.split("\\\\"):
        r = r.strip()
        if not r: continue
        if r.startswith("MID"): head = False; r = r[3:].strip()
        if not r: continue
        cells = [inline(c.strip()) for c in r.split("&")]
        tag = "th" if head else "td"
        out.append("<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>")
    out.append("</table>")
    n = labels.get(re.search(r"\\label\{(tab:.*?)\}", block).group(1))
    return f'<div class="tbl"><p class="cap"><b>Table {n}</b> {cap}</p>{"".join(out)}</div>'

def figure_html(block):
    cap = inline(grab("caption", block))
    n = labels.get(re.search(r"\\label\{(fig:.*?)\}", block).group(1))
    return f'<div class="fig">{FIG_SVG}<p class="cap"><b>Fig. {n}</b> {cap}</p></div>'

def list_html(block, tag):
    items = re.split(r"\\item\s*", block)[1:]
    return f"<{tag}>" + "".join(f"<li>{inline(i.strip())}</li>" for i in items) + f"</{tag}>"

# tokenise main into blocks
out = []
main = main.replace("\\backmatter", "")
pos = 0
pat = re.compile(r"\\begin\{(table\*?|figure\*?|enumerate|itemize)\}(.*?)\\end\{\1\}"
                 r"|\\section\*?\{(.*?)\}(?:\\label\{(.*?)\})?"
                 r"|\\subsection\{(.*?)\}(?:\\label\{(.*?)\})?"
                 r"|\\bmhead\{(.*?)\}"
                 r"|\\bibliography\{.*?\}", re.S)
def paras(text):
    for p in re.split(r"\n\s*\n", text):
        p = " ".join(p.split())
        if p: out.append(f"<p>{inline(p)}</p>")
cur=['0']; subno=[0,'']
for m in pat.finditer(main):
    paras(main[pos:m.start()]); pos = m.end()
    if m.group(1):
        env = m.group(1)
        if env.startswith("table"): out.append(table_html(m.group(0)))
        elif env.startswith("figure"): out.append(figure_html(m.group(0)))
        else: out.append(list_html(m.group(2), "ol" if env == "enumerate" else "ul"))
    elif m.group(3) is not None:
        if m.group(4): cur[0] = labels[m.group(4)]; out.append(f"<h2>{labels[m.group(4)]} {inline(m.group(3))}</h2>")
        else: out.append(f"<h2>{inline(m.group(3))}</h2>")
    elif m.group(5) is not None:
        subno[0] = subno[0] + 1 if subno[1] == cur[0] else 1; subno[1] = cur[0]
        out.append(f"<h3>{cur[0]}.{subno[0]} {inline(m.group(5))}</h3>")
    elif m.group(7) is not None:
        out.append(f"<h2>{inline(m.group(7))}</h2>")
    else:
        out.append("<h2>References</h2><ol class='refs'>" +
                   "".join(f"<li>{fmt_ref(k)}</li>" for k in cite_order) + "</ol>")
paras(main[pos:])
html_body = "\n".join(out)
# drop empty Acknowledgements heading if followed directly by another heading
html_body = re.sub(r"<h2>Acknowledgements</h2>\s*(?=<h2>)", "", html_body)

auth_html = (" · " if TWOCOL else ", ").join(
    f"{html.escape(a['name'])}<sup>{a['affil']}{'*' if a.get('corresponding') else ''}</sup>" for a in authors["authors"])
aff_html = "".join(f"<div class='aff'><sup>{i+1}</sup>{html.escape(x)}</div>" for i, x in enumerate(authors["affiliations"]))
corr = next(a for a in authors["authors"] if a.get("corresponding"))
corr_html = f"<div class='aff'>*Corresponding author. E-mail: {html.escape(corr['email'])}" + (f"; ORCID: {html.escape(corr['orcid'])}" if corr.get("orcid") else "") + "</div>"
others = [a for a in authors["authors"] if not a.get("corresponding") and a.get("email")]
if others:
    corr_html += "<div class='aff'>Contributing authors: " + "; ".join(
        f"{html.escape(a['name'])} ({html.escape(a['email'])})" for a in others) + "</div>"

TWOCOL_CSS = """
@page { size: A4; margin: 18mm 15mm 16mm 15mm;
  @top-center { content: "PREVIEW LAYOUT for internal review only \\2014  not the journal\\2019s typeset version"; font-family: "Times New Roman", serif; font-size: 8pt; color: #333; }
  @bottom-center { content: counter(page); font-family: "Times New Roman", serif; font-size: 9pt; } }
body { font-size: 10pt; line-height: 1.28; }
.runhead { font-size: 8pt; text-align: center; color: #333; margin-bottom: 6pt; border-bottom: 0.4pt solid #888; padding-bottom: 3pt; }
h1 { font-size: 15pt; text-align: center; margin: 4pt 0 8pt; }
.authors, .aff { text-align: center; }
.authors { font-size: 10.5pt; }
.abstract { font-size: 9.5pt; }
.cols { column-count: 2; column-gap: 7mm; column-fill: balance; }
.cols h2 { font-size: 11pt; margin: 10pt 0 4pt; }
.cols h3 { font-size: 10pt; margin: 8pt 0 3pt; }
.cols p { margin: 0 0 4pt; hyphens: auto; }
.tbl, .fig { column-span: all; }
.tbl table { font-size: 8.5pt; }
.cols ol.refs { font-size: 8.5pt; }
""" if TWOCOL else ""
HEADER = ""
doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(re.sub(r'<.*?>','',inline(title)))}</title>
<style>
@page {{ size: A4; margin: 25mm 22mm 25mm 22mm; @bottom-center {{ content: counter(page); }} }}
body {{ font-family: "Times New Roman", Times, serif; font-size: 11pt; line-height: 1.5; color: #000; }}
h1 {{ font-size: 17pt; line-height: 1.25; margin: 0 0 10pt; font-weight: bold; }}
h2 {{ font-size: 12pt; margin: 16pt 0 6pt; break-after: avoid; }}
h3 {{ font-size: 11pt; font-style: italic; font-weight: bold; margin: 12pt 0 4pt; break-after: avoid; }}
p {{ margin: 0 0 6pt; text-align: justify; }}
.authors {{ font-size: 11.5pt; margin-bottom: 4pt; }}
.aff {{ font-size: 9.5pt; }}
.abstract {{ margin: 14pt 0 8pt; padding: 8pt 0; border-top: 0.6pt solid #000; border-bottom: 0.6pt solid #000; font-size: 10pt; }}
.abstract p {{ margin: 0 0 4pt; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 4pt 0 10pt; }}
th {{ border-top: 1pt solid #000; border-bottom: 0.6pt solid #000; text-align: left; padding: 2pt 4pt; }}
td {{ padding: 1.5pt 4pt; }}
tr:last-child td {{ border-bottom: 1pt solid #000; }}
.tbl, .fig {{ break-inside: avoid; margin: 10pt 0; }}
.cap {{ font-size: 9.5pt; text-align: left; }}
.fig svg {{ width: 100%; height: auto; }}
ol.refs {{ font-size: 9.5pt; padding-left: 22pt; }}
ol.refs li {{ margin-bottom: 3pt; text-align: left; }}
a {{ color: #000; text-decoration: none; word-break: break-all; }}
ol, ul {{ margin: 0 0 6pt; }}
{TWOCOL_CSS}</style></head><body>{HEADER}
<h1>{inline(title)}</h1>
<div class="authors">{auth_html}</div>
{aff_html}{corr_html}
<div class="abstract"><p><b>Abstract</b> {inline(" ".join(abstract.split()))}</p>
<p><b>Keywords</b> {inline(keywords).replace(", ", " · ")}</p></div>
{"<div class=cols>" if TWOCOL else ""}{html_body}{"</div>" if TWOCOL else ""}
</body></html>"""
open(out_path, "w", encoding="utf-8").write(doc)
print("refs cited:", len(cite_order), "labels:", labels)
