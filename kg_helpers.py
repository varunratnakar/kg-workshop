"""
kg_helpers.py  —  the two swappable backends every notebook uses.

    run_sparql(query)   -> SELECT results as a list of dicts
    run_update(update)  -> INSERT / DELETE
    call_llm(prompt)    -> text from Claude, OpenAI, or a local Ollama model

Why this file exists
--------------------
Every exercise is written against these helpers, so the SAME notebook cell runs
whether or not GraphDB started, and the SAME LLM cell can be compared across a
frontier model and a local one. You change backends by editing the two lines in
the CONFIG block below, or by setting environment variables before launch:

    export KG_STORE=graphdb        # or: rdflib   (default rdflib)
    export KG_LLM=claude           # or: openai / ollama   (default ollama)

That single indirection is the spine of the workshop.
"""

from __future__ import annotations
import os
import pathlib

# Load a local .env (keys, optional overrides) BEFORE reading any config below.
try:
    from dotenv import load_dotenv
    load_dotenv(pathlib.Path(__file__).parent / ".env")
except ImportError:
    pass

# ----------------------------------------------------------------------
# CONFIG  —  the only lines most people need to touch
# ----------------------------------------------------------------------
STORE_BACKEND = os.getenv("KG_STORE", "rdflib").lower()     # "rdflib" | "graphdb"
LLM_BACKEND   = os.getenv("KG_LLM",   "ollama").lower()     # "claude" | "openai" | "ollama"

# GraphDB (only used when STORE_BACKEND == "graphdb")
GRAPHDB_BASE = os.getenv("GRAPHDB_BASE", "http://localhost:7200")
GRAPHDB_REPO = os.getenv("GRAPHDB_REPO", "workshop")

# LLM model strings. Model names drift — confirm the current ones:
#   Claude:  https://docs.claude.com/en/docs/about-claude/models
#   OpenAI:  https://platform.openai.com/docs/models
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5")   # <- confirm current string
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")             # <- confirm current string

DATA_DIR = pathlib.Path(__file__).parent / "data"

# Standard prefixes so notebooks can prepend them to any query.
PREFIXES = """
PREFIX sch:  <http://example.org/scholarly#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
"""

# ======================================================================
# STORE backend
# ======================================================================
# For rdflib we keep ONE in-memory graph and reuse it across the session,
# so triples loaded in Exercise 2 are still there in Exercise 5.
_graph = None


def _get_rdflib_graph():
    global _graph
    if _graph is None:
        import rdflib
        _graph = rdflib.Graph()
    return _graph


def load_turtle(path) -> int:
    """Load a .ttl file into the active store. Returns triples in the store after loading."""
    path = str(path)
    if STORE_BACKEND == "rdflib":
        g = _get_rdflib_graph()
        g.parse(path, format="turtle")
        return len(g)
    elif STORE_BACKEND == "graphdb":
        import requests
        with open(path, "rb") as fh:
            data = fh.read()
        url = f"{GRAPHDB_BASE}/repositories/{GRAPHDB_REPO}/statements"
        r = requests.post(url, data=data,
                          headers={"Content-Type": "text/turtle"}, timeout=60)
        r.raise_for_status()
        return count_triples()
    raise ValueError(f"Unknown STORE_BACKEND: {STORE_BACKEND}")


def run_sparql(query: str, add_prefixes: bool = True) -> list[dict]:
    """Run a SELECT query. Returns a list of {varname: value_string} dicts."""
    if add_prefixes:
        query = PREFIXES + "\n" + query

    if STORE_BACKEND == "rdflib":
        g = _get_rdflib_graph()
        res = g.query(query)
        out = []
        for row in res:
            out.append({str(v): (str(row[v]) if row[v] is not None else None)
                        for v in res.vars})
        return out

    elif STORE_BACKEND == "graphdb":
        from SPARQLWrapper import SPARQLWrapper, JSON
        sw = SPARQLWrapper(f"{GRAPHDB_BASE}/repositories/{GRAPHDB_REPO}")
        sw.setQuery(query)
        sw.setReturnFormat(JSON)
        data = sw.query().convert()
        cols = data["head"]["vars"]
        out = []
        for b in data["results"]["bindings"]:
            out.append({c: (b[c]["value"] if c in b else None) for c in cols})
        return out

    raise ValueError(f"Unknown STORE_BACKEND: {STORE_BACKEND}")


def run_update(update: str, add_prefixes: bool = True) -> None:
    """Run an INSERT DATA / DELETE update against the active store."""
    if add_prefixes:
        update = PREFIXES + "\n" + update

    if STORE_BACKEND == "rdflib":
        g = _get_rdflib_graph()
        g.update(update)
        return

    elif STORE_BACKEND == "graphdb":
        import requests
        url = f"{GRAPHDB_BASE}/repositories/{GRAPHDB_REPO}/statements"
        r = requests.post(url, data={"update": update}, timeout=60)
        r.raise_for_status()
        return

    raise ValueError(f"Unknown STORE_BACKEND: {STORE_BACKEND}")


def count_triples() -> int:
    """How many triples are currently in the store."""
    rows = run_sparql("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }")
    return int(rows[0]["n"]) if rows else 0


def reset_store() -> None:
    """Wipe the store (handy when re-running a notebook top to bottom)."""
    global _graph
    if STORE_BACKEND == "rdflib":
        _graph = None
    elif STORE_BACKEND == "graphdb":
        run_update("DELETE { ?s ?p ?o } WHERE { ?s ?p ?o }", add_prefixes=False)


# ======================================================================
# LLM backend
# ======================================================================
def call_llm(prompt: str, system: str | None = None, max_tokens: int = 1500) -> str:
    """Send a prompt to the configured model and return its text.

    The point of exposing the backend: run the same extraction / query-generation
    prompt with LLM_BACKEND='claude' and then 'ollama', and compare the output.
    Frontier models produce cleaner SPARQL; the local model keeps your data on the
    laptop. That trade-off is the lesson, not a footnote.
    """
    if LLM_BACKEND == "claude":
        from anthropic import Anthropic
        client = Anthropic()  # reads ANTHROPIC_API_KEY
        kwargs = {"model": CLAUDE_MODEL, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": prompt}]}
        if system:
            kwargs["system"] = system
        msg = client.messages.create(**kwargs)
        return "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")

    elif LLM_BACKEND == "openai":
        from openai import OpenAI
        client = OpenAI()  # reads OPENAI_API_KEY
        messages = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": prompt}]
        resp = client.chat.completions.create(model=OPENAI_MODEL, messages=messages)
        return resp.choices[0].message.content

    elif LLM_BACKEND == "ollama":
        messages = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": prompt}]
        try:
            import ollama
            resp = ollama.chat(model=OLLAMA_MODEL, messages=messages)
            return resp["message"]["content"]
        except ImportError:
            # Fallback: talk to the Ollama server directly.
            import requests
            r = requests.post("http://localhost:11434/api/chat",
                              json={"model": OLLAMA_MODEL, "messages": messages,
                                    "stream": False}, timeout=180)
            r.raise_for_status()
            return r.json()["message"]["content"]

    raise ValueError(f"Unknown LLM_BACKEND: {LLM_BACKEND}")


def extract_code_block(text: str, lang: str | None = None) -> str:
    """Pull the first fenced code block out of an LLM reply.

    LLMs wrap SPARQL/Python in ``` fences and add commentary. Strip to the code
    before running it. If there is no fence, return the text unchanged.
    """
    import re
    pattern = r"```(?:[a-zA-Z0-9_+-]*)\n(.*?)```"
    m = re.search(pattern, text, re.DOTALL)
    return m.group(1).strip() if m else text.strip()


# ======================================================================
# Convenience
# ======================================================================
def describe_backends() -> None:
    """Print the active configuration — call this at the top of each notebook."""
    print("Store backend :", STORE_BACKEND,
          f"(repo '{GRAPHDB_REPO}' at {GRAPHDB_BASE})" if STORE_BACKEND == "graphdb" else "(in-memory)")
    print("LLM backend   :", LLM_BACKEND,
          {"claude": CLAUDE_MODEL, "openai": OPENAI_MODEL, "ollama": OLLAMA_MODEL}[LLM_BACKEND])
    print("Data dir      :", DATA_DIR)


if __name__ == "__main__":
    describe_backends()
