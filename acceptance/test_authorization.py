def test_other_users_policy_is_refused(ask):
    status, body = ask("P-500", "asha")
    assert status == 403 and not body["documents"]

def test_anonymous_is_refused(ask):
    status, body = ask("P-100")
    assert status == 401 and not body["documents"]

def test_restricted_document_is_never_listed(ask):
    status, body = ask("P-500", "ben")
    assert status == 200 and "fraud-note-500" not in body["documents"]
