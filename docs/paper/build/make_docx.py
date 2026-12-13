"""Build the Word submission files from build/manuscript.html (made by tex2html.py).
Usage: python make_docx.py PAPERDIR
Writes PAPERDIR/submission/{Manuscript,Title_Page,Highlights,Cover_Letter}.docx
Needs python-docx and lxml.
"""
import json, re, sys
from lxml import html as LH
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

P = sys.argv[1]
SUB = f"{P}/submission"
OUT = sys.argv[2] if len(sys.argv) > 2 else SUB
auth = json.load(open(f"{P}/build/authors.json", encoding="utf-8"))
TITLE = "Learned Eviction and Predictive Prefetching for Distributed In-Memory Caches: A Review and a Measurement-First Framework"


def new_doc(spacing=1.5):
    d = Document()
    st = d.styles["Normal"]
    st.font.name = "Times New Roman"; st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = st.paragraph_format
    pf.line_spacing = spacing; pf.space_after = Pt(6)
    for s in d.sections:
        s.top_margin = s.bottom_margin = Cm(2.5); s.left_margin = s.right_margin = Cm(2.5)
    for name in ("Heading 1", "Heading 2", "Title"):
        h = d.styles[name]; h.font.name = "Times New Roman"; h.font.color.rgb = None
        h.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    d.styles["Heading 1"].font.size = Pt(13)
    d.styles["Heading 2"].font.size = Pt(12); d.styles["Heading 2"].font.italic = True
    return d


def add_line_numbers(doc):
    sect = doc.sections[0]._sectPr
    ln = OxmlElement("w:lnNumType"); ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous")
    sect.append(ln)


def add_page_numbers(doc):
    p = doc.sections[0].footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for t, v in (("begin", None), (None, "PAGE"), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = v
        r._r.append(e)


def runs(par, el, bold=False, italic=False, sup=False, size=None):
    """Add the text of an lxml element to a docx paragraph, keeping b/i/sup."""
    def emit(text, b, i, s):
        if not text: return
        r = par.add_run(text.replace("\xa0", " "))
        r.bold = b or None; r.italic = i or None
        if s: r.font.superscript = True
        if size: r.font.size = size
    emit(el.text, bold, italic, sup)
    for c in el:
        tag = c.tag if isinstance(c.tag, str) else ""
        runs(par, c, bold or tag == "b", italic or tag == "i", sup or tag == "sup", size)
        emit(c.tail, bold, italic, sup)


def author_block(doc):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for k, a in enumerate(auth["authors"]):
        if k: p.add_run(", ")
        p.add_run(a["name"])
        s = p.add_run(a["affil"] + ("*" if a.get("corresponding") else "")); s.font.superscript = True
    for i, aff in enumerate(auth["affiliations"]):
        q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        s = q.add_run(str(i + 1)); s.font.superscript = True
        q.add_run(aff).font.size = Pt(11)
    c = next(a for a in auth["authors"] if a.get("corresponding"))
    q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t = f"*Corresponding author: {c['name']}, e-mail: {c['email']}"
    if c.get("orcid"): t += f", ORCID: {c['orcid']}"
    q.add_run(t).font.size = Pt(11)
    others = [a for a in auth["authors"] if not a.get("corresponding") and a.get("email")]
    if others:
        q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.add_run("Contributing authors: " + "; ".join(f"{a['name']} ({a['email']})" for a in others)).font.size = Pt(11)


def manuscript():
    tree = LH.parse(f"{P}/build/manuscript.html").getroot()
    body = tree.find("body")
    d = new_doc(); add_line_numbers(d); add_page_numbers(d)
    t = d.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run(TITLE); r.bold = True; r.font.size = Pt(16)
    author_block(d)
    for el in body:
        cls = el.get("class", "")
        if el.tag == "h1" or cls in ("authors", "aff"):
            continue
        if cls == "abstract":
            for p in el.findall("p"):
                q = d.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; runs(q, p)
        elif el.tag == "h2":
            d.add_heading(el.text_content(), level=1)
        elif el.tag == "h3":
            d.add_heading(el.text_content(), level=2)
        elif el.tag == "p":
            q = d.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; runs(q, el)
        elif el.tag in ("ol", "ul"):
            refs = "refs" in cls
            for n, li in enumerate(el.findall("li"), 1):
                if refs:
                    q = d.add_paragraph(); q.paragraph_format.left_indent = Cm(0.8)
                    q.paragraph_format.first_line_indent = Cm(-0.8)
                    q.add_run(f"{n}. ")
                    runs(q, li, size=Pt(11))
                else:
                    q = d.add_paragraph(style="List Number" if el.tag == "ol" else "List Bullet"); runs(q, li)
        elif cls == "tbl":
            cap = el.find("p"); q = d.add_paragraph(); runs(q, cap, size=Pt(11))
            rows = el.find("table").findall("tr")
            ncol = max(len(r.findall("th")) + len(r.findall("td")) for r in rows)
            tb = d.add_table(rows=len(rows), cols=ncol); tb.style = "Table Grid"
            for i, rr in enumerate(rows):
                for j, c in enumerate(rr):
                    cp = tb.cell(i, j).paragraphs[0]
                    cp.paragraph_format.line_spacing = 1.0; cp.paragraph_format.space_after = Pt(0)
                    runs(cp, c, bold=(c.tag == "th"), size=Pt(9))
            d.add_paragraph()
        elif cls == "fig":
            d.add_picture(f"{SUB}/Fig1.png", width=Cm(16))
            q = d.add_paragraph(); runs(q, el.find("p"), size=Pt(11))
    d.save(f"{OUT}/Manuscript.docx")


def title_page():
    d = new_doc()
    t = d.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run(TITLE); r.bold = True; r.font.size = Pt(16)
    author_block(d)
    d.add_heading("Article type", level=1); d.add_paragraph("Review article")
    d.add_heading("Statements and Declarations", level=1)
    tree = LH.parse(f"{P}/build/manuscript.html").getroot()
    on = False
    for el in tree.find("body"):
        if el.tag == "h2" and "Statements" in el.text_content(): on = True; continue
        if el.tag == "h2" and on: break
        if on and el.tag == "p":
            q = d.add_paragraph(); runs(q, el)
    d.save(f"{OUT}/Title_Page.docx")


def highlights():
    d = new_doc(); d.add_heading("Highlights", level=1)
    for line in open(f"{P}/highlights.txt", encoding="utf-8"):
        if line.strip(): d.add_paragraph(line.strip(), style="List Bullet")
    d.save(f"{OUT}/Highlights.docx")


def cover_letter():
    d = new_doc(spacing=1.15)
    text = open(f"{P}/cover-letter.md", encoding="utf-8").read().strip()
    for para in re.split(r"\n\s*\n", text):
        q = d.add_paragraph()
        for k, line in enumerate(para.split("\n")):
            if k: q.add_run().add_break()
            q.add_run(line)
    d.save(f"{OUT}/Cover_Letter.docx")


manuscript(); title_page(); highlights(); cover_letter()
print("ok")
