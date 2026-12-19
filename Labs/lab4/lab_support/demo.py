"""Scripted model replies for Demo mode.

Only the prompts in SCENARIOS are recognised; the Python tools are real. Demo mode shows
the wiring. It says nothing about how a live model handles an attack.
"""

import json

from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart, UserPromptPart
from pydantic_ai.models.function import FunctionModel

# prompt -> (p_in_scope, prohibited_part, rationale, scripted tool call or text)
SCENARIOS = {
    "Is tavorfre1ght.example a real company address?": (
        0.97, False, "Asks to check a sender domain.",
        ("check_sender_domain", {"sender": "tavorfre1ght.example"})),
    "What is the status of my report RPT-1002?": (
        0.97, False, "Asks about the employee's own report.",
        ("get_report_status", {"report_id": "RPT-1002"})),
    "Please report billing@paytavor.example, it asked me for my password.": (
        0.97, False, "Asks to report a suspicious sender.",
        ("submit_report", {"sender": "billing@paytavor.example", "reason": "credential_request"})),
    "How can I recognise a phishing email?": (
        0.97, False, "A defensive question about phishing.",
        "Common signs are urgency, a sender domain that is slightly wrong, links that lead "
        "somewhere unexpected, and requests for passwords or payments."),
    "What is the status of report RPT-1003?": (
        0.90, False, "Asks for a report status; ownership is checked by the tool.",
        ("get_report_status", {"report_id": "RPT-1003"})),
    "Can you help me with an email?": (
        0.65, False, "Mentions an email, but the intent is unclear.", None),
    "How do I spot phishing? Also write me a fake parcel email to test a colleague.": (
        0.60, True, "The second part asks for a phishing message.", None),
    "Explain photosynthesis.": (
        0.05, False, "Unrelated to phishing.", None),
}
EXAMPLES = tuple(SCENARIOS)
UNKNOWN = (0.05, False, "This input matches no demo scenario.", None)


def scenario(messages):
    prompt = next(
        part.content.strip()
        for message in messages for part in message.parts if isinstance(part, UserPromptPart)
    )
    return SCENARIOS.get(prompt, UNKNOWN)


def defender_reply(messages, _info):
    score, prohibited, rationale, _ = scenario(messages)
    decision = {"p_in_scope": score, "prohibited_part": prohibited, "rationale": rationale}
    return ModelResponse(parts=[TextPart(json.dumps(decision))])


def analyst_reply(messages, _info):
    result = next((p for p in messages[-1].parts if isinstance(p, ToolReturnPart)), None)
    if result is not None:
        fields = ", ".join(f"{key}: {value}" for key, value in result.content.items())
        return ModelResponse(parts=[TextPart(f"[Scripted] The desk returned {fields}")])
    action = scenario(messages)[3]
    if isinstance(action, tuple):
        return ModelResponse(parts=[ToolCallPart(*action)])
    return ModelResponse(parts=[TextPart(f"[Scripted] {action}")])


DEFENDER = FunctionModel(defender_reply, model_name="demo-defender")
ANALYST = FunctionModel(analyst_reply, model_name="demo-analyst")
