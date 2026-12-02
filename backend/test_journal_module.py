import unittest
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault("APP_ENV", "test")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from fastapi.testclient import TestClient
from jose import jwt

from app.main import app
from app.database.database import engine
from app.database.base import Base
from app.auth.jwt_handler import create_access_token, ALGORITHM, SECRET_KEY

client = TestClient(app)


class TestJournalModule(unittest.TestCase):

    def setUp(self):
        # Create all database tables if they do not exist
        Base.metadata.create_all(bind=engine)

        # Register User A
        self.user_a_email = "journal_a@example.com"
        self.password = "password123"
        res_a = client.post(
            "/auth/signup",
            json={"full_name": "User A", "email": self.user_a_email, "password": self.password}
        )
        login_a = client.post("/auth/login", json={"email": self.user_a_email, "password": self.password})
        self.token_a = login_a.json()["access_token"]
        self.headers_a = {"Authorization": f"Bearer {self.token_a}"}

        # Register User B
        self.user_b_email = "journal_b@example.com"
        client.post(
            "/auth/signup",
            json={"full_name": "User B", "email": self.user_b_email, "password": self.password}
        )
        login_b = client.post("/auth/login", json={"email": self.user_b_email, "password": self.password})
        self.token_b = login_b.json()["access_token"]
        self.headers_b = {"Authorization": f"Bearer {self.token_b}"}

    def test_full_journal_lifecycle_and_security(self):
        # 1. Unauthenticated request -> 401
        unauth_res = client.post(
            "/journal",
            json={"title": "Unauthorized", "content": "No token provided"}
        )
        self.assertEqual(unauth_res.status_code, 401)

        # 2. User A creates a journal entry
        create_res = client.post(
            "/journal",
            headers=self.headers_a,
            json={
                "title": "Morning Reflections",
                "content": "Had a great start to the day. Coding MindTwin!",
                "tags": ["reflection", "coding"],
                "is_private": True
            }
        )
        self.assertEqual(create_res.status_code, 201)
        journal_a = create_res.json()
        journal_id = journal_a["id"]
        self.assertEqual(journal_a["title"], "Morning Reflections")

        # 3. User A lists their journal entries
        list_res = client.get("/journal", headers=self.headers_a)
        self.assertEqual(list_res.status_code, 200)
        self.assertTrue(any(j["id"] == journal_id for j in list_res.json()))

        # 4. User A gets recent entries
        recent_res = client.get("/journal/recent?limit=5", headers=self.headers_a)
        self.assertEqual(recent_res.status_code, 200)
        self.assertTrue(len(recent_res.json()) >= 1)

        # 5. User A searches entry by keyword
        search_res = client.get("/journal/search?q=Reflections", headers=self.headers_a)
        self.assertEqual(search_res.status_code, 200)
        self.assertEqual(len(search_res.json()), 1)

        # 6. User B attempts to access User A's entry -> 404
        cross_get_res = client.get(f"/journal/{journal_id}", headers=self.headers_b)
        self.assertEqual(cross_get_res.status_code, 404)

        # 7. User B attempts to update User A's entry -> 404
        cross_put_res = client.put(
            f"/journal/{journal_id}",
            headers=self.headers_b,
            json={"title": "Hacked Title"}
        )
        self.assertEqual(cross_put_res.status_code, 404)

        # 8. User B attempts to delete User A's entry -> 404
        cross_del_res = client.delete(f"/journal/{journal_id}", headers=self.headers_b)
        self.assertEqual(cross_del_res.status_code, 404)

        # 9. User A updates entry
        update_res = client.put(
            f"/journal/{journal_id}",
            headers=self.headers_a,
            json={"title": "Updated Morning Reflections"}
        )
        self.assertEqual(update_res.status_code, 200)
        self.assertEqual(update_res.json()["title"], "Updated Morning Reflections")

        # 10. User A deletes entry -> 204
        del_res = client.delete(f"/journal/{journal_id}", headers=self.headers_a)
        self.assertEqual(del_res.status_code, 204)

        # 11. User A tries to GET deleted entry -> 404
        get_deleted = client.get(f"/journal/{journal_id}", headers=self.headers_a)
        self.assertEqual(get_deleted.status_code, 404)


if __name__ == "__main__":
    unittest.main()
