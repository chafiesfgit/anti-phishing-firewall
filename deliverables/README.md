# Deliverables

The technical report and the presentation of **Project 18 — Multi-Vector Anti-Phishing Firewall** (Data Mining module). Every number in both documents comes from the notebooks, `data/model_comparison_C.csv` and the tests of this repository.

| Deliverable | File | Content |
|---|---|---|
| Technical report | [`report/report.pdf`](report/report.pdf) | 24 pages: introduction, background, datasets and EDA, methodology, results, web application, discussion, conclusion, references, appendix |
| Report source | [`report/main.tex`](report/main.tex), [`report/sections/`](report/sections/), [`report/references.bib`](report/references.bib) | LaTeX source, one file per section |
| Presentation | [`presentation/Project18_Anti-Phishing_Firewall.pptx`](presentation/Project18_Anti-Phishing_Firewall.pptx) | 18 slides (16:9), editable in PowerPoint, speaker notes on every slide |
| Speaker script | [`presentation/speaker-script.md`](presentation/speaker-script.md) | What to say on each slide, timing (about 18 minutes plus the live demo), likely questions and answers |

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
└── presentation/
    ├── Project18_Anti-Phishing_Firewall.pptx
    ├── speaker-script.md
    ├── build_presentation.py   builds the .pptx and the speaker script
    └── assets/                 figures and app screenshots used in the slides
```

The diagrams of the slides (architecture, A/B/C split, decision-policy scale) are native PowerPoint shapes and the URL-model chart is a native PowerPoint chart, so they can be edited directly in PowerPoint. The report diagrams are drawn in LaTeX (TikZ).

The app screenshots were taken from the running web application (headless Chrome, 1366 px wide): the Analyze page with a hand-written PayPal-style phishing email, the Live inbox after the full simulation of the 40 demo emails, and the Performance page.

## How to rebuild

The build tools are kept **outside** the project environment, in `DM\_workspace` (they are not in `requirements.txt`):

- `DM\_workspace\tools\tectonic\tectonic.exe` — LaTeX engine (Tectonic 0.17.0)
- `DM\_workspace\tools-venv\` — Python 3.13 with python-pptx, Pillow and PyMuPDF

**Report** (from `deliverables\report`):

```powershell
.\build_report.ps1
```

**Presentation** (from `deliverables\presentation`):

```powershell
..\..\..\_workspace\tools-venv\Scripts\python.exe build_presentation.py
```

Without these tools: the report also compiles on [Overleaf](https://www.overleaf.com) (upload the `report` folder as a zip, set `main.tex` as the main document, compiler pdfLaTeX), and the `.pptx` opens directly in PowerPoint.
