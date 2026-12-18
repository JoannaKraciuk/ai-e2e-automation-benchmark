# Job Offer Tracker · Three ways to test a web form

How much runtime does AI action replay save? Which UI changes break each test? Can the tests detect a validation defect when the form still looks usable?

This case study uses the Polish-language form in [Job Offer Tracker](ui.py), a local Streamlit app for reviewing job listings and tracking applications in Excel. The benchmark enters five text values and selects Hybrid. It uses synthetic data and never writes an offer. [Application guide and screenshots](docs/application.md).

| Approach | Interaction | Final check | Runtime model dependency |
|---|---|---|---|
| A · deterministic | [Page Object Model](benchmark/scenarios/deterministic.e2e.ts) developed with Codex and e2e MCP | Locator assertions with explicit expected values | None |
| B · live AI | [agent.act](benchmark/scenarios/agent.e2e.ts) with replay disabled | Model judges the result with agent.assert | Actions and assertion |
| C · replay | Same test as B with recorded actions enabled | Same model assertion as B | Assertion and any live action fallback |

Codex and MCP supported development. The browser tests run through e2e without a live MCP session.

## Results

### Stable form

[Performance measurements](benchmark/evidence/performance.csv) · [Runner](benchmark/run.py) · [Calculation code](benchmark/report.py)

Ten measured processes per approach after one warm-up each. Times cover the entire CLI invocation. Calls and tokens are totals across the ten measured processes.

| Approach | Passed | Mean (s) | Median (s) | Min–max (s) | Sample SD (s) | Action / assertion calls | Tokens | Cached input tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 10/10 | 6.631 | 6.618 | 5.946–7.292 | 0.393 | 0 / 0 | 0 | 0 |
| B | 10/10 | 32.885 | 33.126 | 30.487–36.648 | 1.990 | 90 / 10 | 949,045 | 740,480 |
| C | 10/10 | 11.189 | 10.976 | 10.226–12.816 | 0.704 | 0 / 10 | 43,860 | 8,192 |

A had the shortest median runtime. C's median was **66.9% lower than B's**. C replayed seven actions on every measured run and still made one model call per assertion. Its initial recording took 30.973 seconds and 94,909 tokens, excluded above.

**Action replay** reuses browser operations recorded by e2e. **Provider caching** reuses model input during a request. Disabling replay with `--no-cache` still allowed cached input in B. Cached tokens are already included in the totals.

### Resilience to UI changes

[UI measurements](benchmark/evidence/ui.csv) · [Mutations and repairs](benchmark/ui/run.py) · [Test](benchmark/ui/trial.e2e.ts)

Each change was applied separately. Each cell represents one run before repairs. Passing required both a passing test and correct values in a separate DOM snapshot.

| Change | A | B | C |
|---|---|---|---|
| UI-01 · Rename save button to “Zachowaj ofertę” | Fail | Pass | Pass |
| UI-02 · Change company widget key and CSS class | Pass | Pass | Pass |
| UI-03 · Swap company and job title | Pass | Pass | Pass |
| UI-04 · Insert a similarly named agency field | Pass | Pass | Pass |
| UI-05 · Rename “Firma” to “Pracodawca” | Fail | Pass | Pass |
| **Passed** | **3/5** | **5/5** | **5/5** |

**Acceptance criteria differed.** A looked up controls by fixed accessible names. The AI assertion explicitly accepted equivalent Polish labels. A filled the correct values in UI-01 but failed the save-button check. In UI-05 it could not locate the company field. Changing one name in a temporary page object fixed each case. Human repair effort was unmeasured.

C replayed four cases. In UI-05 the target was missing, so C fell back to nine live action calls and took 49.128 seconds versus 31.630 for B. A passing C result alone does not establish a replay hit.

### Controlled defect detection

[Defect measurements](benchmark/evidence/defects.csv) · [Injection code](benchmark/defects/run.py) · [Test](benchmark/defects/trial.e2e.ts)

Both clean controls passed. Each mutant ran once per tested approach. The isolated build replaced saving with validation. Both variants clicked the same button with the link empty and checked the required-link warning and six values. A used deterministic assertions. C used strict action replay followed by a live AI assertion.

| Injected defect | A | B | C |
|---|---|---|---|
| BUG-01 · Missing required-link warning | Detected | Unmeasured | Detected |
| BUG-02 · Company cleared | Detected | Unmeasured | Detected |
| BUG-03 · Hybrid changed to Remote | Detected | Unmeasured | Detected |
| BUG-04 · Job title overwrote company | Detected | Unmeasured | Detected |
| BUG-05 · SQL dropped from technologies | Detected | Unmeasured | Detected |

A and C each detected **5/5**. Detection required an assertion failure tied to the affected field or warning, with the injected state verified separately. B was omitted for budget reasons.

## Architecture and setup

The Python app uses Streamlit, Requests, Beautiful Soup, PyYAML and openpyxl. [Application modules](src/job_offer_analyzer/) handle extraction, salary parsing and Excel output. The TypeScript tests use e2e and its web engine with Chromium.

- [JobOfferPage](pages/JobOfferPage.ts) maps typed keys to Polish role/name locators and encapsulates filling and selection. Tests own assertions.
- [Demo values](test-data/job-offer.ts) supply the [five POM regression cases](tests/job-offer-form.e2e.ts). A separate [smoke test](tests/example.e2e.ts) checks page readiness. The [two-field AI example](tests/agents.e2e.ts) has different coverage and is outside the benchmark.
- [Benchmark setup](benchmark/scenarios/setup.ts) checks all six initial values deterministically for A, B and C. The stable-form tests share expected values, but a model's judgment of exactness can differ from a value matcher.

Use Linux or WSL2 with Python 3.12 and venv, Node.js 24 and npm, plus Chromium system libraries. From the repository root in Bash:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c requirements-lock.txt
npm ci
npx playwright-core install chromium
python -m streamlit run ui.py --server.address=127.0.0.1 --server.headless=true
```

On minimal Linux hosts, use `npx playwright-core install --with-deps chromium` if system libraries are missing. This may require administrator access. Open http://127.0.0.1:8501 and leave the server running. In another terminal at the repository root run

```bash
APP_URL=http://127.0.0.1:8501 npm run test:deterministic
npm run report:e2e
```

The second command prints the local HTML report URL. No CV, workbook, API key or AI login is needed for these six tests. [APP_URL](.env.example) overrides the root suite target. Use an empty demo workspace and keep private files out of the browser session.

**Model usage is optional.** The unfiltered `npm run test:e2e` includes the AI example. AI runs can send browser observations to the provider and consume account quota. With authorized access to the [configured model](e2e.config.ts), use `npx e2e login openai` and `npx e2e run tests/agents.e2e.ts --no-cache` for the live example.

## Reproduction and limits

Run `python3 benchmark/verify.py` offline to recompute the tables. Follow the [benchmark protocol](benchmark/README.md) to collect new results. It covers environment versions, execution order, exclusions and the local replay dependency.

The 65 included runs across all stages consumed 220 model calls and 2,013,082 runtime tokens including warm-ups, controls and repairs. **Codex-assisted development is excluded.** No verified billing data or authoring-time measurements are available.

One form, one browser, a shared recording and small samples limit generalization. Host load, network timing and provider state were uncontrolled. Two negative step durations in the runner data make fine-grained timing unreliable. The study does not establish long-term flakiness, Excel persistence coverage or general defect detection rates.

**Recommendation.** Use A for frequent regression and precise wording checks. Consider B for workflows where equivalent labels are acceptable and live inference is affordable. Consider C for repeated AI flows when replay hits are common. Monitor misses and retain explicit checks for critical values.

## Credits & Acknowledgements

[Joanna Kraciuk](https://github.com/JoannaKraciuk) authored this project and conducted the comparative study.

- The [e2e team and contributors](https://github.com/e2e-inc/e2e) developed the framework used to run all three test approaches and the [e2e MCP server](https://github.com/e2e-inc/e2e/blob/main/plugins/e2e/README.md) used during test development.
- [OpenAI](https://github.com/openai) developed [Codex](https://github.com/openai/codex), which assisted with writing the tests.
