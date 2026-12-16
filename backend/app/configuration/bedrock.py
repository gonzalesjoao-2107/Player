"""Adaptador para catálogo e diagnóstico do Bedrock. Não envia dados do projeto."""
from contextlib import contextmanager
from time import perf_counter
from typing import Protocol

import boto3
from botocore import exceptions as aws
from botocore.config import Config

from app.configuration.schemas import AgentConfig, AwsConfig

# Um clique = no máximo uma inferência, mesmo em erro de transporte.
CLIENT_CONFIG = Config(connect_timeout=5, read_timeout=30, retries={"total_max_attempts": 1})


# Documentos longos levam mais que o teste de conexão; ainda uma tentativa só.
GENERATION_CONFIG = Config(connect_timeout=5, read_timeout=180, retries={"total_max_attempts": 1})


class ProviderError(Exception):
    pass


class ModelProvider(Protocol):
    def catalog(self) -> dict: ...
    def probe(self, agent: AgentConfig) -> dict: ...
    def converse(self, agent: AgentConfig, system: str, user: str) -> dict: ...


@contextmanager
def translate_errors():
    try:
        yield
    except (aws.InvalidRegionError, aws.UnknownRegionError, aws.ServiceNotInRegionError) as e:
        raise ProviderError("region") from e
    except (aws.NoCredentialsError, aws.PartialCredentialsError, aws.ProfileNotFound,
            aws.CredentialRetrievalError, aws.SSOError, aws.TokenRetrievalError,
            aws.LoginError, aws.InvalidConfigError, aws.ConfigParseError) as e:
        raise ProviderError("credentials") from e
    except aws.ClientError as e:
        code = e.response.get("Error", {}).get("Code")
        if code in {"ExpiredToken", "ExpiredTokenException", "UnrecognizedClientException",
                    "InvalidClientTokenId", "InvalidSignatureException", "SignatureDoesNotMatch"}:
            reason = "credentials"
        elif code in {"AccessDenied", "AccessDeniedException", "UnauthorizedException"}:
            reason = "model_access" if e.operation_name == "Converse" else "access"
        elif code in {"ValidationException", "ResourceNotFoundException", "ModelNotReadyException"}:
            reason = "model"
        elif code in {"ThrottlingException", "ServiceQuotaExceededException"}:
            reason = "quota"
        else:
            reason = "aws_error"
        raise ProviderError(reason) from e
    except (aws.BotoCoreError, OSError) as e:
        raise ProviderError("connection") from e


def _input_tokens(usage: dict) -> int:
    """Soma o que o modelo leu: alguns modelos (ex.: Amazon Ergo) fazem cache automático do prompt
    e informam a entrada em cacheWriteInputTokens/cacheReadInputTokens, deixando inputTokens quase zero."""
    return sum(int(usage.get(key) or 0)
               for key in ("inputTokens", "cacheReadInputTokens", "cacheWriteInputTokens"))


class BedrockProvider:
    def __init__(self, config: AwsConfig, region: str | None):
        region = region or config.region
        with translate_errors():
            session = boto3.Session(profile_name=config.profile or None, region_name=region)
            # O catálogo regional do botocore é indexado por bedrock.
            if region not in session.get_available_regions("bedrock"):
                raise ProviderError("region")
            sts = session.client("sts", config=CLIENT_CONFIG)
            if config.role_arn:
                credentials = sts.assume_role(
                    RoleArn=config.role_arn, RoleSessionName="ModernizaBedrock", DurationSeconds=900,
                )["Credentials"]
                session = boto3.Session(
                    region_name=region, aws_access_key_id=credentials["AccessKeyId"],
                    aws_secret_access_key=credentials["SecretAccessKey"],
                    aws_session_token=credentials["SessionToken"],
                )
                sts = session.client("sts", config=CLIENT_CONFIG)
            if sts.get_caller_identity()["Account"] != config.account_id:
                raise ProviderError("account")
            self.session = session

    def catalog(self) -> dict:
        with translate_errors():
            client = self.session.client("bedrock", config=CLIENT_CONFIG)
            bases = client.list_foundation_models(byOutputModality="TEXT")["modelSummaries"]
            models = [
                {"id": item["modelId"], "name": item.get("modelName", item["modelId"]),
                 "direct": "ON_DEMAND" in item.get("inferenceTypesSupported", [])}
                for item in bases if item.get("modelLifecycle", {}).get("status") == "ACTIVE"
            ]
            profiles = []
            for page in client.get_paginator("list_inference_profiles").paginate():
                for item in page["inferenceProfileSummaries"]:
                    if item["status"] == "ACTIVE":
                        profiles.append({"id": item["inferenceProfileArn"], "name": item["inferenceProfileName"]})
            return {"models": sorted(models, key=lambda m: m["id"]),
                    "profiles": sorted(profiles, key=lambda p: p["name"])}

    def probe(self, agent: AgentConfig) -> dict:
        request = {
            "modelId": agent.model_id,
            "messages": [{"role": "user", "content": [{"text": "Responda apenas OK"}]}],
            "inferenceConfig": {"maxTokens": min(agent.max_tokens, 16)},
        }
        if agent.guardrail_id:
            request["guardrailConfig"] = {
                "guardrailIdentifier": agent.guardrail_id, "guardrailVersion": agent.guardrail_version,
            }
        with translate_errors():
            runtime = self.session.client("bedrock-runtime", config=CLIENT_CONFIG)
            start = perf_counter()
            result = runtime.converse(**request)
            latency = round((perf_counter() - start) * 1000)
        if result.get("stopReason") in {"guardrail_intervened", "content_filtered"}:
            raise ProviderError("blocked")
        blocks = result.get("output", {}).get("message", {}).get("content", [])
        reply = "".join(block.get("text", "") for block in blocks).strip()
        if not reply:
            raise ProviderError("empty_response")
        usage = result.get("usage", {})
        return {"response": reply, "latency_ms": latency,
                "input_tokens": usage.get("inputTokens"), "output_tokens": usage.get("outputTokens")}

    def converse(self, agent: AgentConfig, system: str, user: str) -> dict:
        """Uma chamada de inferência, sem nova tentativa. Devolve texto, tokens e o motivo de parada."""
        request = {
            "modelId": agent.model_id,
            "system": [{"text": system}],
            "messages": [{"role": "user", "content": [{"text": user}]}],
            "inferenceConfig": {"maxTokens": agent.max_tokens},
        }
        if agent.temperature is not None:
            request["inferenceConfig"]["temperature"] = agent.temperature
        if agent.top_p is not None:
            request["inferenceConfig"]["topP"] = agent.top_p
        if agent.guardrail_id:
            request["guardrailConfig"] = {
                "guardrailIdentifier": agent.guardrail_id, "guardrailVersion": agent.guardrail_version,
            }
        with translate_errors():
            runtime = self.session.client("bedrock-runtime", config=GENERATION_CONFIG)
            result = runtime.converse(**request)
        if result.get("stopReason") in {"guardrail_intervened", "content_filtered"}:
            raise ProviderError("blocked")
        blocks = result.get("output", {}).get("message", {}).get("content", [])
        usage = result.get("usage", {})
        return {"text": "".join(block.get("text", "") for block in blocks),
                "input_tokens": _input_tokens(usage),
                "output_tokens": int(usage.get("outputTokens") or 0),
                "stop_reason": result.get("stopReason", "")}
