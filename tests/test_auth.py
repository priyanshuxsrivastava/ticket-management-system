def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


class TestRegistration:
    def test_register_success(self, client):
        response = client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "email": "new@example.com",
            "password": "NewPass1",
            "role": "user",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "newuser"
        assert data["email"] == "new@example.com"
        assert data["role"] == "user"
        assert "id" in data

    def test_register_duplicate_username(self, client, registered_user):
        response = client.post("/api/v1/auth/register", json={
            "username": "testuser",
            "email": "other@example.com",
            "password": "OtherPass1",
        })
        assert response.status_code == 409

    def test_register_duplicate_email(self, client, registered_user):
        response = client.post("/api/v1/auth/register", json={
            "username": "otheruser",
            "email": "test@example.com",
            "password": "OtherPass1",
        })
        assert response.status_code == 409

    def test_register_weak_password(self, client):
        response = client.post("/api/v1/auth/register", json={
            "username": "weakuser",
            "email": "weak@example.com",
            "password": "weak",
        })
        assert response.status_code == 422

    def test_register_invalid_email(self, client):
        response = client.post("/api/v1/auth/register", json={
            "username": "bademail",
            "email": "not-an-email",
            "password": "ValidPass1",
        })
        assert response.status_code == 422


class TestLogin:
    def test_login_success(self, client, registered_user):
        response = client.post("/api/v1/auth/login", json={
            "username": registered_user["username"],
            "password": registered_user["password"],
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == registered_user["username"]

    def test_login_wrong_password(self, client, registered_user):
        response = client.post("/api/v1/auth/login", json={
            "username": registered_user["username"],
            "password": "WrongPass1",
        })
        assert response.status_code == 401

    def test_login_nonexistent_user(self, client):
        response = client.post("/api/v1/auth/login", json={
            "username": "nouser",
            "password": "NoPass123",
        })
        assert response.status_code == 401