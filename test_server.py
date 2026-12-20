import os
import secrets
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import server


class TestNadal(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(server, "DB", tmp + "/test.sqlite"))
        token = secrets.token_hex()
        self.enterContext(patch.dict(os.environ, NADAL_ADMIN_TOKEN=token, NADAL_YEAR="2026", OPENAI_API_KEY=""))
        self.auth = {"Authorization": "Bearer " + token}
        self.client = self.enterContext(TestClient(server.app, base_url="http://testserver/water-governance/"))

    def test_proxy_and_cors(self):
        self.assertEqual(self.client.get("").json(), {"status": "ok"})
        self.assertEqual(self.client.post("http://testserver/top").json(),
                         self.client.post("top").json())
        origin = os.getenv("NADAL_ORIGIN", "https://pessebres-del-segre.github.io")
        headers = {"Origin": origin, "Access-Control-Request-Method": "PUT",
                   "Access-Control-Request-Headers": "authorization,content-type"}
        response = self.client.options("admin/2026/1", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], origin)
        headers["Origin"] = "https://example.org"
        self.assertEqual(self.client.options("admin/2026/1", headers=headers).status_code, 400)

    def test_shops(self):
        path = "admin/2026"
        data = {"nom": "Prova", "adreca": "Plaça"}
        self.assertEqual(self.client.post(path, json=data).status_code, 401)
        self.client.post("admin/2025", json=data, headers=self.auth)
        self.assertEqual(self.client.get("botigues").json()["shops"], [])
        self.client.post(path, json=data, headers=self.auth)
        shops = self.client.get("botigues").json()["shops"]
        self.assertEqual(len(shops), 1)
        item = path + "/" + shops[0]["id"]
        self.client.put(item, json={"nom": "Nova"}, headers=self.auth)
        self.assertEqual(self.client.get("botigues").json()["shops"][0]["nom"], "Nova")
        self.client.delete(item, headers=self.auth)
        self.assertEqual(self.client.get("botigues").json()["shops"], [])

    def test_shop_coordinates(self):
        path = "admin/2026"
        data = {"nom": "Forn"}
        for point in ({"lat": 1}, {"lon": 2}, {"lat": 91, "lon": 0}, {"lat": 0, "lon": -181}):
            self.assertEqual(self.client.post(path, headers=self.auth, json=data | point).status_code, 422)
        shop = self.client.post(path, headers=self.auth, json=data).json()["shops"][0]
        self.assertIsNone(shop["lat"])
        item = path + "/" + shop["id"]
        update = dict(nom="Forn Nou", lat=41.9, lon=0, revision=shop["revision"])
        saved = self.client.put(item, headers=self.auth, json=update).json()["shops"][0]
        self.assertEqual(saved["lon"], 0)
        self.assertEqual(self.client.put(item, headers=self.auth, json=update).status_code, 412)
        legacy = self.client.put(item, headers=self.auth, json=data).json()["shops"][0]
        self.assertEqual(legacy["lat"], 41.9)
        self.client.put(item, headers=self.auth, json=dict(data, lat=None, lon=None))
        self.assertIsNone(self.client.get("botigues").json()["shops"][0]["lat"])

    def test_ballot(self):
        ballot = self.client.post("ballot").json()
        self.assertEqual(len({c["id"] for c in ballot["choices"]}), 4)
        vote = {"token": ballot["token"], "id": -1}
        self.assertEqual(self.client.post("vote", json=vote).status_code, 409)
        vote["id"] = ballot["choices"][0]["id"]
        self.assertEqual(self.client.post("vote", json=vote).status_code, 200)
        self.assertEqual(self.client.post("vote", json=vote).status_code, 409)
        top = self.client.post("top").json()
        self.assertEqual(len(top), 5)
        self.assertEqual(top[0]["votes"], 1)
        self.assertEqual(top[0]["text"], ballot["choices"][0]["text"])

    def test_full_ranking(self):
        top = self.client.post("top").json()
        full = self.client.post("top?all=true").json()
        self.assertEqual(len(top), 5)
        self.assertGreater(len(full), 5)
        self.assertEqual(full[:5], top)

    def test_moderation(self):
        data = {"text": "Per Nadal, un estel al portal."}
        self.assertEqual(self.client.post("submit", json=data).status_code, 202)
        with patch.object(server, "approved", side_effect=[False, True]):
            for code in [202, 201, 409]:
                self.assertEqual(self.client.post("submit", json=data).status_code, code)

    def test_manual_review(self):
        path = "admin/reviews"
        text = "Per Nadal, un estel al portal."
        with patch.object(server, "approved", return_value=False):
            for _ in range(2):
                response = self.client.post("submit", json={"text": text})
                self.assertEqual(response.status_code, 202)
                self.assertTrue(response.json()["pending"])
        self.assertNotIn(text, [row["text"] for row in self.client.post("top").json()])
        self.assertEqual(self.client.get(path).status_code, 401)
        reviews = self.client.get(path, headers=self.auth).json()
        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0]["reason"], "rejected")
        publish = f'{path}/{reviews[0]["id"]}/publish'
        self.assertEqual(self.client.post(publish).status_code, 401)
        result = self.client.post(publish, headers=self.auth)
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["text"], text)
        self.assertEqual(self.client.get(path, headers=self.auth).json(), [])
        self.assertEqual(self.client.post(publish, headers=self.auth).status_code, 404)
        phrases = self.client.get("admin/phrases", headers=self.auth).json()
        self.assertEqual(phrases[0], result.json())

    def test_phrase_management(self):
        path = "admin/phrases"
        data = {"text": "Quan arriba Nadal, brilla el portal."}
        self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.post(path, json=data).status_code, 401)
        with patch.object(server, "approved", return_value=True):
            self.assertEqual(self.client.post("submit", json=data).status_code, 201)
        rows = self.client.get(path, headers=self.auth).json()
        self.assertEqual(rows[0]["origin"], "user")
        item = path + "/" + str(rows[0]["id"])
        self.assertEqual(self.client.delete(item).status_code, 401)
        self.assertEqual(self.client.delete(path + "/1", headers=self.auth).status_code, 404)
        self.assertEqual(self.client.post(path, headers=self.auth, json=data).status_code, 409)
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(server.DB)) as db, db:
            db.execute("INSERT INTO ballots VALUES('test',?,4102444800)", (str([r["id"] for r in rows[:4]]),))
            db.execute("UPDATE phrases SET votes=12 WHERE id=?", (rows[0]["id"],))
        self.assertEqual(self.client.post("top").json()[0]["votes"], 12)
        self.assertEqual(self.client.delete(item, headers=self.auth).status_code, 204)
        self.assertEqual(self.client.post("top").json()[0]["votes"], 0)
        new = self.client.post(path, headers=self.auth, json=data)
        self.assertEqual(new.status_code, 201)
        self.assertEqual(new.json()["origin"], "admin")
        self.assertNotEqual(new.json()["id"], rows[0]["id"])
        self.assertEqual(self.client.post("vote", json={"token":"test","id":rows[0]["id"]}).status_code, 410)
        server.init()
        self.assertEqual(self.client.get(path, headers=self.auth).json()[0], new.json())
