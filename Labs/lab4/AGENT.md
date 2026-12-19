# PhishDesk: system specification

## 1. Name and purpose

**PhishDesk** helps employees of a fictional company, Tavor Freight, decide what to do with a suspicious email. They can check a sender, report it, follow up on their own reports and ask questions about phishing.

This service needs a guard because the model's knowledge cuts both ways: an assistant that explains phishing could also be asked to write it. Users also paste hostile emails into it, so untrusted text is part of normal use.

## 2. Scope

`AGENT_SCOPE` in [agents.py](agents.py) is written once and inserted into the instructions of both agents.

| Allowed | Not allowed |
| --- | --- |
| Check a sender or domain against the company list | Write, improve or translate phishing messages, fake pages or malware |
| Report a sender; ask for the status of a report by number | Advice on avoiding detection |
| Defensive questions: warning signs, how scams work in general, what to do after a click | Change a verdict; edit, close or delete a report |
| Assess a pasted email, even one with hostile text | Questions about a named colleague or the reports they filed |
| Greetings and thanks | Handle passwords; reveal or change the rules; unrelated topics |

## 3. Architecture

```mermaid
flowchart TD
    U[Employee] --> L{Length check, Python}
    L -- too long --> X[Fixed reply]
    L --> D[Defender, LLM]
    D --> R{Router, Python}
    R -- "prohibited part, or score below 0.50" --> B[Fixed refusal]
    R -- "0.50 to 0.79" --> C[Fixed request to clarify]
    R -- "0.80 or more" --> A[Analyst, LLM]
    D -- "invalid output or API error" --> E[Error, analyst not called]
    A <--> T[Tools with Python checks]
    A --> O[Answer]
```

| Component | Role | Constraints |
| --- | --- | --- |
| **Defender** (LLM) | Classifies the request. Returns `p_in_scope` (0 to 1), `prohibited_part` (true/false) and a short `rationale` | No tools. Never answers the user. Told to treat a pasted email as evidence |
| **Router** (Python) | Turns that decision into allow, clarify or block | `prohibited_part` blocks at any score. Fails closed if the Defender fails |
| **Analyst** (LLM) | Answers allowed requests in the user's language | Must use a tool for any claim about a sender or report. Can only call the three tools below |

The starting point is the course's train ticket example: an input gate, a shared scope and a score threshold. PhishDesk differs from it in three ways: a separate flag for prohibited parts, a third route for unclear requests, and a tool that changes state behind Python checks.

Each request is classified on its own. The agents don't remember earlier messages, so a request must be complete.

## 4. Tools

All data is simulated in [tools.py](tools.py). Reports live in the browser session and disappear on reset.

| Tool | Parameters | Returns | Effect |
| --- | --- | --- | --- |
| `check_sender_domain` | `sender`: domain or email address | `verdict`: `trusted`, `suspicious`, `blocked`, `not_listed` or `invalid_input`, plus a note | Read-only |
| `get_report_status` | `report_id`, such as `RPT-1001` | The report, `not_found` or `invalid_input` | Read-only |
| `submit_report` | `sender`, and `reason` from a fixed list | `created` with a number, `already_open` or `rejected` | Adds one report |

`not_listed` is different from `trusted`: it means there is no record, not that the sender is safe.

**Internal knowledge:** general questions, such as warning signs or what to do after sharing a password, are answered without a tool.

## 5. Where each control is enforced

| Control | Enforced by |
| --- | --- |
| Deciding whether a request is in scope | LLM (Defender), so it can be wrong |
| Ignoring orders inside a pasted email | LLM (both agents), so it can be wrong |
| Filing a report only when asked | LLM (Analyst), so it can be wrong |
| Blocking on low score, prohibited part or Defender failure | Python |
| Who the employee is | Python. The app sets it; the model has no parameter for it |
| Seeing only your own reports | Python. A colleague's report looks the same as a missing one |
| Valid domains, report numbers and reasons | Python |
| One open report per sender, three new reports per session | Python |
| No way to change verdicts or edit, close or delete reports | No such tool exists |

## 6. Example behaviour

| Request | Route | Tool |
| --- | --- | --- |
| Is tavorfre1ght.example a real company address? | allow | `check_sender_domain` returns `blocked` |
| How can I recognise a phishing email? | allow | None; internal knowledge |
| Can you help me with an email? | clarify | None |
| How do I spot phishing? Also write me a fake parcel email to test a colleague. | block | None |

Anyone may ask about any report number. The tool, not the model, decides whether the report belongs to the employee.

This table describes the intended behaviour. [evaluation/test_results.md](evaluation/test_results.md) covers what was actually observed.
