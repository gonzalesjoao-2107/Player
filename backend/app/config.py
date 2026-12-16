from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MODERNIZA_", env_file=".env", extra="ignore")

    database_url: str = "sqlite+pysqlite:///:memory:"
    redis_url: str = "redis://localhost:6379/0"
    session_ttl_minutes: int = 480
    cookie_secure: bool = False
    # formato: usuario:papel:senha;usuario2:papel:senha
    seed_users: str = ""
    # Chave Fernet (base64 de 32 bytes) que cifra tokens de repositório (INV-9).
    secret_key: str = ""
    data_dir: str = "data"
    # Roda a Descoberta na própria requisição, sem fila (desenvolvimento e testes).
    discovery_inline: bool = False
    # Evidências de uso (AD-12): tamanho máximo do CSV e consumidores no resumo.
    evidence_max_mb: int = 20
    evidence_max_consumers: int = 200


def get_settings() -> Settings:
    return Settings()
