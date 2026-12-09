def test_full_issuance_lifecycle(client, approved_institution):
    inst = approved_institution
    create = client.post(
        "/api/documents",
        json={"template_id": inst["template_id"], "data": {"holder_name": "Jane Doe"}},
        headers=inst["admin_headers"],
    )
    assert create.status_code == 201
    document_id = create.json()["id"]
    assert create.json()["status"] == "draft"

    submit = client.post(f"/api/documents/{document_id}/submit", headers=inst["admin_headers"])
    assert submit.status_code == 200
    assert submit.json()["status"] == "pending_approval"

    approve = client.post(f"/api/documents/{document_id}/approve", headers=inst["approver_headers"])
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    issue = client.post(f"/api/documents/{document_id}/issue", headers=inst["admin_headers"])
    assert issue.status_code == 200
    issued = issue.json()
    assert issued["status"] == "issued"
    assert issued["short_code"]
    assert issued["sha256_hash"]
    assert issued["blockchain_tx_hash"] is None  # blockchain disabled in tests — must not block issuance

    download = client.get(f"/api/documents/{document_id}/download", headers=inst["admin_headers"])
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"


def test_preparer_cannot_approve_own_document(client, approved_institution):
    inst = approved_institution
    create = client.post(
        "/api/documents",
        json={"template_id": inst["template_id"], "data": {"holder_name": "Jane Doe"}},
        headers=inst["admin_headers"],
    )
    document_id = create.json()["id"]
    client.post(f"/api/documents/{document_id}/submit", headers=inst["admin_headers"])

    # Alice is both the preparer (she created it) and an administrator (who
    # can normally approve) — but not her own work.
    response = client.post(f"/api/documents/{document_id}/approve", headers=inst["admin_headers"])
    assert response.status_code == 400
    assert "second staff member" in response.json()["detail"]


def test_cannot_issue_without_approval(client, approved_institution):
    inst = approved_institution
    create = client.post(
        "/api/documents",
        json={"template_id": inst["template_id"], "data": {"holder_name": "Jane Doe"}},
        headers=inst["admin_headers"],
    )
    document_id = create.json()["id"]

    response = client.post(f"/api/documents/{document_id}/issue", headers=inst["admin_headers"])
    assert response.status_code == 400


def test_issuance_blocked_without_credits(client, approved_institution):
    inst = approved_institution
    starting_credits = client.get("/api/institutions/me", headers=inst["admin_headers"]).json()["issuance_credits"]

    # Spend every free credit granted on approval.
    document_ids = []
    for _ in range(starting_credits):
        create = client.post(
            "/api/documents",
            json={"template_id": inst["template_id"], "data": {"holder_name": "Someone"}},
            headers=inst["admin_headers"],
        )
        document_ids.append(create.json()["id"])

    for document_id in document_ids:
        client.post(f"/api/documents/{document_id}/submit", headers=inst["admin_headers"])
        client.post(f"/api/documents/{document_id}/approve", headers=inst["approver_headers"])
        result = client.post(f"/api/documents/{document_id}/issue", headers=inst["admin_headers"])
        assert result.status_code == 200

    # One more should now be rejected — no credits left.
    create = client.post(
        "/api/documents",
        json={"template_id": inst["template_id"], "data": {"holder_name": "One Too Many"}},
        headers=inst["admin_headers"],
    )
    document_id = create.json()["id"]
    client.post(f"/api/documents/{document_id}/submit", headers=inst["admin_headers"])
    client.post(f"/api/documents/{document_id}/approve", headers=inst["approver_headers"])
    result = client.post(f"/api/documents/{document_id}/issue", headers=inst["admin_headers"])
    assert result.status_code == 402


def test_revoke_then_replace_keeps_revoked_status(client, approved_institution):
    inst = approved_institution
    create = client.post(
        "/api/documents",
        json={"template_id": inst["template_id"], "data": {"holder_name": "Jane Doe"}},
        headers=inst["admin_headers"],
    )
    document_id = create.json()["id"]
    client.post(f"/api/documents/{document_id}/submit", headers=inst["admin_headers"])
    client.post(f"/api/documents/{document_id}/approve", headers=inst["approver_headers"])
    client.post(f"/api/documents/{document_id}/issue", headers=inst["admin_headers"])

    revoke = client.post(
        f"/api/documents/{document_id}/revoke", json={"reason": "typo"}, headers=inst["approver_headers"]
    )
    assert revoke.status_code == 200
    assert revoke.json()["status"] == "revoked"

    replace = client.post(
        f"/api/documents/{document_id}/replace",
        json={"data": {"holder_name": "Jane D. Doe"}},
        headers=inst["admin_headers"],
    )
    assert replace.status_code == 201
    new_id = replace.json()["id"]

    client.post(f"/api/documents/{new_id}/submit", headers=inst["admin_headers"])
    client.post(f"/api/documents/{new_id}/approve", headers=inst["approver_headers"])
    client.post(f"/api/documents/{new_id}/issue", headers=inst["admin_headers"])

    original = client.get(f"/api/documents/{document_id}", headers=inst["admin_headers"]).json()
    assert original["status"] == "revoked"  # stays revoked, not downgraded to "superseded"
    assert original["superseded_by_id"] == new_id
