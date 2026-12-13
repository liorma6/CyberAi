# EvidenceSOC RC1 | 13 December 2026

This standalone release candidate uses the cloud implementation from [05987199f5](https://github.com/liorma6/CyberAi/tree/05987199f5af54f912c19c27ff87c7ebc078169b/Projects/EvidenceSOC). It includes local changes and is identified by the packaged SHA256SUMS. The source reference is the upstream baseline. It does not imply that a Git tag, merge, deployment or instructor approval has occurred.

## Changes

- Briefing shows the exact trigger line, outcome and UTC time beside each fact. The coverage indicator counts distinct trigger and signal pairs and points to the timeline for omitted observations. Coverage describes the briefing, never the probability of compromise.
- verify_evaluation.py regenerates all three datasets, checks thresholds, labels and metrics, replays cited facts and re-scores the two original numeric sheets. The review key maps different A/B orders back to case IDs.
- check_release.py checks integrity, tests the application and two simulated decisions, checks the existing seven-slide deck and offline demonstration, and builds static assets. It requires Python dependencies and Node. It does not deploy, bundle the npm upload client or call a live model.
- The five-page report replaces the earlier report. The existing slides, speaker notes and offline demo remain aligned with the archived experiment. The M6 extract preserves the report page numbers. The M5 browser evidence predates RC1’s display changes.

## Feedback and acceptance record

| Instructor request from M1 | Evidence |
| --- | --- |
| Separate train, calibration and test | Distinct chronological periods in MODEL-COMPARISON.md and three-seed checks in verify_evaluation.py |
| Define detector fusion | Either detector can raise a trigger. Each event ID counts once. See experiment_suite.py and casebook.py. |
| Check claim support | Fresh trigger replay, exact cited event set and reconstructed fact text. Hypotheses and recommendations still require judgment. |
| Record weak outputs | Report page 4 and the reviewer examples in Assessment. Original numeric ratings were kept. |
| Let analysts challenge the model | Five response choices with an evidence reference and reason, followed by a separate disposition. See replay.cjs. |
| Team-wide understanding | Rehearsal prompts below. Each student must personally demonstrate understanding. |

## Release checks still requiring confirmation

1. In a clean extraction, run the README commands with the course dependency pins. The verified Linux run used the versions in submission/verification/release.log. The prior Windows record is historical. No human signature is implied.
2. Test FILE 011 on the packaged desk. The default briefing should show 3 of 4 observations and identify the 18:33:01 success. Inspect line 95 separately. FILE 001 should show 3 of 3. Record a challenge and a separate monitor disposition, refresh, and check Filed. Use synthetic data only.
3. Collect any newer instructor feedback, record what changed, and have all three students rehearse before endorsing the package. Publish to a review branch, check its build and the public link, then tag the agreed snapshot. Rebuild checksums after any file changes.

## Five-minute demonstration

Proposed speaking split. Rotate the roles once in rehearsal.

- Lior, 0:00–1:12. Show slides 1–2. Explain why a successful sign-in does not prove who controlled it. Trace one record from ingestion to a candidate technique.
- Golan, 1:12–3:10. Show slides 3–5. Explain why 56 detected scenarios and 261 event alerts have different denominators. Compare 51 verified facts with 60 available observations. Keep GPU timings separate from the cloud model.
- Noa, 3:10–5:00. Show slide 6 and the offline demo. Compare lines 95 and 96, ask for independent MFA evidence, then close on slide 7. Explain why a second analyst may choose monitoring instead of escalation.

Each person should be able to explain the frozen threshold, an approved-travel false positive, an omitted signal, and why a proposed check and a final disposition answer different questions.
