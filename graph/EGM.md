# graph Peanut

Knowledge-graph harvesting, procedural-graph querying, and deterministic Kuzu archive export.

## Interface

- [anchor_resolver.py:parse_anchor](./anchor_resolver.py), [anchor_resolver.py:format_anchor](./anchor_resolver.py), [anchor_resolver.py:normalize_with_map](./anchor_resolver.py): Parse, format, and map normalized source spans (`Anchor`, `AnchorRow`).
- [export_kuzu.py:public_archive_bytes](./export_kuzu.py), [export_kuzu.py:extract_frontmatter](./export_kuzu.py), [export_kuzu.py:read_concordances](./export_kuzu.py): Deterministic Kuzu public knowledge archive builder and checker (`to_ascii`, `sanitize_val`).
- [graph_query.py:load_graph](./graph_query.py), [graph_query.py:save_graph](./graph_query.py), [graph_query.py:query_neighborhood](./graph_query.py), [graph_query.py:get_rejection_memory](./graph_query.py): Load/save procedural graphs and query neighborhood or runtime rejection state.
- [kuzu_federation.py:FederatedKuzuEngine](./kuzu_federation.py), [kuzu_federation.py:ArchiveFallbackConnection](./kuzu_federation.py): Federated Kuzu query engine with archive fallback (`self_test`).
- [kuzu_query.py:KuzuQueryCLI](./kuzu_query.py), [prov_knowledge_graph.py:ProvKnowledgeGraph](./prov_knowledge_graph.py): CLI query interface and provenance knowledge graph (`run_self_test`).
- [harvest_game.py:harvest_tree](./harvest_game.py), [harvest_html.py:harvest_book](./harvest_html.py), [harvest_mdbook.py:harvest_tree](./harvest_mdbook.py), [harvest_ptx.py:harvest_book](./harvest_ptx.py): Documentation harvesters for Lean games, HTML, mdBook, and PreTeXt sources.

## Invariants

- Public archive exports (`export_kuzu.py:public_archive_bytes`) must be byte-for-byte deterministic and ASCII-sanitized (`to_ascii`).
- `kuzu/prover_knowledge.kz` must match `python3 graph/export_kuzu.py --check-public kuzu/prover_knowledge.kz`.
- `procedural-graph.v1.json` conforms to `procedural-graph.schema.v1.json`.

## Side Effects

- `graph_query.py:save_graph` writes JSON graph state; `graph_query.py:_open_rejection_db` opens/updates the runtime rejection SQLite database.
- `export_kuzu.py` writes archive files when invoked without `--check-public`.

## Verification

- `python3 graph/export_kuzu.py --check-public kuzu/prover_knowledge.kz`
- `python3 graph/kuzu_federation.py --self-test`
- `pytest -q tests/test_graph_query_ontology.py`
