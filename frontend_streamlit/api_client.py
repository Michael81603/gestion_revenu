import requests

class API:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def register(self, username: str, email: str, password: str):
        r = requests.post(f"{self.base_url}/auth/register", json={"username": username, "email": email, "password": password}, timeout=15)
        r.raise_for_status()
        return r.json()

    def login(self, username: str, password: str):
        r = requests.post(
            f"{self.base_url}/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15
        )
        r.raise_for_status()
        return r.json()

    def _headers(self, token: str):
        return {"Authorization": f"Bearer {token}"}

    def get(self, path: str, token: str, params=None):
        r = requests.get(f"{self.base_url}{path}", headers=self._headers(token), params=params, timeout=20)
        r.raise_for_status()
        return r.json()

    def post(self, path: str, token: str, json=None, params=None):
        r = requests.post(f"{self.base_url}{path}", headers=self._headers(token), json=json, params=params, timeout=20)
        r.raise_for_status()
        return r.json()

    def delete(self, path: str, token: str):
        r = requests.delete(f"{self.base_url}{path}", headers=self._headers(token), timeout=20)
        r.raise_for_status()
        return r.json()

    def download(self, path: str, token: str):
        r = requests.get(f"{self.base_url}{path}", headers=self._headers(token), timeout=60)
        r.raise_for_status()
        return r.content, r.headers.get("content-type","application/octet-stream")
