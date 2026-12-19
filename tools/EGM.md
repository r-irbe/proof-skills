# tools Peanut

Tooling integrations: pinned `lean-lsp-mcp` submodule, `lean-serve-broker` daemon, and Lean DAG visualizer.

## Interface

- [lean-lsp-mcp.pin](./lean-lsp-mcp.pin): Pinned commit reference for the `tools/lean-lsp-mcp` submodule.
- [lean-serve-broker/lean_serve_broker.py](./lean-serve-broker/lean_serve_broker.py): Persistent `lake serve` broker (`find_root`, `state_dir`, `atomic_write_status`, `read_proc_rss_mb`, `get_system_load`).
- [lean-serve-broker/fake_lake_serve.py](./lean-serve-broker/fake_lake_serve.py) & [lean-serve-broker/test_lean_serve_broker.py](./lean-serve-broker/test_lean_serve_broker.py): Mock LSP server (`read_frame`, `send`) and broker integration tests (`PureFunctionTests`, `BrokerIntegrationTests`, `StopCommandTests`).
- [visualizer/serve.py](./visualizer/serve.py): Local HTTP server (`CustomGraphHandler`, `find_available_port`, `parse_args`, `main`) serving `visualizer/index.html` and `visualizer/lean_dag_visualizer.js`.

## Invariants

- `tools/lean-lsp-mcp` submodule commit must match `tools/lean-lsp-mcp.pin` (`scripts/check-engine-pin`).
- `lean_serve_broker.py` writes status atomically (`atomic_write_status`) inside `state_dir` to avoid partial reads.

## Side Effects

- `lean_serve_broker.py` spawns/manages background `lake serve` processes, sockets, and status files under `state_dir`.
- `visualizer/serve.py` binds a local TCP port to serve static visualizer assets.

## Verification

- `python3 scripts/check-engine-pin`
- `python3 tools/lean-serve-broker/test_lean_serve_broker.py`
- `node tools/visualizer/test_lean_dag_visualizer.mjs`
