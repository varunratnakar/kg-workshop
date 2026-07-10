#!/usr/bin/env python3
"""
verify_setup.py  —  run this BEFORE the workshop.

    python verify_setup.py

It prints a green check for each thing that works and an exact fix for each thing
that does not. REQUIRED items must pass. OPTIONAL items enable extra tiers:
GraphDB adds visualization + inference; the API keys and Ollama enable the
LLM exercises. If an optional item is missing you can still complete every
exercise against the rdflib + (whichever LLM you set up) path.
"""
import sys
import importlib
import os
import pathlib

GREEN, RED, YEL, DIM, RST = "\033[92m", "\033[91m", "\033[93m", "\033[2m", "\033[0m"
def ok(m):   print(f"{GREEN}  ✓ {m}{RST}")
def bad(m):  print(f"{RED}  ✗ {m}{RST}")
def warn(m): print(f"{YEL}  ! {m}{RST}")
def fix(m):  print(f"{DIM}      fix: {m}{RST}")

HERE = pathlib.Path(__file__).parent
required_failures = 0


def section(title):
    print(f"\n{title}")


# ---------------------------------------------------------------- REQUIRED
section("REQUIRED — core")

if sys.version_info >= (3, 10):
    ok(f"Python {sys.version_info.major}.{sys.version_info.minor}")
else:
    bad(f"Python {sys.version_info.major}.{sys.version_info.minor} — need 3.10+")
    fix("install a newer Python (python.org or conda) and recreate your environment")
    required_failures += 1

for mod, hint in [("rdflib", "pip install rdflib"),
                  ("SPARQLWrapper", "pip install SPARQLWrapper"),
                  ("requests", "pip install requests"),
                  ("pandas", "pip install pandas")]:
    try:
        importlib.import_module(mod)
        ok(f"import {mod}")
    except ImportError:
        bad(f"import {mod}")
        fix(hint + "   (or: pip install -r requirements.txt)")
        required_failures += 1

# Data files present and parseable
section("REQUIRED — data files")
data = HERE / "data"
for f in ["ontology.ttl", "seed_graph.ttl", "papers_messy.csv", "abstracts.md"]:
    p = data / f
    if p.exists():
        ok(f"data/{f}")
    else:
        bad(f"data/{f} missing")
        fix("re-clone the repository; the data/ folder should contain all four files")
        required_failures += 1

# The seed graph + ontology actually load and the store answers a query
try:
    import rdflib
    g = rdflib.Graph()
    g.parse(str(data / "ontology.ttl"), format="turtle")
    g.parse(str(data / "seed_graph.ttl"), format="turtle")
    n = len(list(g.query("SELECT ?s WHERE { ?s a <http://example.org/scholarly#Paper> }")))
    ok(f"rdflib loaded ontology + seed graph and found {n} papers")
except Exception as e:  # noqa: BLE001
    bad(f"rdflib could not load/query the sample data: {e}")
    required_failures += 1


# ---------------------------------------------------------------- OPTIONAL: GraphDB
section("OPTIONAL — GraphDB (adds the Workbench visualization + inference tier)")
base = os.getenv("GRAPHDB_BASE", "http://localhost:7200")
try:
    import requests
    r = requests.get(f"{base}/rest/repositories", timeout=3)
    if r.status_code == 200:
        repos = [x.get("id") for x in r.json()] if r.headers.get("content-type", "").startswith("application/json") else []
        ok(f"GraphDB reachable at {base}")
        repo = os.getenv("GRAPHDB_REPO", "workshop")
        if repo in repos:
            ok(f"repository '{repo}' exists")
        elif repos:
            warn(f"repositories present ({', '.join(repos)}) but '{repo}' is missing")
            fix(f"create a repository with ID '{repo}' and the RDFS-Plus ruleset (README: 'The GraphDB tier')")
        else:
            warn(f"no repositories yet — create one named '{repo}' with the RDFS-Plus ruleset")
            fix("Workbench → Setup → Repositories → Create, or use graphdb/workshop-repo.ttl")
    else:
        warn(f"GraphDB responded with HTTP {r.status_code} at {base}")
except Exception:  # noqa: BLE001
    warn(f"GraphDB not reachable at {base}")
    fix("start it with:  docker compose up -d   (Workbench opens at http://localhost:7200)")
    fix("This tier is OPTIONAL — the rdflib path works without it.")


# ---------------------------------------------------------------- OPTIONAL: LLM keys
section("OPTIONAL — LLM backends (needed for the AI exercises 3, 4, 6)")

if os.getenv("ANTHROPIC_API_KEY"):
    try:
        importlib.import_module("anthropic")
        ok("ANTHROPIC_API_KEY set and 'anthropic' installed")
    except ImportError:
        warn("ANTHROPIC_API_KEY set but 'anthropic' not installed")
        fix("pip install anthropic")
else:
    warn("ANTHROPIC_API_KEY not set (skip if you are using OpenAI or Ollama)")
    fix("put it in a .env file:  ANTHROPIC_API_KEY=sk-...")

if os.getenv("OPENAI_API_KEY"):
    try:
        importlib.import_module("openai")
        ok("OPENAI_API_KEY set and 'openai' installed")
    except ImportError:
        warn("OPENAI_API_KEY set but 'openai' not installed")
        fix("pip install openai")
else:
    warn("OPENAI_API_KEY not set (skip if you are using Claude or Ollama)")
    fix("put it in a .env file:  OPENAI_API_KEY=sk-...")


# ---------------------------------------------------------------- OPTIONAL: Ollama
section("OPTIONAL — Ollama (local model; enables the private / offline comparison)")
want_model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
try:
    import requests
    r = requests.get("http://localhost:11434/api/tags", timeout=3)
    r.raise_for_status()
    have = [m["name"] for m in r.json().get("models", [])]
    ok("Ollama server is running")
    if any(want_model.split(":")[0] in h for h in have):
        ok(f"model available: {want_model} (found: {', '.join(have)})")
    else:
        warn(f"model '{want_model}' not pulled yet (have: {', '.join(have) or 'none'})")
        fix(f"ollama pull {want_model}    "
            "— this is a multi-GB download, do it BEFORE the workshop, not on venue wifi")
except Exception:  # noqa: BLE001
    warn("Ollama not running")
    fix("install from https://ollama.com , then:  ollama pull " + want_model)


# ---------------------------------------------------------------- SUMMARY
print()
if required_failures == 0:
    print(f"{GREEN}READY: all REQUIRED checks passed. You can run the workshop.{RST}")
    print(f"{DIM}Optional warnings above just mean some tiers (GraphDB / a given LLM) are off.{RST}")
    sys.exit(0)
else:
    print(f"{RED}{required_failures} REQUIRED check(s) failed — fix those before the workshop.{RST}")
    sys.exit(1)
