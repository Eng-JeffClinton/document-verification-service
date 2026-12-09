def _issue_document(client, inst, holder_name="Jane Doe"):
    create = client.post(
        "/api/documents",
        json={"template_id": inst["template_id"], "data": {"holder_name": holder_name}},
        headers=inst["admin_headers"],
    )
    document_id = create.json()["id"]
    client.post(f"/api/documents/{document_id}/submit", headers=inst["admin_headers"])
    client.post(f"/api/documents/{document_id}/approve", headers=inst["approver_headers"])
    issue = client.post(f"/api/documents/{document_id}/issue", headers=inst["admin_headers"])
    return issue.json()


def test_verify_by_short_code(client, approved_institution):
    document = _issue_document(client, approved_institution)

    response = client.get(f"/api/verify/by-code/{document['short_code']}")
    assert response.status_code == 200
    result = response.json()
    assert result["result"] == "valid"
    assert result["holder_data"]["holder_name"] == "Jane Doe"
    assert result["signature_intact"] is True


def test_verify_by_hash(client, approved_institution):
    document = _issue_document(client, approved_institution)

    response = client.post("/api/verify/by-hash", json={"sha256_hash": document["sha256_hash"]})
    assert response.status_code == 200
    assert response.json()["result"] == "valid"


def test_unknown_code_returns_not_found(client, approved_institution):
    response = client.get("/api/verify/by-code/NOSUCHCODE")
    assert response.status_code == 200
    assert response.json()["result"] == "not_found"


def test_draft_document_not_publicly_visible(client, approved_institution):
    inst = approved_institution
    create = client.post(
        "/api/documents",
        json={"template_id": inst["template_id"], "data": {"holder_name": "Jane Doe"}},
        headers=inst["admin_headers"],
    )
    document_id = create.json()["id"]

    # No short code exists yet, but even probing the raw document id directly
    # (as the QR-scan route does) must not leak an unissued document.
    response = client.get(f"/api/verify/{document_id}")
    assert response.json()["result"] == "not_found"


def test_revoked_document_shows_revoked(client, approved_institution):
    document = _issue_document(client, approved_institution)
    client.post(
        f"/api/documents/{document['id']}/revoke",
        json={"reason": "issued in error"},
        headers=approved_institution["approver_headers"],
    )

    response = client.get(f"/api/verify/by-code/{document['short_code']}")
    result = response.json()
    assert result["result"] == "revoked"
    assert result["revoke_reason"] == "issued in error"


def test_wrong_qr_code_param_returns_not_found(client, approved_institution):
    document = _issue_document(client, approved_institution)
    response = client.get(f"/api/verify/{document['id']}?code=WRONGCODE")
    assert response.json()["result"] == "not_found"
