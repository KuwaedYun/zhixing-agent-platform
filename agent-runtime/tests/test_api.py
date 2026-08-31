from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_reports_runtime_mode():
    response = client.get('/health')
    assert response.status_code == 200
    body = response.json()
    assert body['status'] == 'ok'
    assert body['runtime'] in {'langgraph', 'fallback'}


def test_ticket_chat_pauses_before_write_in_fallback_runtime():
    response = client.post('/chat', json={
        'thread_id': 'api-ticket-1',
        'message': '帮我创建一个 VPN 故障工单',
        'user_id': 'demo-user',
        'department': 'IT',
    })
    assert response.status_code == 200
    body = response.json()
    # In CI with LangGraph installed, interrupt state is returned under __interrupt__.
    assert body.get('status') == 'awaiting_approval' or '__interrupt__' in body
