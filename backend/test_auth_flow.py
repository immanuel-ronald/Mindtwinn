import sys
import unittest
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.abspath(os.path.dirname(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault("APP_ENV", "test")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from fastapi.testclient import TestClient

from app.main import app
from app.database.base import Base
from app.database.database import engine
from app.auth.jwt_handler import create_access_token, ALGORITHM, SECRET_KEY
from jose import jwt

client = TestClient(app)


class TestAuthFlow(unittest.TestCase):

    def setUp(self):
        Base.metadata.create_all(bind=engine)

    def tearDown(self):
        Base.metadata.drop_all(bind=engine)

    def test_01_jwt_creation_and_decoding(self):
        data = {"sub": "test@example.com"}
        token = create_access_token(data)
        self.assertIsInstance(token, str)

        decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        self.assertEqual(decoded.get("sub"), "test@example.com")
        self.assertIn("exp", decoded)

    def test_02_full_api_auth_flow(self):
        email = "flowuser@example.com"
        password = "securePassword123!"
        full_name = "Auth Test User"

        # 1. Signup
        signup_res = client.post(
            "/auth/signup",
            json={
                "full_name": full_name,
                "email": email,
                "password": password
            }
        )
        if signup_res.status_code == 400 and "already registered" in signup_res.json().get("detail", ""):
            pass  # User already created in previous run
        else:
            self.assertEqual(signup_res.status_code, 201, msg=f"Signup failed: {signup_res.json()}")

        # 2. Login with incorrect password -> 401
        bad_login_res = client.post(
            "/auth/login",
            json={
                "email": email,
                "password": "wrongpassword"
            }
        )
        self.assertEqual(bad_login_res.status_code, 401)

        # 3. Login with correct credentials -> 200 & access token
        login_res = client.post(
            "/auth/login",
            json={
                "email": email,
                "password": password
            }
        )
        self.assertEqual(login_res.status_code, 200)
        token_data = login_res.json()
        self.assertIn("access_token", token_data)
        self.assertEqual(token_data["token_type"], "bearer")

        access_token = token_data["access_token"]

        # 4. Access protected endpoint /users/me without token -> 401
        unauth_res = client.get("/users/me")
        self.assertEqual(unauth_res.status_code, 401)

        # 5. Access protected endpoint /users/me with valid Bearer token -> 200
        auth_res = client.get(
            "/users/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        self.assertEqual(auth_res.status_code, 200)
        user_info = auth_res.json()
        self.assertEqual(user_info["email"], email)
        self.assertEqual(user_info["full_name"], full_name)
        self.assertIn("id", user_info)


if __name__ == "__main__":
    unittest.main()
