"""Exercise the hosted WSGI API with isolated substitutes for external services."""
from io import BytesIO
import json
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from zipfile import ZIP_STORED, ZipFile

from cloud import runtime
from desk_import import FILES
from prepare_vercel import ROOT, public_files, sources


def request(path, method="GET", body=b"", action="", query="", **headers):
    response = []
    environ = {"PATH_INFO": path, "QUERY_STRING": query, "REQUEST_METHOD": method,
               "CONTENT_LENGTH": str(len(body)), "wsgi.input": BytesIO(body),
               "HTTP_X_EVIDENCESOC": action, **headers}
    data = runtime.app(environ, lambda status, fields: response.append(int(status.split()[0])))
    return response[0], json.loads(b"".join(data))


class CloudTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = sources()
        cls.sample = cls.files["public/sample-dataset.zip"]
        cls.key = runtime.canonical().index["cases"][0]["case_id"]

    def test_published_files(self):
        self.assertIn(b"Cloud session", self.files["public/index.html"])
        self.assertNotIn(b"127.0.0.1", self.files["public/submission/EvidenceSOC-demo.html"])
        self.assertIn("api/blob-token.mjs", self.files)
        self.assertIn("public/stage7/R1/form.js", self.files)
        with ZipFile(BytesIO(self.sample)) as archive:
            self.assertEqual(set(archive.namelist()), set(FILES))

    def test_git_build_matches_standalone_assets_and_detector_versions(self):
        self.assertEqual(public_files(), {k: v for k, v in self.files.items() if k.startswith("public/")})
        config = json.loads((ROOT / "vercel.json").read_bytes())
        self.assertIn("prepare_vercel.py --public-only", config["buildCommand"])
        self.assertTrue((ROOT / "api/index.py").is_file())
        cloud = set((ROOT / "api/requirements.txt").read_text().splitlines())
        detector = {line for line in (ROOT / "requirements-ml.txt").read_text().splitlines()
                    if line and not line.startswith("#")}
        self.assertEqual(cloud, detector | {"vercel-blob==0.6.2"})

    def test_seed42_and_rewritten_routes(self):
        status, index = request("/api/index", query="route=cases")
        self.assertEqual((status, index["runtime"], len(index["cases"]), index["trigger_count"]),
                         (200, "cloud", 192, 261))
        status, payload = request("/api/index", query="route=cases/" + self.key)
        self.assertEqual((status, payload["baseline"]["source"]), (200, "template"))
        self.assertEqual(request("/api/cases", query="dataset=../bad")[0], 404)

    def test_persistent_import_and_staging(self):
        storage = {}

        def blob(op, name, data=None):
            if op == "read":
                return storage[name]
            if op == "write":
                storage[name] = data
            else:
                del storage[name]

        with patch.object(runtime, "private_blob", side_effect=blob):
            status, direct = request("/api/import", "POST", self.sample, "import")
            self.assertEqual(status, 201)
            runtime.imported.cache_clear()
            status, reopened = request("/api/cases", query="dataset=" + direct["dataset"])
            self.assertEqual((status, reopened["provenance"]["dataset_seed"]), (200, 43))
            staged = BytesIO(self.sample)
            with ZipFile(staged, "a", ZIP_STORED) as archive:
                archive.writestr("unrelated.bin", bytes(runtime.DIRECT_LIMIT))
            large = staged.getvalue()
            self.assertEqual(request("/api/import", "POST", large, "import")[0], 413)
            token = "a" * 32
            incoming = "incoming/" + token + ".zip"
            storage[incoming] = large
            status, final = request("/api/import-staged", "POST", token.encode(), "import")
            self.assertEqual((status, direct["fingerprint"]), (201, final["fingerprint"]))
            self.assertNotIn(incoming, storage)
            with ZipFile(BytesIO(storage["datasets/" + final["dataset"] + ".zip"])) as clean:
                self.assertEqual(set(clean.namelist()), set(FILES))
            storage[incoming] = b"bad"
            self.assertEqual(request("/api/import-staged", "POST", token.encode(), "import")[0], 400)
            self.assertNotIn(incoming, storage)

    def test_import_rejections(self):
        with patch.object(runtime, "private_blob") as storage:
            for status, data, kwargs in [(400, b"broken zip", {}), (403, self.sample, {"HTTP_SEC_FETCH_SITE": "cross-site"})]:
                self.assertEqual(request("/api/import", "POST", data, "import", **kwargs)[0], status)
            storage.assert_not_called()

    def test_live_review_validated_against_case_and_quota(self):
        path = "/api/cases/" + self.key + "/briefing"

        def answer(req, timeout):
            message = json.loads(req.data)
            lead = json.loads(message["messages"][1]["content"])["input"]["leads"][0]
            selection = {"primary": lead["id"], "context": "none", "check": lead["permitted_checks"][0]}
            return BytesIO(json.dumps({"choices": [{"finish_reason": "stop",
                           "message": {"content": json.dumps(selection)}}]}).encode())

        with patch.dict("os.environ", {"EVIDENCESOC_FREE_AI": "0"}), patch.object(runtime, "urlopen") as remote:
            self.assertEqual(request(path, "POST", action="review")[0], 503)
            remote.assert_not_called()
        with patch.dict("os.environ", {"EVIDENCESOC_FREE_AI": "1", "AI_GATEWAY_API_KEY": "test"}):
            with patch.object(runtime, "urlopen", side_effect=answer):
                status, payload = request(path, "POST", action="review")
                self.assertEqual((status, payload["source"], payload["review"]["case_id"]),
                                 (200, "vercel-ai-gateway", self.key))
            with patch.object(runtime, "urlopen", side_effect=HTTPError("", 429, "", {}, None)):
                self.assertEqual(request(path, "POST", action="review")[0], 429)
            self.assertEqual(request(path.removesuffix("/briefing"))[1]["baseline"]["source"], "template")
