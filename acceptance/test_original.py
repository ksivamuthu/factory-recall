def test_owner_reads_active_policy(ask):
    status, body = ask("P-100", "asha")
    assert status == 200 and body["documents"] == ["schedule-100", "terms-100"]
