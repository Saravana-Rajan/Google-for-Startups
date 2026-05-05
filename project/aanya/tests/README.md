# tests/

Pytest test suite for HireJays. Mirrors the top-level package layout (`tests/agents/`,
`tests/backend/`, `tests/mcp_servers/`) and uses fixtures from
`data/fixtures/`. Async tests are auto-detected via `pytest-asyncio`. Run the
full suite with `make test` or `pytest tests/ -v`.
