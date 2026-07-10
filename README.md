# Knowledge Graphs + AI for Research — Workshop Repo

A 2–3 hour, hands-on workshop. You will build a small **scholarly knowledge graph**
(papers, people, groups, methods, topics), populate it three ways — **by hand, by an
LLM-written script over a messy spreadsheet, and by extracting facts from paper
abstracts** — then query it, first with **SPARQL** directly and finally with an
**LLM that writes the SPARQL for you** from a plain-English question.

The thread running through everything is one research question that is painful with
files and folders but natural on a graph:

> *Which methods introduced by one group were later picked up by a different group
> in a different subfield?*

You will watch that question go unanswered, then partially answered, then fully
answered as each data source is merged in.

---

## ⚠️ Do this pre-work days ahead, not the night before

Two steps involve waiting on something outside your control. Start them early.

1. **Pull the GraphDB Docker image** (only if you want the visualization/inference
   tier — the workshop still runs without it). We pin a **10.x** image on purpose:
   from GraphDB 10 onward the container runs in **free mode with no license file**,
   so there's no registration or license email to wait on (that friction only
   returns on 11.x). Pull it ahead of time — the image is several hundred MB:
   ```
   docker pull ontotext/graphdb:10.7.0
   ```
   (Install Docker Desktop first from <https://www.docker.com/products/docker-desktop/>.
   Startup and the one-time repository step are in "The GraphDB tier (optional)" below.)

2. **Pull the local model** (only if you want the Ollama comparison). This is a
   **multi-GB download** — do it on home wifi, not at the venue:
   ```
   ollama pull qwen2.5-coder:7b
   ```
   (Install Ollama first from <https://ollama.com>. If your laptop has ≥16 GB RAM
   and a decent GPU, you may prefer a larger `qwen2.5-coder:14b`/`:32b` or a newer
   `qwen3-coder` for cleaner SPARQL — but `:7b` runs on any modern machine.)

Everything else below takes about five minutes.

---

## Setup (5 minutes)

```bash
# 1. Clone, then create an environment (conda or venv — either is fine)
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Add API keys IF you are using Claude or GPT (skip if Ollama-only).
#    Copy the template and fill in whatever you have:
cp .env.example .env        # then edit .env

# 3. Verify. This prints a green check per working component and an exact fix
#    for anything missing. Required items must pass; optional ones just unlock tiers.
python verify_setup.py
```

A passing run ends with **`READY: all REQUIRED checks passed.`** Optional warnings
(GraphDB off, a given LLM key absent, Ollama model not pulled) are fine — they only
mean the corresponding tier is disabled.

---

## Running the notebooks in VS Code

You do **not** need conda — VS Code selects a `venv` directly. (Conda works too if
you prefer it; VS Code detects both.)

1. Open the `kg-workshop` folder in VS Code. When prompted, install the recommended
   extensions (**Python** and **Jupyter** — listed in `.vscode/extensions.json`).
2. Create the environment if you haven't: either run `python -m venv .venv` in the
   terminal, or use **Command Palette → Python: Create Environment → Venv**, which can
   also install `requirements.txt` for you in one step.
3. Open a notebook (e.g. `notebooks/01_setup_and_first_query.ipynb`), click
   **Select Kernel** (top-right) → **Python Environments** → pick **`.venv`**.
4. Run the cells.

The `ipykernel` package (in `requirements.txt`) is what lets VS Code use the venv as
a kernel — with it installed, step 3 won't prompt you to install anything. The
notebooks also add the repo root to the path in their first cell, so
`import kg_helpers` and the data files resolve no matter which folder VS Code runs
from.

---

## Choosing your backends

Two things are swappable. You pick each independently, by editing the top of
`kg_helpers.py` or by setting an environment variable before launching Jupyter:

| What | Options | Default | Set with |
|------|---------|---------|----------|
| **Triple store** | `rdflib` (in-memory, zero-setup) · `graphdb` (real endpoint, Workbench, inference) | `rdflib` | `export KG_STORE=graphdb` |
| **LLM** | `ollama` (local, private, free) · `claude` · `openai` | `ollama` | `export KG_LLM=claude` |

The exercises are written against helper functions (`run_sparql`, `run_update`,
`call_llm`), so **the same code runs on either backend**. If GraphDB won't start on
the day, set `KG_STORE=rdflib` and you lose nothing but the visualization tier.

Recommended for the live session: run the LLM exercises once with a frontier model
(`claude`/`openai`) to see clean output, then flip to `ollama` and run the *same*
cell — the difference in the generated SPARQL, and the fact that the local run keeps
your data on the laptop, is the point.

---

## The GraphDB tier (optional)

You don't need GraphDB — every exercise runs on the default in-memory `rdflib`
backend. GraphDB adds two things `rdflib` can't: a **Workbench** that lets you *see*
and click the graph, and **inference** (watch the store derive facts you never
asserted, in Notebook 5). We run it via Docker, pinned to a 10.x image so it starts
in free mode with no license.

**1. Start it** (from the repo root):
```bash
docker compose up -d          # uses the pinned image in docker-compose.yml
```
The Workbench opens at <http://localhost:7200>. Your data lives in a Docker volume,
so it survives restarts. (No Docker? See "Alternative" below.)

**2. Create the repository — once.** `kg_helpers.py` expects a repository named
`workshop`. In the Workbench: **Setup → Repositories → Create → GraphDB repository**,
set **Repository ID = `workshop`**, and — importantly — set the **Ruleset to
`RDFS-Plus (Optimized)`** so the inference exercise works. Click **Create**.

<sub>Prefer to script it? With the container running:
`curl -X POST http://localhost:7200/rest/repositories -F "config=@graphdb/workshop-repo.ttl"`
— the provided config already sets the RDFS-Plus ruleset.</sub>

**3. Point the notebooks at it:**
```bash
export KG_STORE=graphdb        # then launch Jupyter; or edit kg_helpers.py
```
Re-run `python verify_setup.py` — it should now report GraphDB reachable with a
`workshop` repository.

**Stop it later:** `docker compose down` (add `-v` to also delete the data volume).

**Alternative (no Docker):** install **GraphDB Desktop** from Ontotext (it bundles
Java). On 11.x this needs a free license requested by email, so if you go this route,
request it *early*. The Docker 10.x path above avoids that entirely.

---

## Repo map

```
kg-workshop/
├── README.md              ← you are here
├── requirements.txt
├── verify_setup.py        ← run this before the workshop
├── .env.example           ← copy to .env, add keys
├── .vscode/               ← recommended extensions + settings for VS Code
├── docker-compose.yml     ← optional GraphDB tier (pinned, license-free 10.x)
├── kg_helpers.py          ← the two swappable backends (read this file!)
├── graphdb/
│   └── workshop-repo.ttl  ← repo config (RDFS-Plus ruleset) for scripted setup
├── data/
│   ├── ontology.ttl           ← the shared vocabulary (has 2 inference-demo axioms)
│   ├── seed_graph.ttl         ← hand-written triples (Exercise 2)
│   ├── papers_messy.csv       ← deliberately messy data (Exercise 3)
│   ├── abstracts.md           ← paper snippets to extract from (Exercise 4)
│   ├── derived_from_csv.ttl   ← validated result of Ex 3 (keeps everyone in sync)
│   └── derived_from_text.ttl  ← validated result of Ex 4 (keeps everyone in sync)
├── notebooks/
│   ├── 01_setup_and_first_query.ipynb
│   ├── 02_populate_by_hand.ipynb
│   ├── 03_populate_from_spreadsheet.ipynb
│   ├── 04_populate_from_text.ipynb
│   ├── 05_query_with_sparql.ipynb
│   ├── 06_ask_in_english.ipynb
│   ├── 07_domain_ui_demo.ipynb
│   └── app.py                 ← Streamlit app for the Exercise 7 demo
└── slides/
    └── intro_knowledge_graphs.pptx   ← the self-contained Part 1 intro deck
```

---

## Workshop flow

**Part 1 — Intro (≈45 min, slides):** what a knowledge graph is, what an ontology
buys you, and an honest graph-vs-relational comparison for research work.

**Part 2 — Hands-on (≈75–90 min, notebooks):**

| # | Exercise | You will… |
|---|----------|-----------|
| 1 | Stand up the store | Load the ontology; confirm your backend answers a query |
| 2 | Populate by hand | Write Turtle triples; feel the data model |
| 3 | Populate from a spreadsheet | Have an LLM write the CSV→triples script; **validate** it |
| 4 | Populate from text | Extract entities/relations from abstracts; catch a hallucination |
| 5 | Query with SPARQL | Answer the running question with a real multi-hop query |
| 6 | Ask in English | LLM writes the SPARQL from a plain question; inspect it as an audit trail |
| 7 | (demo) A domain UI | See the endpoint of the journey as a small app |

**Part 3 — Wrap (≈10 min):** when *not* to do this, and the ongoing cost of an
ontology.

---

## Troubleshooting

- **`verify_setup.py` fails on a required import** → `pip install -r requirements.txt`
  inside your activated environment.
- **GraphDB unreachable** → make sure the container is up (`docker compose up -d`,
  then `docker ps`); the Workbench should be at <http://localhost:7200>. If it's
  reachable but the `workshop` repository is missing, create it (README → "The
  GraphDB tier"). Either way you can always fall back to `KG_STORE=rdflib`.
- **Inference exercise shows nothing on GraphDB** → the `workshop` repository was
  created without a reasoning ruleset. Recreate it with **RDFS-Plus (Optimized)**.
- **Ollama errors** → confirm the app is running (`ollama list`) and the model is
  pulled (`ollama pull qwen2.5-coder:7b`).
- **API auth errors** → check the key is in `.env` and the model string in
  `kg_helpers.py` is a current one for your account.
