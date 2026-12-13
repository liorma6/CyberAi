"""EvidenceSOC HTTP API for Vercel's Python WSGI runtime."""
from functools import lru_cache, partial
from hashlib import sha256
from http import HTTPStatus
from io import BytesIO
import json
import os
from pathlib import Path
import re
import secrets
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

from case_review import explain_case
from casebook import Casebook
from desk_import import LIMIT, read_dataset
from evidencesoc_web import Desk
from generate_dataset import generate, write_dataset
from local_llama import InferenceError, unique_fields

MODEL = "meta/llama-3.3-70b"
DIRECT_LIMIT = 4 * 1024 * 1024
TOKEN = re.compile(r"[a-f0-9]{32}")


class Problem(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def private_blob(operation, name, data=None):
    from vercel import blob
    from vercel.blob import sync
    try:
        if operation == "read":
            return sync.get_blob(name, access="private").body
        if operation == "write":
            return sync.put_blob(name, data, access="private", allow_overwrite=True,
                                 content_type="application/zip")
        return sync.delete_blob(name)
    except blob.BlobNotFoundError:
        raise Problem(404, "Dataset unavailable. Import the ZIP to open it.") from None
    except blob.BlobError:
        raise Problem(503, "Private dataset storage is unavailable. Check the free store and its quota.") from None


def build_desk(files):
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "dataset"
        write_dataset(root, files)
        return Desk(Casebook(root))


@lru_cache(maxsize=1)
def canonical():
    return build_desk(generate(42))


@lru_cache(maxsize=2)
def imported(token):
    return build_desk(read_dataset(private_blob("read", f"datasets/{token}.zip")))


def import_dataset(body, token):
    try:
        verified = read_dataset(body)
        desk = build_desk(verified)
    except (BadZipFile, ValueError, KeyError, TypeError, IndexError, AttributeError,
            OverflowError, RuntimeError, NotImplementedError, EOFError, OSError):
        raise Problem(400, "Invalid dataset. Check the manifest, checksums and event streams.") from None
    # Retain just the verified inputs, even when a ZIP also contains truth or unrelated files.
    clean = BytesIO()
    with ZipFile(clean, "w", ZIP_DEFLATED) as archive:
        for name, contents in verified.items():
            archive.writestr(name, contents)
    fingerprint = desk.index["provenance"]["manifest_sha256"]
    dataset_id = sha256((token + fingerprint).encode()).hexdigest()[:32]
    private_blob("write", f"datasets/{dataset_id}.zip", clean.getvalue())
    return {"dataset": dataset_id, "fingerprint": fingerprint}


def briefing_arguments(result):
    try:
        choice = result["choices"][0]
        reply = choice["message"]
        finish = choice["finish_reason"]
        if finish not in ("stop", "tool_calls"):
            raise InferenceError("The model did not finish the briefing. The template is available.")
        calls = reply.get("tool_calls")
        if calls:
            if (len(calls) != 1 or calls[0]["type"] != "function"
                    or calls[0]["function"]["name"] != "submit_briefing"):
                raise InferenceError("Unexpected briefing tool call. The template is available.")
            raw = calls[0]["function"]["arguments"]
        elif finish == "stop":
            raw = reply["content"]
        else:
            raise InferenceError("The model supplied no briefing arguments. The template is available.")
    except (AttributeError, IndexError, KeyError, TypeError):
        raise InferenceError("AI Gateway returned an unexpected completion. The template is available.") from None
    if not isinstance(raw, str) or not raw.strip():
        raise InferenceError("The model returned an empty briefing. The template is available.")
    # Some text completions wrap the complete JSON object in a Markdown code block.
    fenced = re.fullmatch(r"```(?:json)?\s*(\{.*\})\s*```", raw.strip(), re.DOTALL | re.IGNORECASE)
    try:
        return json.loads(fenced.group(1) if fenced else raw, object_pairs_hook=unique_fields)
    except ValueError:
        raise InferenceError("The model returned malformed briefing JSON. The template is available.") from None


def gateway(model, prompt, data, schema, validate, *, num_gpu=None, credential):
    # Llama 3.3 70B on the Gateway supports tools but does not advertise JSON mode.
    tool = {"name": "submit_briefing", "description": "Submit the evidence-grounded case selection.",
            "parameters": schema}
    message = {"model": model, "temperature": 0, "max_tokens": 256,
               "tools": [{"type": "function", "function": tool}],
               "messages": [{"role": "system", "content": prompt + " Submit it as arguments to submit_briefing."},
                            {"role": "user", "content": json.dumps({"input": data})}]}
    req = Request("https://ai-gateway.vercel.sh/v1/chat/completions",
                  data=json.dumps(message).encode(),
                  headers={"Authorization": "Bearer " + credential, "Content-Type": "application/json"})
    started = time.monotonic()
    try:
        with urlopen(req, timeout=40) as response:
            result = json.load(response)
    except HTTPError as exc:
        exc.close()
        if exc.code in (402, 429):
            raise Problem(429, "Cloud AI quota or rate limit reached. The template is available.") from None
        raise Problem(503, f"AI Gateway returned HTTP {exc.code}. The template is available.") from None
    except (URLError, OSError):
        raise Problem(503, "Could not reach AI Gateway or the connection timed out. The template is available.") from None
    except ValueError:
        raise Problem(503, "AI Gateway returned a non-JSON response. The template is available.") from None
    review = validate(briefing_arguments(result))
    return {"source": "vercel-ai-gateway", "model": model, "review": review,
            "metrics": {"wall_seconds": round(time.monotonic() - started, 3)}}


def body_bytes(env, maximum):
    try:
        size = int(env.get("CONTENT_LENGTH") or 0)
    except ValueError:
        raise Problem(400, "Invalid upload length.") from None
    if not 0 < size <= maximum:
        raise Problem(413, "Invalid upload size. Choose a ZIP of up to 12 MiB.")
    body = env["wsgi.input"].read(size)
    if len(body) != size:
        raise Problem(400, "Incomplete upload.")
    return body


def route(env):
    params = parse_qs(env.get("QUERY_STRING", ""), keep_blank_values=True)
    path = env.get("PATH_INFO", "").removeprefix("/api/").strip("/")
    if path in ("index", "index.py", ""):
        path = params.get("route", [""])[0].strip("/")
    method = env["REQUEST_METHOD"]
    if method == "POST":
        action = "import" if path in ("import", "import-staged") else "review"
        if env.get("HTTP_X_EVIDENCESOC") != action or env.get("HTTP_SEC_FETCH_SITE") == "cross-site":
            raise Problem(403, "Use the EvidenceSOC workspace for this action.")
        if path == "import":
            return 201, import_dataset(body_bytes(env, DIRECT_LIMIT), secrets.token_hex(16))
        if path == "import-staged":
            token = body_bytes(env, 32).decode("ascii", errors="replace")
            if not TOKEN.fullmatch(token):
                raise Problem(400, "Invalid upload reference.")
            name = f"incoming/{token}.zip"
            body = private_blob("read", name)
            try:
                result = import_dataset(body, token)
            except Problem as err:
                if err.status == 400:
                    private_blob("delete", name)
                raise
            private_blob("delete", name)
            return 201, result
    if method not in ("GET", "POST"):
        raise Problem(405, "Method unavailable.")
    if path != "cases" and not path.startswith("cases/"):
        raise Problem(404, "Unknown route.")
    selection = params.get("dataset")
    if selection is not None and (len(selection) != 1 or not TOKEN.fullmatch(selection[0])):
        raise Problem(404, "Unknown dataset.")
    desk = imported(selection[0]) if selection else canonical()
    if method == "GET" and path == "cases":
        return 200, {**desk.index, "runtime": "cloud"}
    parts = path.split("/")
    if len(parts) not in (2, 3) or parts[1] not in desk.book.cases:
        raise Problem(404, "Case unavailable.")
    key = parts[1]
    if method == "GET" and len(parts) == 2:
        return 200, desk.case(key)
    if method == "POST" and parts[2:] == ["briefing"]:
        if os.getenv("EVIDENCESOC_FREE_AI") != "1":
            raise Problem(503, "Cloud AI is disabled until the owner verifies the free AI tier.")
        credential = os.getenv("AI_GATEWAY_API_KEY")
        if not credential and os.getenv("VERCEL") == "1":
            credential = env.get("HTTP_X_VERCEL_OIDC_TOKEN") or os.getenv("VERCEL_OIDC_TOKEN")
        if not credential:
            raise Problem(503, "Cloud AI credentials are unavailable. The template is available.")
        return 200, explain_case(desk.book.detail(key), model=MODEL,
                                 reviewer=partial(gateway, credential=credential))
    raise Problem(404, "Unknown case action.")


def app(environ, start_response):
    try:
        status, payload = route(environ)
    except Problem as exc:
        status, payload = exc.status, {"error": str(exc)}
    except InferenceError as exc:
        status, payload = 503, {"error": str(exc)}
    data = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode()
    start_response(f"{status} {HTTPStatus(status).phrase}",
                   [("Content-Type", "application/json; charset=utf-8"),
                    ("Cache-Control", "private, no-store"), ("Content-Length", str(len(data))),
                    ("X-Content-Type-Options", "nosniff")])
    return [data]
