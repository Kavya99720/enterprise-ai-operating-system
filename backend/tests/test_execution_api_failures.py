from app.services import execution_service


def create_agent_and_task(client, agent_name):
    agent = client.post(
        "/api/v1/agents",
        json={
            "name": agent_name,
            "role": "executor",
            "capabilities": "testing",
        },
    ).json()

    task = client.post(
        "/api/v1/tasks",
        json={
            "title": "Failing task",
            "description": "This run will fail",
            "agent_id": agent["id"],
        },
    ).json()

    return agent, task


def test_failed_execution_returns_500_with_the_execution_record(
    client, monkeypatch
):
    def failing(agent, task, prompt=None):
        raise RuntimeError("internal detail that must not leak")

    monkeypatch.setattr(execution_service, "run_agent", failing)

    agent, task = create_agent_and_task(client, "Failure Agent A")

    response = client.post(f"/api/v1/execution/tasks/{task['id']}")

    assert response.status_code == 500

    body = response.json()
    assert body["success"] is False
    assert body["status"] == "failed"
    assert body["execution_id"] is not None
    assert body["task_id"] == task["id"]
    assert "internal detail" not in body["result"]

    stored = client.get(f"/api/v1/execution/{body['execution_id']}").json()
    assert stored["status"] == "failed"
    assert "internal detail" not in stored["result"]


def test_failed_execution_can_be_retried_up_to_the_limit(
    client, monkeypatch
):
    def failing(agent, task, prompt=None):
        raise RuntimeError("boom")

    monkeypatch.setattr(execution_service, "run_agent", failing)

    agent, task = create_agent_and_task(client, "Failure Agent B")

    first = client.post(f"/api/v1/execution/tasks/{task['id']}")
    assert first.status_code == 500

    execution_id = first.json()["execution_id"]

    for _ in range(3):
        retry = client.post(f"/api/v1/execution/{execution_id}/retry")
        assert retry.status_code == 500
        execution_id = retry.json()["execution_id"]

    over_limit = client.post(f"/api/v1/execution/{execution_id}/retry")

    assert over_limit.status_code == 400
    assert "Retry limit reached" in over_limit.json()["detail"]


def test_successful_run_returns_sources_field(client, monkeypatch):
    monkeypatch.setattr(
        execution_service,
        "run_agent",
        lambda agent, task, prompt=None: "ok",
    )

    agent, task = create_agent_and_task(client, "Success Agent C")

    response = client.post(f"/api/v1/execution/tasks/{task['id']}")

    assert response.status_code == 201
    assert response.json()["sources"] == []
