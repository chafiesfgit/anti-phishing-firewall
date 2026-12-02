# Deliverables

The technical report, the pitch deck and the technical presentation of **Project 18 — Multi-Vector Anti-Phishing Firewall** (Data Mining module). Every number in these documents comes from the notebooks, `data/model_comparison_C.csv` and the tests of this repository.

| Deliverable | File | Content |
|---|---|---|
| Technical report | [`report/report.pdf`](report/report.pdf) | 24 pages: introduction, background, datasets and EDA, methodology, results, web application, discussion, conclusion, references, appendix |
| Report source | [`report/main.tex`](report/main.tex), [`report/sections/`](report/sections/), [`report/references.bib`](report/references.bib) | LaTeX source, one file per section |
| Pitch deck | [`pitch/Project18_Pitch.pptx`](pitch/Project18_Pitch.pptx) | Product-oriented presentation (15–20 minutes, live demo included) |
| Technical presentation | [`presentation/Project18_Anti-Phishing_Firewall.pptx`](presentation/Project18_Anti-Phishing_Firewall.pptx) | 18 slides (16:9) with speaker notes; technical backup for detailed questions |

## Folder contents

```
deliverables/
├── report/
│   ├── main.tex            report entry point (title page, abstract, contents)
│   ├── sections/           01-introduction … 08-conclusion, appendix
│   ├── references.bib      bibliography
│   ├── figures/            copies of the 14 report figures + 3 app screenshots
│   ├── build_report.ps1    compile script
│   └── report.pdf          compiled report
├── pitch/
│   ├── Project18_Pitch.pptx
│   ├── build_pitch.py      builds the .pptx
│   └── assets/             figures and app screenshots used in the slides
└── presentation/
    ├── Project18_Anti-Phishing_Firewall.pptx
    ├── build_presentation.py   builds the .pptx
    └── assets/                 figures and app screenshots used in the slides
```

Both decks are generated with python-pptx. Diagrams are native PowerPoint shapes and the URL-model chart is a native PowerPoint chart, so everything stays editable in PowerPoint. The report diagrams are drawn in LaTeX (TikZ).

The app screenshots were taken from the running web application (headless Chrome, 1366 px wide): the Analyze page with a hand-written PayPal-style phishing email, the Live inbox after the full simulation of the 40 demo emails, and the Performance page.

## How to rebuild

The build tools are not part of the application, so they are not in `requirements.txt`.

**Report** — needs [Tectonic](https://tectonic-typesetting.github.io) on the PATH (or in `$env:TECTONIC`). From `deliverables\report`:

```powershell
.\build_report.ps1
```

Without Tectonic, the report also compiles on [Overleaf](https://www.overleaf.com): upload the `report` folder as a zip, set `main.tex` as the main document, compiler pdfLaTeX.

**Decks** — need `pip install python-pptx Pillow`. From `deliverables\pitch` or `deliverables\presentation`:

```powershell
python build_pitch.py
python build_presentation.py
```
