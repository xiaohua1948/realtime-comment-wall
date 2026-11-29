from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_index_page_is_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "实时评论墙" in response.text
