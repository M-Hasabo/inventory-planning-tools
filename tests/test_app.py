import json
import unittest

try:
    import app as web
    client = web.app.test_client()
except ImportError:
    client = None


@unittest.skipIf(client is None, "Flask is not installed")
class WebApp(unittest.TestCase):
    def test_solve_and_export(self):
        self.assertEqual(client.get("/").status_code, 200)
        example = client.get("/get_example/example2").get_json()
        example["instance_name"] = "<script>x</script>"
        self.assertGreater(client.post("/solve", json=example).get_json()["totalCost"], 0)
        self.assertIn("solution", json.loads(client.get("/export/json").data))
        self.assertNotIn(b"<script>", client.get("/export/html").data)

    def test_errors(self):
        self.assertEqual(client.post("/solve", json={"A": -1}).status_code, 400)
        self.assertEqual(client.post("/solve", data="not json").status_code, 400)
        self.assertEqual(client.get("/get_example/none").status_code, 404)
