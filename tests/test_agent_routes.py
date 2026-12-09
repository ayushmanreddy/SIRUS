from __future__ import annotations


def test_code_execution_is_disabled_by_default(client):
    response = client.post("/agent/execute_code", json={"code": "print('unsafe')"})
    assert response.status_code == 403
    assert response.json()["detail"] == "Code execution is disabled in this deployment."
