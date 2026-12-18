# Benchmark protocol

The [main results](../README.md) come from three separate experiments. The public CSVs keep per-run timings, counts and outcomes. They omit raw paths, timestamps, screenshot hashes and free-text assertion messages. The UI mismatch and defect classifications are translated into English.

| Stage | Series (UTC) | Included runs | Evidence |
|---|---|---:|---|
| Performance | 20261217T233502Z | 3 warm-ups + 30 measured | [CSV](evidence/performance.csv) |
| [UI](ui/README.md) | 20261217T234926Z | 3 controls + 15 changes + 2 repairs | [CSV](evidence/ui.csv) |
| [Defects](defects/README.md) | 20261218T000150Z | 2 controls + 10 mutants | [CSV](evidence/defects.csv) |

## Environment and interpretation

The performance archive records Linux x64 on WSL2 (6.6.87.2-microsoft-standard-WSL2), Node 24.24.0, e2e 0.26.1, @e2e-dev/web 0.17.2 and Chromium 159.0.8154.6. The project selects chatgpt.responses/gpt-6.1-sol through ChatGPT OAuth. Access depends on the account. No temperature or seed is set in the project. Python 3.12.3 and Streamlit 1.68.0 were used for publication validation. The [Python constraints](../requirements-lock.txt) capture that clean installation. The historical reports do not establish the exact Python environment.

Each invocation uses one worker and zero retries. A Python monotonic timer measures elapsed process time including startup and teardown. The performance CSV also retains runner duration and test attempt duration in milliseconds. One A and one C step had negative durations. Both observations remain in the data. Use CLI time for comparisons.

Model calls come from step metrics and total tokens from run usage. N/A denotes unavailable or inapplicable values. The [offline verifier](verify.py) aggregates sanitized rows. Original assertion messages, screenshots and DOM snapshots remain private, so the public data alone cannot independently adjudicate AI decisions.

## Collect new results

Complete the [installation and model login](../README.md#architecture-and-setup) first. Use a non-root Linux account with port 18501 free. Run one series at a time from the repository root without Python optimization flags. The runners start temporary Streamlit copies with empty read-only data directories. No persistent app server is needed. Keep the sources and demo inputs fixed across stages.

These commands consume model quota. Performance schedules 22 agent tests, UI schedules 12 and defects schedules 6. A test can make several calls.

```bash
.venv/bin/python benchmark/run.py
.venv/bin/python benchmark/ui/run.py
# Substitute the UTC folder name printed by the UI runner, without runs/
UI_SERIES=YYYYMMDDTHHMMSSZ .venv/bin/python benchmark/defects/run.py
```

[Performance runner](run.py) warms A, B and C, requires a saved C recording, then rotates ABC, BCA and CAB across ten rounds. A and B use --no-cache. C permits live fallback. With --pause the runner waits after warm-up until a file named continue exists in its series directory.

## Inspect a local archive

Outputs live under each stage's ignored runs/SERIES directory. Preserve that directory, including the UI base cache for defects. Report scripts produce local Polish Markdown, HTML, JSON and CSV files. They no longer promote new results over historical stage exports. To regenerate without model calls, work on a **copy** of the archive because derived files inside that series are rewritten.

```bash
.venv/bin/python benchmark/report.py PERFORMANCE_ID
.venv/bin/python benchmark/ui/report.py UI_ID
.venv/bin/python benchmark/defects/report.py DEFECT_ID
```

Use the original sources for regeneration. The performance generator counts current source lines and labels the model with the historical configuration. Record any model or source changes separately. The defect classifier expects Polish field names in failure explanations. Review ambiguous cases against local evidence.
