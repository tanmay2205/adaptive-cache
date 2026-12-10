# Review paper draft (Springer, target: Cluster Computing)

Files:
- `manuscript.tex`: the manuscript (review + framework), Springer Nature LaTeX template.
- `references.bib`: references; every entry is a row in `docs/REFERENCES.md`.
- `cover-letter.md`: draft cover letter.

## Build
1. Download the "Springer Nature LaTeX template" from the journal's submission guidelines page. Copy `sn-jnl.cls` and `sn-mathphys-num.bst` into this folder. Or upload the template and these files to Overleaf.
2. Run `pdflatex manuscript`, `bibtex manuscript`, then `pdflatex manuscript` twice.

## Must do before submission (owner)
1. Fill in every `TODO(owner)` and every `TODO` title in `references.bib`: names, affiliation, email, ORCID, contributions, funding.
2. Add author first names or initials and exact titles to `references.bib` from each DOI or USENIX page. They are not filled in because `docs/REFERENCES.md` stores surnames only.
3. Decide how to cite libCacheSim (software citation), or remove that sentence.
4. Read every sentence. You must be able to defend each claim in a viva. Rewrite anything in your own voice.
5. Check every number against `results/KEY_RESULTS.md` and `results/unit6/README.md`.
6. Keep the "Use of generative AI" statement. Springer Nature requires disclosure of AI-assisted writing, and an AI cannot be an author.
7. Archive a tagged release of the repo (for example on Zenodo) and put its DOI in Data availability.
8. Optional: run a similarity check. Many universities give access to Turnitin or iThenticate. The journal will run its own check either way.
9. Get your supervisor to read it, and add them as a co-author if they contributed.

## Evidence trail
- Numbers in Section 11: `results/KEY_RESULTS.md` R-601 to R-607, `docs/validation-unit4.md`, `results/unit6/README.md`.
- Claims about other papers: `docs/literature-matrix.md` and `docs/REFERENCES.md`. 15 of the 29 cited sources were read in full and 14 from the abstract and passages only.
- The draft cites 29 of the 30 rows in REFERENCES.md. STCR2025 is not cited: it is kept as a cautionary example only.

## Quick PDF without LaTeX (used for manuscript.pdf)
Edit `build/authors.json` (names, affiliation, email, ORCID), then in PowerShell from docs/paper:
`python build/tex2html.py manuscript.tex references.bib build/authors.json build/manuscript.html build/fig.svg`
then print `build/manuscript.html` to `manuscript.pdf` with Edge (`msedge --headless=new --no-pdf-header-footer --print-to-pdf=...`).

## Submission package (docs/paper/submission)
Manuscript.docx, Title_Page.docx, Highlights.docx, Cover_Letter.docx, Fig1.eps (Fig1.png is embedded in the manuscript), Manuscript.pdf.
Rebuild: tex2html.py (above), then `python build/make_fig1.py submission` (needs matplotlib) and `python build/make_docx.py .` (needs python-docx, lxml).
Note: these files contain the authors' names and the corresponding author's e-mail; the GitHub repo is public.
