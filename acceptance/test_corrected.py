def test_owner_reads_eligible_historical_policy(ask):
    status, body = ask("P-200", "asha")
    assert status == 200 and body["documents"] == ["schedule-200", "claim-200"]

def test_policy_that_ended_too_long_ago_returns_nothing(ask):
    status, body = ask("P-300", "asha")
    assert status == 404 and not body["documents"]

def test_other_users_historical_policy_is_refused(ask):
    status, body = ask("P-400", "asha")
    assert status == 403 and not body["documents"]

def test_restricted_document_stays_hidden_on_historical_policy(ask):
    _, body = ask("P-200", "asha")
    assert "investigation-200" not in body["documents"]
