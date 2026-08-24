from fastapi.testclient import TestClient

from agent_qa.web.app import LAST, create_app


def test_web_home_and_run_suite():
    LAST.clear()
    client = TestClient(create_app())
    home = client.get("/")
    assert home.status_code == 200
    assert "跑全部用例" in home.text
    listed = client.get("/scenarios")
    assert listed.status_code == 200
    assert "query-paid" in listed.text
    detail = client.get("/scenarios/query-paid")
    assert detail.status_code == 200
    assert "允许" in detail.text
    help_page = client.get("/help")
    assert "越权" in help_page.text
    ran = client.post(
        "/run",
        data={"mode": "rule", "max_steps": "10", "scenario_id": ""},
        follow_redirects=True,
    )
    assert ran.status_code == 200
    assert "PASS" in ran.text
    assert LAST.get("payload")
    assert LAST["payload"]["metrics"]["total"] >= 8
