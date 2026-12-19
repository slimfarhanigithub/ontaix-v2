"""T-004 public cards advertise only the grants this gateway can serve."""

import httpx
import pytest

from app.config import Settings
from app.main import create_app
from tests.t004.conftest import ONTAIX_AGENT


@pytest.mark.anyio
@pytest.mark.parametrize("filename", ["agent-card.json", "agent.json"])
async def test_default_card_only_offers_client_credentials(filename: str) -> None:
    url = "http://127.0.0.1:8000"
    app = create_app(Settings(_env_file=None, public_url=url), agents=[ONTAIX_AGENT])
    path = f"/a2a/v1/agents/{ONTAIX_AGENT.agent_id}/.well-known/{filename}"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=url) as http:
        response = await http.get(path)

    assert response.status_code == 200
    card = response.json()
    assert set(card["securitySchemes"]) == {"ontaixGateway"}
    gateway = card["securitySchemes"]["ontaixGateway"]
    assert set(gateway["oauth2SecurityScheme"]["flows"]) == {"clientCredentials"}
    assert set(gateway["flows"]) == {"clientCredentials"}
    assert [set(rule["schemes"]) for rule in card["securityRequirements"]] == [{"ontaixGateway"}]
    assert card["security"] == [{"ontaixGateway": []}]
