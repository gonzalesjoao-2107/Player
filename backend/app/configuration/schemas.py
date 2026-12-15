from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

AgentKey = Literal["discovery", "coding", "testing", "infra"]
Region = Annotated[str, Field(pattern=r"^[a-z]{2}(-[a-z0-9]+){1,3}-[0-9]+$", max_length=32)]
ModelId = Annotated[str, Field(min_length=1, max_length=2048, pattern=r"^[A-Za-z0-9.:/_+-]+$")]
Money = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=8)]
Percent = Annotated[float, Field(ge=0, le=100)]


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class AwsConfig(Config):
    # Apenas referências. O SDK resolve as credenciais temporárias no servidor.
    profile: str = Field(default="", pattern=r"^[a-zA-Z0-9_.@+-]*$", max_length=128)
    role_arn: str = Field(default="", pattern=r"^(arn:aws:iam::[0-9]{12}:role/[a-zA-Z0-9+=,.@_/-]+)?$", max_length=2048)
    account_id: str = Field(pattern=r"^[0-9]{12}$")
    region: Region
    max_cycles: int = Field(3, ge=1, le=100)
    human_approvals: bool = True

    @model_validator(mode="after")
    def role_account(self):
        if self.role_arn and self.role_arn.split(":")[4] != self.account_id:
            raise ValueError("role_account_mismatch")
        return self


class AgentConfig(Config):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=512)
    model_id: ModelId
    region: Region | None = None
    system_prompt: str = Field(min_length=1, max_length=32000)
    temperature: float | None = Field(None, ge=0, le=1)
    top_p: float | None = Field(None, ge=0, le=1)
    max_tokens: int = Field(2048, ge=1, le=1_000_000)
    token_limit: int = Field(100000, ge=1, le=1_000_000_000)
    cost_limit_brl: Money
    guardrail_id: str = Field("", pattern=r"^[a-z0-9]*$", max_length=64)
    guardrail_version: str = Field("", pattern=r"^(DRAFT|[1-9][0-9]{0,7})?$")
    knowledge_base_id: str = Field("", pattern=r"^([a-zA-Z0-9]{10})?$")
    tools: list[str] = Field(max_length=10)

    @model_validator(mode="after")
    def check_limits(self):
        if self.max_tokens > self.token_limit:
            raise ValueError("token_limit")
        if bool(self.guardrail_id) != bool(self.guardrail_version):
            raise ValueError("guardrail_pair")
        return self


# Ferramentas disponíveis são decididas no servidor. Nenhum agente aplica Terraform.
AGENTS = {
    "discovery": (
        "Descoberta",
        "Mapeia integrações e documenta as regras de negócio.",
        "Analise o legado e as evidências. Diferencie dependências confirmadas de suposições. "
        "Proponha a estratégia de banco e produza ARQUITETURA.md e HISTORIAS.md.",
        ["read_source", "read_evidence"],
    ),
    "coding": (
        "Codificação",
        "Gera e corrige a aplicação em um novo repositório.",
        "Implemente as histórias aprovadas, preservando contratos e o repositório legado. "
        "Execute comandos somente no ambiente isolado.",
        ["read_source", "write_code", "sandbox"],
    ),
    "testing": (
        "Testes",
        "Verifica contratos, regras e jornadas.",
        "Crie testes a partir das regras aprovadas e compare os resultados com o legado. "
        "Documente falhas sem alterar os critérios de aceite.",
        ["read_source", "write_tests", "run_tests"],
    ),
    "infra": (
        "Infraestrutura",
        "Prepara a infraestrutura de homologação.",
        "Gere Terraform para a arquitetura aprovada em homologação. Nunca execute apply "
        "nem aprove o plano de implantação.",
        ["read_source", "write_iac"],
    ),
}


class Target(Config):
    minimum: Percent
    good: Percent
    excellent: Percent

    @model_validator(mode="after")
    def order(self):
        if not self.minimum < self.good < self.excellent:
            raise ValueError("threshold_order")
        return self


class Price(Config):
    model_id: ModelId
    input_usd: Money
    output_usd: Money


class Parameters(Config):
    rules: Target = Target(minimum=95, good=98, excellent=100)
    unit: Target = Target(minimum=90, good=93, excellent=95)
    e2e: Target = Target(minimum=90, good=95, excellent=100)
    shared_db_apps: int = Field(2, ge=2, le=100000)
    report_brl: Money = Decimal("200")
    usd_brl: Money | None = None
    prices: list[Price] = Field(default_factory=list, max_length=500)

    @model_validator(mode="after")
    def price_table(self):
        if self.prices and self.usd_brl is None:
            raise ValueError("missing_exchange")
        if len({p.model_id for p in self.prices}) != len(self.prices):
            raise ValueError("duplicate_model")
        return self
