# EvidenceSOC M5 | Offline replay
Use a disposable checkout. These tests require no cloud account or model. The test responses to recommendations are synthetic and should never enter the human evaluation dataset.

1. Clone https://github.com/liorma6/CyberAi and check out 05987199f5af54f912c19c27ff87c7ebc078169b.
2. In Projects/EvidenceSOC, use the included replay.py and replay.cjs. Use a fresh virtual environment and Node 24. Run from that folder, without Python optimization.

    python -m pip install -r requirements.txt
    python -m unittest discover
    python replay.py
    node replay.cjs

The last two commands run in order. replay.py creates runs/fixtures.json in the working directory. Keep that generated file out of Git. Each script exits unsuccessfully on a failed assertion. Compare with submission/verification/release.log. Ignore timestamps, local ports and elapsed time. Expect 39 tests OK and two PASS lines.

The Python harness uses test_cloud.request against the WSGI app. The AI flag is removed only in that process and the gateway transport is blocked. The Node harness supplies local responses, in-memory storage and minimal elements to the actual JavaScript handlers. It starts a fresh JavaScript context with the same store to check recovery. No real user data or credentials are required.

Observed environment on 13 December 2026 used Python 3.12.16, scikit-learn 1.8.0, NumPy 2.3.5, SciPy 1.17.0 and Node 24.24.0. The repository pins NumPy 2.4.4 and SciPy 1.17.1. Repeat in the pinned environment before release.

## Release check in a clean browser profile
Use the release candidate with seed 42. Skip live generation. Open FILE 001, pin line 1 in Evidence trail, then open Assessment. Check for the archived recommendation and select Challenge, enter an independent verification reason, select line 1 and record. Choose Monitor, enter reasoning, file, reload and verify the saved response and pins. Repeat for FILE 011 with lines 95 and 96, Agree, and Escalate. Check that both appear under Filed and can be reopened. Record the build SHA, browser, date and actual results. Any missing control or failure to retain a record blocks sign-off.

## Additional site check | 13 December 2026
Chrome, https://evidencesoc.vercel.app/ with seed 42, initial filed count 0. Used archived Llama recommendations without generating live text. FILE 011 response Agree recorded at 15:18:00 UTC (Escalate, pins 96 and 95). FILE 001 response Challenge recorded at 15:18:26 UTC (Monitor, pin 1). After separate page reloads the two recorded responses, dispositions, reasons and pin counts remained visible and the Filed filter listed both cases. Reopen was visible but not exercised. These examples are labelled M5 replay and stored only in the test browser. The live deployment SHA was not independently established. HTTP 503 was tested locally only.
