"""Exercise both preview servers against a disposable local database."""
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hooks"))
import diary_reviews as api


class Reviews(unittest.TestCase):
    def setUp(self):
        output = (ROOT / "output").resolve()
        output.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=output, prefix="diary-test-")
        self.project = Path(tmp.name).resolve()
        assert self.project.is_relative_to(output) and self.project != output
        self.addCleanup(tmp.cleanup)
        file = Path("docs/assets/anime/watchlist.json")
        (self.project / file).parent.mkdir(parents=True)
        shutil.copyfile(ROOT / file, self.project / file)
        self.headers = {"Host": "127.0.0.1:8000", "Origin": "http://127.0.0.1:8000",
                        "Content-Type": "application/json"}
        self.note = {"name": "小明", "text": "结局让我哭了", "score": 9, "spoiler": True}

    def request(self, cookie="", data=None, key="k-on", **headers):
        body = json.dumps(data).encode() if data is not None else b""
        opts = self.headers | {"Cookie": cookie, "Content-Length": str(len(body))} | headers
        code, response, token = api.handle(self.project, "POST" if data is not None else "GET",
                                          "id=" + key, opts, BytesIO(body), "127.0.0.1")
        return code, response.get("reviews", []), token and token.split(";")[0]

    def test_edit_remove_and_isolate(self):
        code, rows, a = self.request()
        self.assertEqual((code, rows), (200, []))
        _, _, b = self.request()
        self.assertNotEqual(a, b)
        code, rows, _ = self.request(a, self.note)
        self.assertEqual((code, rows[0]["mine"], rows[0]["spoiler"]), (200, 1, 1))
        self.assertEqual(self.request(b)[1][0]["mine"], 0)
        self.assertNotIn("owner", rows[0])
        self.assertNotIn(a.split("=")[1], str(rows))
        self.assertEqual(self.request(b, key="clannad")[1], [])
        self.request(b, self.note | {"score": 6, "text": "", "name": "", "owner": a})
        rows = self.request(a, self.note | {"score": 10})[1]
        self.assertEqual(len(rows), 2)
        self.assertEqual(sorted(x["score"] for x in rows), [6, 10])
        self.assertEqual(self.request(a, {"action": "remove"})[1][0]["name"], "茶会的朋友")
        self.assertEqual(len(self.request(b)[1]), 1)
        self.assertEqual(self.request(b, self.note | {"score": None})[1][0]["score"], None)

    def test_invalid_requests(self):
        for changes in ({"score": 0}, {"score": True}, {"score": 11}, {"score": 9.1},
                        {"name": "x"*25}, {"spoiler": 1}, {"text": "x"*501}, {"text": "  ", "score": None}):
            self.assertEqual(self.request(data=self.note | changes)[0], 400)
        self.assertEqual(self.request(key="no-such-anime")[0], 404)
        self.assertEqual(self.request(Host="example.org")[0], 403)
        self.assertEqual(self.request(data=self.note, Origin="https://example.org")[0], 403)
        self.assertEqual(self.request(data=self.note, **{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.request(data=self.note, **{"Content-Length": "9000"})[0], 413)
        self.assertEqual(self.request()[1], [])

    def test_wsgi_and_desktop_share_data(self):
        app = {}
        server = SimpleNamespace(url="http://127.0.0.1:8000/", mount_path="/",
                                 get_app=lambda: lambda env, callback: [b"static"],
                                 set_app=lambda fn: app.update(wsgi=fn))
        api.on_serve(server, config=SimpleNamespace(docs_dir=self.project / "docs"), builder=None)
        self.assertEqual(app["wsgi"]({"PATH_INFO": "/index.html"}, None), [b"static"])
        body = json.dumps(self.note).encode()
        env = {"PATH_INFO": "/_tea/reviews", "REQUEST_METHOD": "POST", "QUERY_STRING": "id=k-on",
               "HTTP_HOST": self.headers["Host"], "HTTP_ORIGIN": self.headers["Origin"],
               "CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)), "wsgi.input": BytesIO(body),
               "REMOTE_ADDR": "127.0.0.1"}
        result = {}
        app["wsgi"](env, lambda code, headers: result.update(code=code, headers=dict(headers)))
        self.assertEqual(result["code"], "200 OK")
        self.assertIn("HttpOnly", result["headers"]["Set-Cookie"])
        fake = SimpleNamespace(command="GET", path="/_tea/reviews?id=k-on", headers=self.headers,
                               rfile=BytesIO(), wfile=BytesIO(), client_address=("127.0.0.1", 123),
                               send_response=lambda code: result.update(status=code),
                               send_header=lambda *args: None, end_headers=lambda: None)
        self.assertTrue(api.serve_handler(fake, self.project))
        self.assertEqual(result["status"], 200)
        self.assertEqual(json.loads(fake.wfile.getvalue())["reviews"][0]["text"], "结局让我哭了")
        fake.path = "/acg/diary/"
        self.assertFalse(api.serve_handler(fake, self.project))


if __name__ == "__main__":
    unittest.main()
