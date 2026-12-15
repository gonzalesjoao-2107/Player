from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError, ProfileNotFound
from sqlalchemy import select

from app.configuration.bedrock import BedrockProvider, ProviderError
from app.configuration.models import Revision
from app.configuration.schemas import AgentConfig, AwsConfig
from app.db import SessionLocal

AWS = {"region": "us-east-2", "profile": "team", "account_id": "123456789012"}
AGENT = {"name": "QA", "description": "Verifica contratos", "model_id": "sample.model",
         "system_prompt": "instruções internas", "cost_limit_brl": "10", "tools": ["run_tests"]}


def authenticate(client, user="ana", password="s1"):
    response = client.post("/api/auth/login", json={"username": user, "password": password})
    client.headers["x-csrf-token"] = response.json()["csrf_token"]


def test_roles_and_csrf(client):
    assert client.get("/api/settings").status_code == 401
    authenticate(client, "beto", "s2")
    assert client.get("/api/settings").status_code == 403
    assert client.put("/api/settings/parameters?version=0", json={}).status_code == 403
    authenticate(client, "caio", "s3")
    assert list(client.get("/api/settings").json()) == ["parameters"]
    assert client.put("/api/settings/aws?version=0", json=AWS).status_code == 403
    assert client.put("/api/settings/agents/testing?version=0", json=AGENT).status_code == 403
    assert client.get("/api/settings/models?aws_version=0").status_code == 403
    assert client.post("/api/settings/agents/testing/test?version=1&aws_version=1").status_code == 403
    authenticate(client)
    del client.headers["x-csrf-token"]
    assert client.put("/api/settings/aws?version=0", json=AWS).status_code == 403


def test_no_credentials_or_disallowed_tools(client):
    authenticate(client)
    secret = "do-not-store-or-reflect"
    response = client.put("/api/settings/aws?version=0", json={**AWS, "secret_access_key": secret})
    assert response.status_code == 422 and secret not in response.text
    assert client.get("/api/settings").json()["aws"]["value"] is None
    with SessionLocal() as db:
        assert not db.scalar(select(Revision))
    for change in ({"tools": ["apply"]}, {"temperature": -1}, {"guardrail_id": "abcd"},
                   {"max_tokens": 200, "token_limit": 100}, {"cost_limit_brl": 0}):
        assert client.put("/api/settings/agents/testing?version=0", json={**AGENT, **change}).status_code == 422
    assert client.put("/api/settings/agents/other?version=0", json=AGENT).status_code == 422


def test_all_agents_defaults_and_version_conflict(client):
    authenticate(client)
    data = client.get("/api/settings").json()
    assert set(data["agents"]) == {"discovery", "coding", "testing", "infra"}
    for key, agent in data["agents"].items():
        path = f"/api/settings/agents/{key}"
        values = {**AGENT, **agent["defaults"], "system_prompt": "new"}
        assert client.put(path + "?version=0", json=values).json()["version"] == 1
        assert client.put(path + "?version=0", json=values).status_code == 409
        saved = client.get("/api/settings").json()["agents"][key]
        assert saved["value"]["system_prompt"] == "new"
        assert saved["defaults"] == agent["defaults"]


def test_parameter_history_and_validation(client):
    authenticate(client, "caio", "s3")
    path = "/api/settings/parameters"
    values = client.get("/api/settings").json()["parameters"]["value"]
    assert values["rules"]["minimum"] == 95
    values["rules"]["minimum"] = 96
    values["prices"] = [{"model_id": "test", "input_usd": "0.00012345", "output_usd": "0.2"}]
    assert client.put(path + "?version=0", json=values).status_code == 422
    values["usd_brl"] = "5.1"
    assert client.put(path + "?version=0", json=values).json()["version"] == 1
    values["rules"]["minimum"] = 100
    assert client.put(path + "?version=1", json=values).status_code == 422
    values["rules"]["minimum"] = 94
    authenticate(client)
    assert client.put(path + "?version=1", json=values).json()["version"] == 2
    latest, first = client.get(path + "/history").json()
    assert first["author"] == "caio" and latest["author"] == "ana"
    assert first["previous"]["rules"]["minimum"] == 95
    assert latest["previous"]["rules"]["minimum"] == 96
    assert latest["value"]["prices"][0]["input_usd"] == "0.00012345"


@patch("app.configuration.bedrock.boto3.Session")
def test_saved_config_catalog_and_probe(session, client):
    authenticate(client)
    assert client.get("/api/settings/models?aws_version=0").status_code == 409
    assert client.put("/api/settings/aws?version=0", json=AWS).status_code == 200
    assert client.put("/api/settings/agents/testing?version=0", json=AGENT).status_code == 200
    service = session.return_value.client.return_value
    session.return_value.get_available_regions.return_value = ["us-east-2"]
    service.get_caller_identity.return_value = {"Account": AWS["account_id"]}
    service.list_foundation_models.return_value = {"modelSummaries": [
        {"modelId": "a", "modelName": "A", "modelLifecycle": {"status": "ACTIVE"},
         "inferenceTypesSupported": ["ON_DEMAND"]}]}
    service.get_paginator.return_value.paginate.return_value = [
        {"inferenceProfileSummaries": []},
        {"inferenceProfileSummaries": [{"inferenceProfileArn": "arn:p", "inferenceProfileName": "Profile",
                                       "status": "ACTIVE"}]}]
    result = client.get("/api/settings/models?aws_version=1").json()
    assert result["profiles"][0]["id"] == "arn:p" and result["models"][0]["direct"]
    url = "/api/settings/agents/testing/test?version=1&aws_version="
    assert client.post(url + "0").status_code == 409
    service.converse.assert_not_called()
    service.converse.return_value = {"output": {"message": {"content": [{"text": "OK"}]}},
                                     "usage": {"inputTokens": 8, "outputTokens": 1}}
    result = client.post(url + "1").json()
    assert result["response"] == "OK" and result["latency_ms"] >= 0 and result["input_tokens"] == 8
    service.converse.assert_called_once_with(
        modelId="sample.model", messages=[{"role": "user", "content": [{"text": "Responda apenas OK"}]}],
        inferenceConfig={"maxTokens": 16})
    service.converse.side_effect = ClientError({"Error": {"Code": "AccessDeniedException",
                                                          "Message": "private"}}, "Converse")
    response = client.post(url + "1")
    assert response.status_code == 502 and response.json() == {"detail": "model_access"}


@patch("app.configuration.bedrock.boto3.Session")
def test_account_region_and_credentials(session):
    config = AwsConfig(**AWS)
    session.return_value.get_available_regions.return_value = []
    with pytest.raises(ProviderError, match="region"):
        BedrockProvider(config, "xx-north-1")
    session.return_value.get_available_regions.return_value = ["us-east-2"]
    session.return_value.client.return_value.get_caller_identity.return_value = {"Account": "000000000000"}
    with pytest.raises(ProviderError, match="account"):
        BedrockProvider(config, None)
    session.side_effect = ProfileNotFound(profile="team")
    with pytest.raises(ProviderError, match="credentials"):
        BedrockProvider(config, None)


@patch("boto3.session.Session.client")
def test_region_with_real_sdk_metadata(client_factory):
    client_factory.return_value.get_caller_identity.return_value = {"Account": AWS["account_id"]}
    config = AwsConfig(**{**AWS, "profile": ""})
    assert BedrockProvider(config, None).session.region_name == "us-east-2"
    with pytest.raises(ProviderError, match="region"):
        BedrockProvider(config, "xx-invalid-1")


def test_guardrail_response_is_not_success():
    provider = BedrockProvider.__new__(BedrockProvider)
    provider.session = MagicMock()
    provider.session.client.return_value.converse.return_value = {"stopReason": "guardrail_intervened"}
    with pytest.raises(ProviderError, match="blocked"):
        provider.probe(AgentConfig(**AGENT))


def test_architect_cannot_write_aws_or_agents(client):
    authenticate(client, "beto", "s2")
    assert client.put("/api/settings/aws?version=0", json=AWS).status_code == 403
    assert client.put("/api/settings/agents/testing?version=0", json=AGENT).status_code == 403
    authenticate(client)
    assert client.get("/api/settings").json()["aws"]["value"] is None


def test_role_from_another_account_is_refused(client):
    authenticate(client)
    role = "arn:aws:iam::999999999999:role/Moderniza"
    response = client.put("/api/settings/aws?version=0", json={**AWS, "role_arn": role})
    assert response.status_code == 422 and role not in response.text
    assert client.get("/api/settings").json()["aws"]["value"] is None


@patch("app.configuration.bedrock.boto3.Session")
def test_other_effective_account_blocks_catalog_and_probe(session, client):
    authenticate(client)
    assert client.put("/api/settings/aws?version=0", json=AWS).status_code == 200
    assert client.put("/api/settings/agents/testing?version=0", json=AGENT).status_code == 200
    service = session.return_value.client.return_value
    session.return_value.get_available_regions.return_value = ["us-east-2"]
    service.get_caller_identity.return_value = {"Account": "000000000000"}
    for response in (client.get("/api/settings/models?aws_version=1"),
                     client.post("/api/settings/agents/testing/test?version=1&aws_version=1")):
        assert response.status_code == 502 and response.json() == {"detail": "account"}
    service.list_foundation_models.assert_not_called()
    service.converse.assert_not_called()
