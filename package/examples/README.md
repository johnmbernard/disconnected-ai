# Example packages

| Directory | Purpose |
|-----------|---------|
| [`general-knowledge-0.1.0/`](general-knowledge-0.1.0/) | Fixture for format v1: stub `kb/` (ETL shape) + placeholder `model/` + root manifest with `device_singleton` replace policy |

Rebuild:

```bash
rm -rf package/examples/general-knowledge-0.1.0
PYTHONPATH=package python3 -m disconnected_ai_package scaffold \
  --name "General Knowledge" \
  --slug general-knowledge \
  --version 0.1.0 \
  --out package/examples/general-knowledge-0.1.0 \
  --description "v1 fixture: ZIM-shaped KB stubs + on-device model placeholder."
```
