# Controlled defect protocol

Complete the [UI series](../README.md#collect-new-results) first. Its base/cache recording and base/C/output/report.json provide the actions and project identity. Set UI_SERIES to that run's UTC ID. To resume an interrupted defect series, supply its own ID as the positional argument to [run.py](run.py) and keep the same UI_SERIES. Completed cases are skipped and new attempts get separate folders.

The runner removes the workbook write path in a temporary build. The [trial](trial.e2e.ts) checks a test-only marker before clicking save. Use only this isolated build. A and C share the click and validation wait. C requires strict replay and still uses a model for the assertion.

The [classifier](report.py) verifies the before, after and end snapshots, checks seven replayed actions with zero action calls for C and matches assertion errors to the expected field. A failing process alone is insufficient. The first historical C control attempt returned REPLAY_STALE due to a project ID mismatch, with zero calls and tokens. The resumed control used the recorded identity. Only completed attempts appear in the [reviewed rows](../evidence/defects.csv).
