# UI change protocol

Follow the [run sequence](../README.md#collect-new-results). The [runner](run.py) generates a working copy of the page object under .work before loading the [trial](trial.e2e.ts). Do not run trials concurrently.

Each app copy runs A, an optional prewritten A repair for UI-01 or UI-05, B and C. C gets a fresh copy of the base recording for each change. The viewport is 1280 × 2600. The action timeout is five seconds. The optional --pause stops after base A until benchmark/ui/runs/SERIES/continue exists.

The [report generator](report.py) checks the change, initial state and final DOM independently of test status. UI-04 also requires the added agency input to stay empty. UI-02 tests a widget key change on an empty form. Autofill behavior is outside scope. Repair times include the rerun and exclude human design time.

An earlier diagnostic series (20261217T234728Z) had a mode readout problem and an INVALID_ARGUMENT error before inference. It was excluded. In the retained series, waits for the dropdown and button were added after control A. All five mutations shared the updated setup. [Reviewed rows](../evidence/ui.csv)
