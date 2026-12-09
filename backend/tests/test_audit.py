from app.models.audit_log import AuditLogEntry


def test_chain_intact_after_normal_activity(client, approved_institution, platform_admin_token):
    headers = {"Authorization": f"Bearer {platform_admin_token}"}
    response = client.get("/api/admin/audit-log/verify-chain", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["intact"] is True
    assert body["entries_checked"] > 0  # registration + approval already logged events


def test_chain_detects_tampering(client, approved_institution, platform_admin_token):
    headers = {"Authorization": f"Bearer {platform_admin_token}"}

    db = client._session_factory()
    try:
        first_entry = db.query(AuditLogEntry).order_by(AuditLogEntry.id.asc()).first()
        first_entry_id = first_entry.id
        first_entry.details = {"tampered": True}
        db.add(first_entry)
        db.commit()
    finally:
        db.close()

    response = client.get("/api/admin/audit-log/verify-chain", headers=headers)
    body = response.json()
    assert body["intact"] is False
    assert body["broken_at_entry_id"] == first_entry_id


def test_non_admin_cannot_read_platform_audit_log(client, approved_institution):
    response = client.get("/api/admin/audit-log", headers=approved_institution["admin_headers"])
    assert response.status_code == 403
