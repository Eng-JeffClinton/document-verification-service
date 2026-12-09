import pyotp


def test_register_institution_and_login(client):
    register = client.post(
        "/api/auth/register-institution",
        json={
            "institution_name": "Riverside College",
            "official_email": "records@riverside.cm",
            "admin_full_name": "Bob Admin",
            "admin_email": "bob@riverside.cm",
            "admin_password": "BobPass123!",
        },
    )
    assert register.status_code == 201
    body = register.json()
    assert body["institution"]["status"] == "pending"
    assert body["admin"]["role"] == "administrator"

    login = client.post("/api/auth/login", json={"email": "bob@riverside.cm", "password": "BobPass123!"})
    assert login.status_code == 200
    assert login.json()["staff"]["email"] == "bob@riverside.cm"


def test_login_wrong_password_rejected(client):
    client.post(
        "/api/auth/register-institution",
        json={
            "institution_name": "Riverside College",
            "official_email": "records@riverside.cm",
            "admin_full_name": "Bob Admin",
            "admin_email": "bob@riverside.cm",
            "admin_password": "BobPass123!",
        },
    )
    response = client.post("/api/auth/login", json={"email": "bob@riverside.cm", "password": "WrongPassword"})
    assert response.status_code == 401


def test_duplicate_official_email_rejected(client):
    payload = {
        "institution_name": "Riverside College",
        "official_email": "records@riverside.cm",
        "admin_full_name": "Bob Admin",
        "admin_email": "bob@riverside.cm",
        "admin_password": "BobPass123!",
    }
    assert client.post("/api/auth/register-institution", json=payload).status_code == 201

    payload2 = {**payload, "admin_email": "someoneelse@riverside.cm"}
    response = client.post("/api/auth/register-institution", json=payload2)
    assert response.status_code == 400


def test_totp_setup_and_enforced_login(client):
    client.post(
        "/api/auth/register-institution",
        json={
            "institution_name": "Riverside College",
            "official_email": "records@riverside.cm",
            "admin_full_name": "Bob Admin",
            "admin_email": "bob@riverside.cm",
            "admin_password": "BobPass123!",
        },
    )
    login = client.post("/api/auth/login", json={"email": "bob@riverside.cm", "password": "BobPass123!"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    setup = client.post("/api/auth/2fa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["secret"]

    confirm = client.post("/api/auth/2fa/confirm", json={"code": pyotp.TOTP(secret).now()}, headers=headers)
    assert confirm.status_code == 200
    assert confirm.json()["totp_enabled"] is True

    # Password alone is no longer enough.
    no_code = client.post("/api/auth/login", json={"email": "bob@riverside.cm", "password": "BobPass123!"})
    assert no_code.status_code == 401
    assert no_code.json()["detail"] == "TOTP code required"

    wrong_code = client.post(
        "/api/auth/login", json={"email": "bob@riverside.cm", "password": "BobPass123!", "totp_code": "000000"}
    )
    assert wrong_code.status_code == 401

    with_code = client.post(
        "/api/auth/login",
        json={"email": "bob@riverside.cm", "password": "BobPass123!", "totp_code": pyotp.TOTP(secret).now()},
    )
    assert with_code.status_code == 200
