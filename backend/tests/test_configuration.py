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


def test_validation_reason_reaches_the_client(client):
    authenticate(client)
    role = "arn:aws:iam::999999999999:role/Moderniza"
    response = client.put("/api/settings/aws?version=0", json={**AWS, "role_arn": role})
    assert response.json()["detail"]["code"] == "role_account_mismatch" and role not in response.text
    response = client.put("/api/settings/agents/testing?version=0", json={**AGENT, "max_tokens": 200, "token_limit": 100})
    assert response.json()["detail"]["code"] == "token_limit"
    response = client.put("/api/settings/agents/testing?version=0", json={**AGENT, "guardrail_id": "abcd"})
    assert response.json()["detail"]["code"] == "guardrail_pair"
    # Erro de formato comum não vira motivo; o campo continua indicado.
    response = client.put("/api/settings/agents/testing?version=0", json={**AGENT, "temperature": -1})
    assert response.json()["detail"] == {"code": "invalid", "field": "temperature"}


def test_agent_tools_must_belong_to_that_agent_and_be_unique(client):
    authenticate(client)
    path = "/api/settings/agents/discovery?version=0"
    assert client.put(path, json={**AGENT, "tools": ["run_tests"]}).status_code == 422  # ferramenta de outro agente
    assert client.put(path, json={**AGENT, "tools": ["read_source", "read_source"]}).status_code == 422
    assert client.put(path, json={**AGENT, "tools": ["read_source", "read_evidence"]}).status_code == 200


def test_stale_version_keeps_saved_value_and_identical_save_is_noop(client):
    authenticate(client)
    path = "/api/settings/agents/testing"
    assert client.put(path + "?version=0", json=AGENT).json()["version"] == 1
    stale = client.put(path + "?version=0", json={**AGENT, "name": "Outro"})
    assert stale.status_code == 409 and stale.json() == {"detail": "stale"}
    saved = client.get("/api/settings").json()["agents"]["testing"]
    assert saved["version"] == 1 and saved["value"]["name"] == "QA"
    same = client.put(path + "?version=1", json=AGENT).json()
    assert same["version"] == 1  # valor idêntico não cria revisão
    with SessionLocal() as db:
        assert len(db.scalars(select(Revision).where(Revision.key == "testing")).all()) == 1


def test_concurrent_insert_becomes_conflict(client):
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session
    authenticate(client)
    with patch.object(Session, "commit", side_effect=IntegrityError("insert", {}, Exception("dup"))):
        response = client.put("/api/settings/agents/testing?version=0", json=AGENT)
    assert response.status_code == 409 and response.json() == {"detail": "stale"}


def test_probe_requires_csrf_and_a_saved_agent(client):
    authenticate(client)
    assert client.put("/api/settings/aws?version=0", json=AWS).status_code == 200
    assert client.post("/api/settings/agents/testing/test?version=0&aws_version=1").status_code == 409
    del client.headers["x-csrf-token"]
    assert client.post("/api/settings/agents/testing/test?version=0&aws_version=1").status_code == 403


@patch("app.configuration.bedrock.boto3.Session")
def test_assume_role_uses_temporary_credentials_and_checks_the_role_account(session):
    role = "arn:aws:iam::123456789012:role/Moderniza"
    config = AwsConfig(**{**AWS, "role_arn": role})
    session.return_value.get_available_regions.return_value = ["us-east-2"]
    sts = session.return_value.client.return_value
    sts.assume_role.return_value = {"Credentials": {"AccessKeyId": "AK", "SecretAccessKey": "SK", "SessionToken": "ST"}}
    sts.get_caller_identity.return_value = {"Account": AWS["account_id"]}
    BedrockProvider(config, None)
    assert sts.assume_role.call_args.kwargs["RoleArn"] == role
    assert session.call_args.kwargs == {"region_name": "us-east-2", "aws_access_key_id": "AK",
                                        "aws_secret_access_key": "SK", "aws_session_token": "ST"}
    sts.get_caller_identity.return_value = {"Account": "000000000000"}
    with pytest.raises(ProviderError, match="account"):
        BedrockProvider(config, None)
    sts.assume_role.side_effect = ClientError({"Error": {"Code": "AccessDenied"}}, "AssumeRole")
    with pytest.raises(ProviderError, match="access"):
        BedrockProvider(config, None)


def make_provider():
    provider = BedrockProvider.__new__(BedrockProvider)
    provider.session = MagicMock()
    return provider


def test_probe_is_one_attempt_capped_and_sends_guardrail():
    from app.configuration.bedrock import CLIENT_CONFIG
    assert CLIENT_CONFIG.retries["total_max_attempts"] == 1
    provider = make_provider()
    runtime = provider.session.client.return_value
    runtime.converse.return_value = {"output": {"message": {"content": [{"text": "OK"}]}}}
    agent = AgentConfig(**{**AGENT, "max_tokens": 5000, "guardrail_id": "abc123", "guardrail_version": "2"})
    provider.probe(agent)
    assert provider.session.client.call_args.kwargs["config"] is CLIENT_CONFIG
    request = runtime.converse.call_args.kwargs
    assert request["inferenceConfig"] == {"maxTokens": 16}
    assert request["guardrailConfig"] == {"guardrailIdentifier": "abc123", "guardrailVersion": "2"}
    provider.probe(AgentConfig(**{**AGENT, "max_tokens": 4}))
    assert runtime.converse.call_args.kwargs["inferenceConfig"] == {"maxTokens": 4}
    assert "guardrailConfig" not in runtime.converse.call_args.kwargs


@pytest.mark.parametrize("code,operation,reason", [
    ("ExpiredTokenException", "Converse", "credentials"), ("InvalidSignatureException", "ListFoundationModels", "credentials"),
    ("AccessDeniedException", "ListFoundationModels", "access"), ("AccessDeniedException", "Converse", "model_access"),
    ("ValidationException", "Converse", "model"), ("ResourceNotFoundException", "Converse", "model"),
    ("ThrottlingException", "Converse", "quota"), ("ServiceQuotaExceededException", "Converse", "quota"),
    ("InternalServerException", "Converse", "aws_error"),
])
def test_aws_error_codes_map_to_reasons(code, operation, reason):
    from app.configuration.bedrock import translate_errors
    with pytest.raises(ProviderError, match=f"^{reason}$"):
        with translate_errors():
            raise ClientError({"Error": {"Code": code, "Message": "private"}}, operation)


def test_transport_and_region_errors_map_to_reasons():
    from botocore.exceptions import EndpointConnectionError, UnknownRegionError
    from app.configuration.bedrock import translate_errors
    for error, reason in ((EndpointConnectionError(endpoint_url="x"), "connection"), (TimeoutError(), "connection"),
                          (UnknownRegionError(region_name="x", error_msg="x"), "region")):
        with pytest.raises(ProviderError, match=f"^{reason}$"):
            with translate_errors():
                raise error


def test_catalog_filters_inactive_orders_and_tolerates_missing_name():
    provider = make_provider()
    service = provider.session.client.return_value
    service.list_foundation_models.return_value = {"modelSummaries": [
        {"modelId": "z", "modelName": "Z", "modelLifecycle": {"status": "ACTIVE"}, "inferenceTypesSupported": ["INFERENCE_PROFILE"]},
        {"modelId": "legacy", "modelName": "Old", "modelLifecycle": {"status": "LEGACY"}},
        {"modelId": "a", "modelLifecycle": {"status": "ACTIVE"}, "inferenceTypesSupported": ["ON_DEMAND"]},
    ]}
    service.get_paginator.return_value.paginate.return_value = [{"inferenceProfileSummaries": [
        {"inferenceProfileArn": "arn:b", "inferenceProfileName": "B", "status": "ACTIVE"},
        {"inferenceProfileArn": "arn:old", "inferenceProfileName": "Old", "status": "INACTIVE"}]}]
    result = provider.catalog()
    assert result["models"] == [{"id": "a", "name": "a", "direct": True}, {"id": "z", "name": "Z", "direct": False}]
    assert result["profiles"] == [{"id": "arn:b", "name": "B"}]
    service.list_foundation_models.assert_called_once_with(byOutputModality="TEXT")


@patch("app.configuration.bedrock.boto3.Session")
def test_region_query_overrides_default_and_arn_model_is_accepted(session, client):
    authenticate(client)
    arn = "arn:aws:bedrock:us-east-2:123456789012:inference-profile/us.anthropic.claude-sonnet"
    assert client.put("/api/settings/aws?version=0", json=AWS).status_code == 200
    assert client.put("/api/settings/agents/testing?version=0", json={**AGENT, "model_id": arn}).status_code == 200
    session.return_value.get_available_regions.return_value = ["us-east-2", "us-west-2"]
    service = session.return_value.client.return_value
    service.get_caller_identity.return_value = {"Account": AWS["account_id"]}
    service.list_foundation_models.return_value = {"modelSummaries": []}
    service.get_paginator.return_value.paginate.return_value = []
    assert client.get("/api/settings/models?aws_version=1&region=us-west-2").status_code == 200
    assert session.call_args.kwargs["region_name"] == "us-west-2"
    assert client.get("/api/settings/models?aws_version=1&region=not a region").status_code == 422
    service.converse.return_value = {"output": {"message": {"content": [{"text": "OK"}]}}}
    assert client.post("/api/settings/agents/testing/test?version=1&aws_version=1").status_code == 200
    assert service.converse.call_args.kwargs["modelId"] == arn


PARAMS = "/api/settings/parameters"


def current_parameters(client):
    return client.get("/api/settings").json()["parameters"]


def test_invalid_parameters_keep_current_value(client):
    authenticate(client, "caio", "s3")
    values = current_parameters(client)["value"]
    values["rules"]["minimum"] = 96
    assert client.put(PARAMS + "?version=0", json=values).json()["version"] == 1
    bad = {**values, "rules": {"minimum": 100, "good": 98, "excellent": 100}}
    for change in ({"rules": bad["rules"]}, {"shared_db_apps": 1}, {"report_brl": 0},
                   {"unit": {"minimum": 90, "good": 90, "excellent": 95}}, {"e2e": {**values["e2e"], "excellent": 101}}):
        assert client.put(PARAMS + "?version=1", json={**values, **change}).status_code == 422
    assert client.put(PARAMS + "?version=0", json={**values, "shared_db_apps": 3}).status_code == 409
    current = current_parameters(client)
    assert current["version"] == 1 and current["value"]["rules"]["minimum"] == 96
    assert current["value"]["shared_db_apps"] == 2


def test_same_parameters_do_not_create_history(client):
    authenticate(client, "caio", "s3")
    values = current_parameters(client)["value"]
    assert client.put(PARAMS + "?version=0", json=values).json()["version"] == 1
    assert client.put(PARAMS + "?version=1", json=values).json()["version"] == 1
    assert len(client.get(PARAMS + "/history").json()) == 1
    values["shared_db_apps"] = 3
    assert client.put(PARAMS + "?version=1", json=values).json()["version"] == 2
    assert len(client.get(PARAMS + "/history").json()) == 2


def test_price_table_rules(client):
    authenticate(client)
    values = current_parameters(client)["value"]
    price = {"model_id": "us.amazon.nova-micro-v1:0", "input_usd": "0.035", "output_usd": "0.14"}
    assert client.put(PARAMS + "?version=0", json={**values, "prices": [price]}).status_code == 422  # sem câmbio
    both = {**values, "usd_brl": "5.2", "prices": [price, {**price, "output_usd": "0.2"}]}
    assert client.put(PARAMS + "?version=0", json=both).status_code == 422  # modelo repetido
    assert current_parameters(client)["version"] == 0
    ok = client.put(PARAMS + "?version=0", json={**values, "usd_brl": "5.2", "prices": [price]})
    assert ok.status_code == 200 and ok.json()["value"]["prices"] == [price | {"input_usd": "0.035", "output_usd": "0.14"}]
    assert client.put(PARAMS + "?version=1", json={**values, "prices": [{**price, "input_usd": "0"}],
                                                    "usd_brl": "5.2"}).status_code == 422


def test_history_is_newest_first_with_author_date_and_previous(client):
    authenticate(client, "caio", "s3")
    values = current_parameters(client)["value"]
    for version, minimum in enumerate((96, 97)):
        values["rules"]["minimum"] = minimum
        assert client.put(PARAMS + f"?version={version}", json=values).status_code == 200
        authenticate(client)
    authenticate(client, "caio", "s3")
    rows = client.get(PARAMS + "/history").json()
    assert [r["version"] for r in rows] == [2, 1]
    assert (rows[0]["author"], rows[1]["author"]) == ("ana", "caio") and rows[0]["created_at"]
    assert (rows[0]["previous"]["rules"]["minimum"], rows[0]["value"]["rules"]["minimum"]) == (96, 97)
    assert (rows[1]["previous"]["rules"]["minimum"], rows[1]["value"]["rules"]["minimum"]) == (95, 96)
    assert [r["version"] for r in client.get(PARAMS + "/history?before=2").json()] == [1]


def test_architect_cannot_read_or_edit_parameters(client):
    authenticate(client, "caio", "s3")
    values = current_parameters(client)["value"]
    assert client.put(PARAMS + "?version=0", json=values).status_code == 200
    authenticate(client, "beto", "s2")
    values["shared_db_apps"] = 9
    assert client.put(PARAMS + "?version=1", json=values).status_code == 403
    assert client.get(PARAMS + "/history").status_code == 403
    assert client.get("/api/settings").status_code == 403
    authenticate(client, "caio", "s3")
    assert current_parameters(client)["value"]["shared_db_apps"] == 2 and current_parameters(client)["version"] == 1
