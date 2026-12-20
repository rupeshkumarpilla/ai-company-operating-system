# Graphify (optional knowledge graph for company memory)

`company-memory` stores notes as markdown with `[[links]]`. Graphify turns them into a graph without an LLM:

```bash
python3 skills/shared/company-memory/scripts/memory.py --store <store> graph   # index.json + graphify graph
graphify query "why Gamma for SKU-A" --graph <store>/graphify-out/graph.json
graphify path "SKU-A" "Margin floor" --graph <store>/graphify-out/graph.json
```

- Optional: without the CLI, `memory.py search` / `context` (BM25 + linked notes) do the retrieval.
- Do not enable Gemini/Google semantic extraction for company memory: it would send note text outside.
- Source: https://github.com/Graphify-Labs/graphify (installed here as the `graphifyy` uv tool, 0.9.127).
