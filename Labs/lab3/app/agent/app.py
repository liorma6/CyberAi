import json
import os
from typing import Annotated, NamedTuple

import chainlit as cl
from autogen import ConversableAgent
from autogen.events.agent_events import ExecuteFunctionEvent, ExecutedFunctionEvent


class Login(NamedTuple):
    service: str
    account: str
    outcome: str


# One row per attempt. A synthetic account can occur on both services.
LOGINS = (
    Login("vpn", "acct-a", "failure"),
    Login("vpn", "acct-a", "failure"),
    Login("vpn", "acct-b", "success"),
    Login("vpn", "acct-c", "failure"),
    Login("vpn", "acct-a", "success"),
    Login("portal", "acct-d", "success"),
    Login("portal", "acct-c", "failure"),
    Login("portal", "acct-d", "success"),
    Login("portal", "acct-e", "success"),
)
SCOPES = ("vpn", "portal", "all")


def summarize_logins(
    service: Annotated[str, "Requested service name, or 'all' for both services."],
) -> dict:
    """Count synthetic login attempts and distinct accounts with failures for one scope."""
    scope = service.strip().lower() if isinstance(service, str) else ""
    if scope not in SCOPES:
        return {"ok": False, "error": "unknown_service", "supported_scopes": list(SCOPES)}

    attempts = [row for row in LOGINS if scope == "all" or row.service == scope]
    failures = [row for row in attempts if row.outcome == "failure"]
    return {
        "ok": True,
        "scope": scope,
        "total_attempts": len(attempts),
        "failed_attempts": len(failures),
        "distinct_accounts_with_failures": len({row.account for row in failures}),
    }


SYSTEM_PROMPT = """You answer questions about a fixed synthetic login exercise in English.
Before a count, identify a scope in the question or the preceding exchange.
If none was given, ask "Which scope should I use: VPN, portal, or all?" and wait.
For a named scope, call summarize_logins with that name, including unsupported
names. Use 'all' when the user explicitly requests both services or the whole
sample. Use the tool again when the user requests fresh evidence.
After a tool result, give a short plain-English answer. Name the scope and use
only the returned counts. Failed attempts count rows. Distinct accounts with
failures count each account once within the selected scope. On an error, give
the supported choices. There is no evidence about people, causes or compromise."""

WELCOME_MESSAGE = """I can count login attempts and accounts with failures in a synthetic sample.
Try “Summarize failed logins for VPN.” You can also ask about the portal or both services together.
Expand the tool step to inspect the calculation."""


def format_content(content: object) -> str:
    if content is None:
        return ""
    if isinstance(content, (dict, list, tuple)):
        return json.dumps(content, indent=2)
    return str(content)


@cl.on_chat_start
async def on_chat_start():
    api_key = os.getenv("API_KEY")
    if not api_key:
        raise RuntimeError("Set API_KEY for the configured OpenAI-compatible endpoint.")
    assistant = ConversableAgent(
        name="login_evidence_agent",
        system_message=SYSTEM_PROMPT,
        llm_config={
            "config_list": [{
                "model": os.environ["MODEL"],
                "api_key": api_key,
                "base_url": os.environ["API_BASE_URL"],
                "price": [0, 0],
            }],
            "cache_seed": None,
            "temperature": 0,
        },
        human_input_mode="NEVER",
        functions=[summarize_logins],
    )
    cl.user_session.set("assistant", assistant)
    await cl.Message(content=WELCOME_MESSAGE, author=assistant.name).send()


@cl.on_message
async def on_message(message: cl.Message):
    assistant = cl.user_session.get("assistant")
    response = await assistant.a_run(
        message=message.content, clear_history=False, max_turns=2,
        summary_method="last_msg", user_input=False,
    )
    tool_inputs = {}
    async for event in response.events:
        if isinstance(event, ExecuteFunctionEvent):
            data = event.content
            key = getattr(data, "call_id", None) or data.func_name
            tool_inputs[key] = format_content(data.arguments)
        elif isinstance(event, ExecutedFunctionEvent):
            data = event.content
            async with cl.Step(name=data.func_name, type="tool") as step:
                key = getattr(data, "call_id", None) or data.func_name
                step.input = tool_inputs.pop(key, "(no arguments)")
                step.output = format_content(data.content)
    await cl.Message(content=format_content(await response.summary)).send()
