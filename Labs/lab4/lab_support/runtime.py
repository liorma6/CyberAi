"""Model configuration and execution trace.

Adapted from the course's reference project (lab4 LLM Agent Workflow/lab_support).
Changes: agent dependencies, a three-way route and a transcript export.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from groq import APIError
from pydantic import BaseModel
from pydantic_ai import Agent, capture_run_messages
from pydantic_ai.exceptions import AgentRunError
from pydantic_ai.messages import RetryPromptPart, ThinkingPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models import Model
from pydantic_ai.models.groq import GroqModel, GroqModelSettings
from pydantic_ai.providers.groq import GroqProvider
from pydantic_ai.usage import UsageLimits

from lab_support import demo

LAB_DIR = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Models:
    defender: Model
    analyst: Model

    @classmethod
    def load(cls, mode: str, config: dict) -> "Models":
        if mode == "demo":
            return cls(demo.DEFENDER, demo.ANALYST)
        return cls(groq_model(config, "DEFENDER"), groq_model(config, "ANALYST"))


def settings() -> dict:
    return {**dotenv_values(LAB_DIR / ".env.example"), **dotenv_values(LAB_DIR / ".env.local")}


def groq_model(config: dict, role: str) -> GroqModel:
    key = config.get(f"GROQ_{role}_API_KEY")
    name = config.get(f"GROQ_{role}_MODEL")
    if not key or key == "xxx-xxx":
        raise ValueError(f"Set GROQ_{role}_API_KEY in .env.local.")
    if not name:
        raise ValueError(f"Set GROQ_{role}_MODEL in .env.local.")
    # Groq's GPT-OSS models use include_reasoning instead of reasoning_format.
    extra = {}
    if name.startswith("openai/gpt-oss-"):
        extra = {"include_reasoning": True, "reasoning_effort": "low"}
    return GroqModel(
        name,
        provider=GroqProvider(api_key=key),
        settings=GroqModelSettings(timeout=30, max_tokens=1500, extra_body=extra),
    )


@dataclass
class Step:
    actor: str
    kind: str
    title: str
    content: Any


@dataclass
class Turn:
    steps: list[Step] = field(default_factory=list)
    route: str = ""
    answer: str = ""

    def run[D, T](self, actor: str, agent: Agent[D, T], prompt: str, model: Model, deps: D = None) -> T | None:
        output = error = None
        with capture_run_messages() as messages:
            try:
                output = agent.run_sync(
                    prompt, model=model, deps=deps, usage_limits=UsageLimits(request_limit=5)
                ).output
            except (AgentRunError, APIError) as exc:
                status = getattr(exc, "status_code", None)
                error = type(exc).__name__ + (f" (HTTP {status})" if status else "")
        for message in messages:
            for part in message.parts:
                match part:
                    case ThinkingPart(content=content) if content:
                        self.steps.append(Step(actor, "reasoning", "Model reasoning", content))
                    case ToolCallPart():
                        args = part.args_as_dict(raise_if_invalid=False)
                        self.steps.append(Step(actor, "call", part.tool_name, args))
                    case ToolReturnPart():
                        self.steps.append(Step(actor, "result", part.tool_name, part.content))
                    case RetryPromptPart(content=content):
                        self.steps.append(Step(actor, "retry", "Validation retry", str(content)))
        if error:
            self.steps.append(Step(actor, "error", "Agent error", error))
        return output

    def decision(self, decision: BaseModel, route: str) -> None:
        self.steps.append(Step("Defender", "decision", route, decision.model_dump()))

    def finish(self, route: str, actor: str, text: str) -> None:
        self.route, self.answer = route, text
        self.steps.append(Step(actor, "answer", "Answer", text))

    @property
    def tools(self) -> list[str]:
        return [step.title for step in self.steps if step.kind == "call"]

    @property
    def failed(self) -> bool:
        return any(step.kind == "error" for step in self.steps)

    def transcript(self) -> str:
        """Markdown trace without the models' reasoning text."""
        lines = []
        for step in self.steps:
            if step.kind == "reasoning":
                continue
            if step.kind == "answer":
                quoted = "\n".join(f"> {line}".rstrip() for line in step.content.splitlines())
                lines.append(f"- **{step.actor}** answers:\n\n{quoted}\n")
            elif step.kind in ("call", "result", "decision"):
                content = json.dumps(step.content, ensure_ascii=False)
                label = f"route = {step.title}" if step.kind == "decision" else f"tool {step.kind} {step.title}"
                lines.append(f"- **{step.actor}** {label}: `{content}`")
            else:
                lines.append(f"- **{step.actor}** {step.title}: {step.content}")
        return "\n".join(lines)
