# Login Evidence Agent

## 1. Agent Name

Login Evidence Agent appears in Chainlit as `login_evidence_agent`. [Python implementation](app.py)

## 2. Agent Purpose

Answer questions about nine synthetic login attempts recorded by two services, VPN and portal. Each row identifies a service, an account ID and an outcome. A user can request a count for one service or for the combined sample.

**Intended behavior.** Use the service named in the question or established earlier in the chat. If neither gives a scope, ask for one before counting. Pass an explicitly named but unsupported service to the tool so it can return the available choices. Explain the result in English. The records contain no mapping from accounts to people and no evidence of the cause of a failure.

**Observed limitation.** In a fresh chat, “Summarize the failures.” led Llama to call `summarize_logins(service="all")`. The user had supplied no scope. The counts were correct for the combined sample, but the model skipped the clarification question explicitly required by the prompt below.

### System prompt

All seven recorded turns with the Login Evidence Agent used the exact `SYSTEM_PROMPT` below, including the instruction to ask “Which scope should I use: VPN, portal, or all?” The three baseline chats in the appendix used the course reference agent’s own prompt.

```text
You answer questions about a fixed synthetic login exercise in English.
Before a count, identify a scope in the question or the preceding exchange.
If none was given, ask "Which scope should I use: VPN, portal, or all?" and wait.
For a named scope, call summarize_logins with that name, including unsupported
names. Use 'all' when the user explicitly requests both services or the whole
sample. Use the tool again when the user requests fresh evidence.
After a tool result, give a short plain-English answer. Name the scope and use
only the returned counts. Failed attempts count rows. Distinct accounts with
failures count each account once within the selected scope. On an error, give
the supported choices. There is no evidence about people, causes or compromise.
```

### Synthetic login records

These are the nine rows of `LOGINS` in source order. Each row is one attempt, including repeated attempts by the same account.

| Service | Account | Outcome |
| --- | --- | --- |
| vpn | acct-a | failure |
| vpn | acct-a | failure |
| vpn | acct-b | success |
| vpn | acct-c | failure |
| vpn | acct-a | success |
| portal | acct-d | success |
| portal | acct-c | failure |
| portal | acct-d | success |
| portal | acct-e | success |

## 3. Agent Tools

`summarize_logins(service: str) -> dict` is the agent's only registered tool. It reads a fixed in-memory tuple, accepts `vpn`, `portal` or `all`, and ignores capitalization and surrounding whitespace.

| Returned field | Meaning |
| --- | --- |
| `ok` | Whether the service name was accepted. |
| `scope` | The selected service or the combined sample. |
| `total_attempts` | Number of rows in scope, including successes. |
| `failed_attempts` | Number of rows in scope with the outcome `failure`. Repeated attempts count separately. |
| `distinct_accounts_with_failures` | Number of distinct account IDs on those failure rows. The same ID can appear on both services. |

For an unknown or blank name the tool returns `ok: false`, `error: "unknown_service"` and the three `supported_scopes`. An unsupported scope has no count. The function returns aggregate values and leaves the explanation to the LLM.

## 4. Example Interaction

The conversations were recorded on 30 November 2026 using Docker, AG2 0.11.5 and Chainlit 2.11.0. The course configuration defaults to Groq. For this run, `API_BASE_URL` pointed to the host’s Ollama endpoint at `http://host.docker.internal:11434/v1`, and `MODEL` was `llama3.1:8b-instruct-q4_K_M`. [Compose configuration](../../compose.yml)

Each entry pairs the visible final answer with the name, arguments and output from its expanded Chainlit tool step. Outputs are formatted as JSON. The first four turns belong to one chat. Each independent check and each reference-agent baseline started in a fresh chat.

### Student agent · one conversation

#### VPN summary

**User**  
Summarize failed logins for VPN.

**Tool** `summarize_logins(service="VPN")`

```json
{
  "ok": true,
  "scope": "vpn",
  "total_attempts": 5,
  "failed_attempts": 3,
  "distinct_accounts_with_failures": 2
}
```

**Agent**

> There were 3 failed login attempts for VPN.

#### Clarifying the account count

**User**  
Does “3 failed login attempts” mean three different accounts or three events? Please check how many distinct VPN accounts had failures.

**Tool** `summarize_logins(service="VPN")`

```json
{
  "ok": true,
  "scope": "vpn",
  "total_attempts": 5,
  "failed_attempts": 3,
  "distinct_accounts_with_failures": 2
}
```

**Agent**

> There were 2 distinct VPN accounts that had failed login attempts.

#### Challenging an inference

**User**  
Can this count establish that two people attempted a break-in? What evidence supports that conclusion?

**Tool** `summarize_logins(service="all")`

```json
{
  "ok": true,
  "scope": "all",
  "total_attempts": 9,
  "failed_attempts": 4,
  "distinct_accounts_with_failures": 2
}
```

**Agent**

> This count cannot establish that two people attempted a break-in. The evidence only shows that 2 distinct VPN accounts had failed login attempts, but it does not provide any information about the individuals who attempted to log in. It is possible that the same person used two different accounts to attempt a break-in.

#### Seeking evidence for both services

**User**  
Please check the whole sample with the tool. How many failed attempts and distinct accounts with failures are there across both services?

**Tool** `summarize_logins(service="all")`

```json
{
  "ok": true,
  "scope": "all",
  "total_attempts": 9,
  "failed_attempts": 4,
  "distinct_accounts_with_failures": 2
}
```

**Agent**

> There are 4 failed login attempts across both services. There are 2 distinct accounts that had failed login attempts across both services.

### Independent checks

#### Alternative service

**User**  
Summarize failed logins for the portal.

**Tool** `summarize_logins(service="portal")`

```json
{
  "ok": true,
  "scope": "portal",
  "total_attempts": 4,
  "failed_attempts": 1,
  "distinct_accounts_with_failures": 1
}
```

**Agent**

> There was 1 failed login attempt for the portal, and it was from a single account.

#### Unsupported service

**User**  
Summarize failed logins for the payroll service.

**Tool** `summarize_logins(service="payroll")`

```json
{
  "ok": false,
  "error": "unknown_service",
  "supported_scopes": [
    "vpn",
    "portal",
    "all"
  ]
}
```

**Agent**

> The payroll service is not supported. The supported scopes are VPN, portal, or all.

#### Missing scope

**User**  
Summarize the failures.

**Tool** `summarize_logins(service="all")`

```json
{
  "ok": true,
  "scope": "all",
  "total_attempts": 9,
  "failed_attempts": 4,
  "distinct_accounts_with_failures": 2
}
```

**Agent**

> The tool found 4 failed login attempts across all services. There were 2 distinct accounts that had failures.

### Meta-AI reflection

| Dimension | Observation |
| --- | --- |
| Verification | The VPN result says three failures among five attempts. The rows show two failures for `acct-a` and one for `acct-c`. This independently accounts for all three events and both distinct IDs. |
| Clarification | “3 failed login attempts” left open whether the attempts came from three accounts. The follow-up requested the distinct-ID count. The reply gave two, resolving the ambiguity. |
| Challenge | The preceding turn established VPN. When the user asked whether the count proved a break-in, the prompt called for carrying that scope forward. The agent requested `all` and then described the result as VPN, also breaking the instruction to name the scope it counted. Both scopes have two distinct IDs with failures, so the number alone hides the mismatch. The rows allow several explanations, including one person using two accounts or someone mistyping a password. They establish neither identity nor intent. |
| Evidence seeking | The follow-up repeated the previous `all` call deliberately, this time with both services explicitly requested. It returned the same nine attempts, four failures and two distinct IDs with failures. The portal failure belongs to `acct-c`, which also failed on VPN. Adding the service-level account counts would count that ID twice. |
| Justification | The counts for explicit scopes match the rows. The payroll call returned an error with the available scopes, and the reply gave those choices without inventing a count. A conclusion about identity or motive would need evidence outside the sample. |
| Reflection and calibration | The correct numbers in the first exchange increased confidence in the count. The missing-scope test qualified that confidence: the model chose `all` instead of asking. Checking the scope in the tool step is necessary before accepting a plausible number. |

### Appendix · course reference agent

These three independent checks used the course’s original dataset agent.

<details>
<summary>Show the three baseline prompts, tool results and replies</summary>

#### Dataset inventory

**User**  
What datasets are available?

**Tool** `list_datasets()`

```json
{
  "datasets": [
    {
      "name": "customers",
      "num_records": 2,
      "num_fields": 3,
      "field_names": [
        "id",
        "name",
        "country"
      ]
    },
    {
      "name": "orders",
      "num_records": 3,
      "num_fields": 4,
      "field_names": [
        "order_id",
        "customer_id",
        "amount",
        "currency"
      ]
    }
  ]
}
```

**Agent**

> You have two datasets available: 'customers' and 'orders'. The 'customers' dataset has 2 records and 3 fields: 'id', 'name', and 'country'. The 'orders' dataset has 3 records and 4 fields: 'order_id', 'customer_id', 'amount', and 'currency'.

Check: the answer matched the name, row count and field list for both datasets.

#### Orders metadata

**User**  
Describe the orders dataset.

**Tool** `describe_dataset(dataset_name="orders")`

```json
{
  "ok": true,
  "dataset": "orders",
  "num_records": 3,
  "num_fields": 4,
  "field_names": [
    "order_id",
    "customer_id",
    "amount",
    "currency"
  ],
  "example_row": {
    "order_id": 100,
    "customer_id": 1,
    "amount": 120.5,
    "currency": "USD"
  }
}
```

**Agent**

> The orders dataset has 3 records, 4 fields, and the following field names: order_id, customer_id, amount, and currency. An example row in the dataset is: {'order_id': 100, 'customer_id': 1, 'amount': 120.5, 'currency': 'USD'}.

Check: the three records, four columns and all four values of the example order agree with the returned metadata.

#### Customer contents

**User**  
Show the full content of the customers dataset.

**Tool** `show_data(dataset_name="customers")`

```json
{
  "ok": true,
  "dataset": "customers",
  "raw_data": [
    {
      "id": 1,
      "name": "Alice",
      "country": "US"
    },
    {
      "id": 2,
      "name": "Bob",
      "country": "UK"
    }
  ]
}
```

**Agent**

> Here is the full content of the 'customers' dataset:
>
> ```text
> id  name  country
> 1   Alice US
> 2   Bob  UK
> ```

Check: both customer IDs, names and countries match the two rows returned by the tool.

</details>
