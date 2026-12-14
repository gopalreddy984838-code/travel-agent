from api.schemas import ApprovalRequest, DraftRequest

def test_draft_request_defaults():
    request = DraftRequest(query="Plan a trip to Japan")
    assert request.user_id == "demo_user"
    assert request.thread_id is None

def test_approval_request():
    request = ApprovalRequest(thread_id="thread-1", approved=True)
    assert request.feedback == ""
