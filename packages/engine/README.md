# ontaix-engine

The adapter to the discovery and query engine (architecture section 7). The API depends on the `Engine` protocol of `ontaix_engine.engine`, never on a vendor's API.

| Operation | Returns |
|---|---|
| `discover(scope)` | candidates for bindings, joins and new concepts |
| `draft_query(question, catalog)` | SQL text, the elements it used, a confidence; or a refusal |
| `check_answerable(question, catalog)` | answerable, or the missing elements |
| `snapshot()` / `restore(snapshot)` | the engine's model, for pinning in a release |
| `health()` | availability |

Two implementations:

- `ontaix_engine.nvidia.nvidia_engine.NvidiaEngine`: NVIDIA Auto Ontology (Apache-2.0) through its REST API, one instance per organization on the private network of the data plane.
- `ontaix_engine.native.native_engine.NativeEngine`: metadata and profiles from a `MetadataSource`, mapping and drafting by a language model given the catalog, every draft checked by `ontaix_engine.validation.validate_drafted_sql` (sqlglot).

`trial/` holds the setup and the measurement scripts of trial T-001; the report is `docs/trials/T-001-engine.md`.

```text
cd packages/engine
uv sync --extra trial
uv run pytest
uv run ruff check .
uv run pyright
```
