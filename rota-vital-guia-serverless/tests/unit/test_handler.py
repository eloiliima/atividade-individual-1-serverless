import base64
import json

import pytest

from hello_world import app


@pytest.fixture(autouse=True)
def reset_counter():
    app.contador = 0


def test_lambda_handler_returns_guide():
    body = json.dumps(
        {
            "requisicaoId": "R-001",
            "hospital": "H-Recife",
            "bolsas": ["O-NEG-0142"],
        }
    )
    event = {
        "body": base64.b64encode(body.encode("utf-8")).decode("ascii"),
        "isBase64Encoded": True,
    }

    response = app.lambda_handler(event, None)
    data = json.loads(response["body"])

    assert response["statusCode"] == 201
    assert data == {
        "guia": "G-R-001",
        "hospital": "H-Recife",
        "bolsas": ["O-NEG-0142"],
        "invocacaoNesteAmbiente": 1,
    }


def test_lambda_handler_requires_requisicao_id():
    response = app.lambda_handler({"body": '{"hospital":"H-Caruaru"}'}, None)

    assert response["statusCode"] == 400
    assert json.loads(response["body"]) == {"erro": "requisicaoId obrigatório"}


def test_lambda_handler_simulates_delay(monkeypatch):
    durations = []
    monkeypatch.setattr(app.time, "sleep", durations.append)

    response = app.lambda_handler(
        {"body": '{"requisicaoId":"R-003","demorar":true}'}, None
    )

    assert response["statusCode"] == 201
    assert durations == [5]
