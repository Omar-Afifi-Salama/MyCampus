<div align="center">

# 🎓 MyCampus

**A synthetic campus dataset with provable cleaning, honest analysis, and a three-persona academic dashboard.**

[![License: MIT](https://img.shields.io/badge/License-MIT-E69F00.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-0072B2?logo=python&logoColor=white)](https://www.python.org/)
[![React](https://img.shields.io/badge/Frontend-React_+_Vite-009E73?logo=react&logoColor=white)](dashboard/)
[![Live demo](https://img.shields.io/badge/Live-demo-E69F00?logo=vercel&logoColor=white)](#-live-dashboard)
[![AMS 1910 · Group 1](https://img.shields.io/badge/AMS%201910-Group%201-2E4057)](reports/)

</div>

MyCampus is a **fully synthetic** university world: a generator writes a clean campus,
a second script breaks it on purpose (12 defect blocks — duplicates, device bias, MNAR
scores, bot bursts…), a cleaner repairs it with stated rules and proves every repair
against the answer key, an analysis layer turns the result into statistics and figures,
and a **React dashboard** serves three personas: **student**, **instructor**, and
**college**.

Everything is reproducible from one seed: `random.Random("MyCampus")` — no downloaded
datasets anywhere.

---

## 📚 Reports

Every phase lives in [`reports/`](reports/) in three formats (`.md` / `.pdf` / `.docx`):

| Phase | What it is | Formats |
|---|---|---|
| [Phase 1 — Proposal](reports/phase1_proposal/) | The project pitch: what we build and why | [.md](reports/phase1_proposal/proposal-final.md) · [.pdf](reports/phase1_proposal/proposal-final.pdf) · [.docx](reports/phase1_proposal/proposal-final.docx) |
| [Phase 2 — Cleaning](reports/phase2_cleaning/) | 12 defect blocks, the cleaning stages, and the proof | [.md](reports/phase2_cleaning/PHASE2_REPORT.md) · [.pdf](reports/phase2_cleaning/PHASE2_REPORT.pdf) · [.docx](reports/phase2_cleaning/PHASE2_REPORT.docx) |
| [Phase 3+4 — Analysis & Dashboard](reports/phase3-4_analysis/) | EDA + visualization + the three-persona dashboard | [.md](reports/phase3-4_analysis/PHASE3-4_REPORT.md) · [.pdf](reports/phase3-4_analysis/PHASE3-4_REPORT.pdf) · [.docx](reports/phase3-4_analysis/PHASE3-4_REPORT.docx) |

Other docs: [CONTRIBUTIONS.md](CONTRIBUTIONS.md) · [EXTRACTION.md](EXTRACTION.md) (the 53-item analysis catalogue) · [SCHEMA.md](SCHEMA.md)

## 👥 Team & contributions

| Member | GitHub | Led |
|---|---|---|
| **Omar Afifi** (202500344) | [@Omar-Afifi-Salama](https://github.com/Omar-Afifi-Salama) | Code and dashboard build; helped in both the EDA and the visualizations |
| **Mohamed Sherif** (202500409) | [@sheefo0](https://github.com/sheefo0) | Exploratory data analysis |
| **Doaa Mostafa** (202302673) | [@doaa29-hub](https://github.com/doaa29-hub) | Visualization design |

Full statement: [CONTRIBUTIONS.md](CONTRIBUTIONS.md)

## 🚀 Quickstart

```bash
pip install duckdb matplotlib

# 1. generate the world, break it, clean it, analyze it
python3 gen/main.py && python3 messy/main.py && python3 cleaning/main.py
python3 eda.py --in data/cleaned --tables data/phase3_tables --charts charts_phase3

# 2. the dashboard (React + Vite)
python3 dashboard_data.py          # emits static JSON from the cleaned CSVs
cd dashboard && npm install && npm run dev
```

## 🏗️ Architecture

```
gen/                generator: 12 tables, seed "MyCampus"        (pure python + duckdb)
messy/              12 defect blocks + answer-key log
cleaning/           S0–S12 cleaning stages, every repair measured
eda/                statistics: univariate → bivariate → temporal → tests → fairness
data/cleaned/       the committed dataset (gzipped CSVs — identical to the .csv layer)
dashboard_data.py   cleaned CSVs -> static JSON (what the React app fetches)
dashboard/          React + Vite frontend: student / instructor / college
reports/            the three reports in .md / .pdf / .docx
```

**Dashboard stat.** The app is fully client-side: the data generator precomputes every
screen's numbers into static JSON, so the whole dashboard deploys as static files.
Deploy it yourself: `python3 dashboard_data.py && cd dashboard && npm run build` →
serve `dist/` (or `vercel` from this folder).

## 📄 License

[MIT](LICENSE) — Omar Afifi, Mohamed Sherif, Doaa Mostafa.
