# EvidenceSOC submission

[M5 integration](EvidenceSOC-M5.pdf) · [M6 evaluation](EvidenceSOC-M6.pdf) · [M7 release record](EvidenceSOC-M7.pdf) · [Rehearsal and release notes](../RELEASE.md)

[Written report (5 pages)](EvidenceSOC-report.pdf) · [PowerPoint with presenter notes (7 slides)](EvidenceSOC-slides.pptx) · [Slides as PDF](EvidenceSOC-slides.pdf) · [Offline demonstration](EvidenceSOC-demo.html)

Download the HTML and open it in a browser. It contains the original five login events of file 011, two event-specific detector scores, the retained template and Llama outputs, and the results of a fresh detector replay. It works offline using native expandable sections. For the full application, follow the [launch instructions](../README.md#open-evidencesoc).

## Five-minute presentation

| Time | Presenter action |
| --- | --- |
| 0:00–1:12 | Introduce the login investigation and trace one event through the system on slides 1–2. |
| 1:12–2:42 | Use slides 3–4 to compare detector workload and the two blinded reviewers' preferences. |
| 2:42–3:10 | Explain the matched CPU/GPU result on slide 5. |
| 3:10–4:25 | On slide 6, open the offline demo. Expand lines 95 and 96, then open the replay and the two briefings. Ask what independent evidence would establish who controlled the session. |
| 4:25–5:00 | Conclude on slide 7. For high recall choose the union, for lower alert volume consider the forest, and present the template first when triage time matters. |

## Stage 7 evidence

The returned R1 and R2 forms matched study `61df75cbb7a786f1`. Each contained 20 cases, two sides per case and both required ratings. The published [R1](review/R1-ratings.csv) and [R2](review/R2-ratings.csv) tables preserve the numeric scores and blinded assignment IDs. Free-text comments are summarized in the report. [Per-reviewer scores and disagreement IDs](review/scores.json)

To reproduce scoring from `Projects/EvidenceSOC` with the project dependencies installed:

```powershell
python -c "from zipfile import ZipFile; from pathlib import Path; p=Path('runs/stage7-scoring'); p.mkdir(parents=True,exist_ok=True); (p/'key.json').write_bytes(ZipFile('stage7-measurements.zip').read('key.json'))"
python -m blind_review score runs/stage7-scoring/key.json submission/review/R1-ratings.csv submission/review/R2-ratings.csv
```

**Execution record.** On 28 November 2026 Codex performed the third role at the team's request. A fresh checkout of stage-7 merge `0883788445e01f4f16aa367d489f2a79889778bc` used a separate Git object store populated from the local repository. Tracked files were clean. The five pinned wheels came from the local pip cache. Python 3.14.0 in a fresh virtual environment ran the original `reproduce_stage7.py` and all 33 tests on Windows. The test suite regenerated seeds 42, 43 and 44. It did not remeasure historical Llama or GPU timings. The Windows sandbox required temporary subdirectories to inherit the dedicated scratch folder's permissions during dependency installation and tests. This affected temporary-file allocation only. [Command transcript and PASS](review/reproduction.txt)

The independent human contributions are the two returned rating forms. Any course requirement for a third student's own execution or signature remains for that student to attest. The official brief requires a written report and a short presentation with a demonstration.
