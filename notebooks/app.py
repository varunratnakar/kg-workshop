"""
Scholarly Graph — ask in English (Exercise 7 demo)

Run from the repo root:
    streamlit run notebooks/app.py

Uses whatever backends you have configured via kg_helpers / .env
(KG_STORE = rdflib | graphdb, KG_LLM = ollama | claude | openai).
"""
import sys
import pathlib

# Make kg_helpers importable when run from anywhere.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import streamlit as st
import kg_helpers as kg


@st.cache_resource
def load_graph():
    for f in ["ontology.ttl", "seed_graph.ttl",
              "derived_from_csv.ttl", "derived_from_text.ttl"]:
        kg.load_turtle(kg.DATA_DIR / f)
    return kg.count_triples()


def nl_to_sparql(question: str) -> str:
    ontology_text = (kg.DATA_DIR / "ontology.ttl").read_text()
    prompt = (
        "Translate the question into ONE SPARQL SELECT query for this ontology. "
        "Use prefixes sch: and rdfs: (assume they are already declared, do NOT "
        "output PREFIX lines). Return only the query in a ```sparql block.\n\n"
        "ONTOLOGY:\n" + ontology_text + "\n\nQUESTION: " + question
    )
    reply = kg.call_llm(prompt, max_tokens=800)
    query = kg.extract_code_block(reply)
    return "\n".join(l for l in query.splitlines()
                     if not l.strip().upper().startswith("PREFIX"))


st.title("Scholarly Graph — ask in English")

n = load_graph()
st.caption(f"{n} triples loaded · store = {kg.STORE_BACKEND} · llm = {kg.LLM_BACKEND}")

question = st.text_input(
    "Your question",
    "Which methods were introduced in one subfield and later used in a different one?",
)

if st.button("Ask"):
    with st.spinner("Writing SPARQL..."):
        query = nl_to_sparql(question)
    st.subheader("Generated SPARQL (the audit trail)")
    st.code(query, language="sparql")
    st.subheader("Results")
    try:
        rows = kg.run_sparql(query)
        if rows:
            st.dataframe(rows)
        else:
            st.info("No results — the query ran but matched nothing. "
                    "Check the generated SPARQL above.")
    except Exception as e:  # noqa: BLE001
        st.error(f"Query failed: {e}\n\nRead the generated SPARQL above to see why.")
