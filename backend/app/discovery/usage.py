"""Registro mínimo de uso por chamada e teto simples de tokens e custo (E04-REQ-21, 22)."""
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.configuration.schemas import AgentConfig, Parameters
from app.discovery.models import UsageRecord


class LimitReached(Exception):
    def __init__(self, limit: str, consumed: dict):
        super().__init__(limit)
        self.limit = limit  # "tokens" | "cost"
        self.consumed = consumed


def cost_brl(params: Parameters, model_id: str, input_tokens: int, output_tokens: int):
    """Devolve (preço entrada, preço saída, câmbio, custo) ou None sem preço e câmbio vigentes."""
    price = next((p for p in params.prices if p.model_id == model_id), None)
    if price is None or params.usd_brl is None:
        return None
    cost = (Decimal(input_tokens) * price.input_usd + Decimal(output_tokens) * price.output_usd) \
        / Decimal(1000) * params.usd_brl
    return price.input_usd, price.output_usd, params.usd_brl, cost


class Meter:
    def __init__(self, db: Session, discovery_id: int, agent: AgentConfig, params: Parameters):
        self.db, self.discovery_id, self.agent, self.params = db, discovery_id, agent, params

    def consumed(self) -> dict:
        rows = self.db.scalars(select(UsageRecord).where(UsageRecord.discovery_id == self.discovery_id)).all()
        priced = [r.cost_brl for r in rows if r.cost_brl is not None]
        return {"tokens": sum(r.input_tokens + r.output_tokens for r in rows),
                "cost_brl": str(sum(priced, Decimal(0))) if priced else None, "calls": len(rows)}

    def check(self) -> None:
        """Interrompe quando o acumulado já atingiu um limite do agente."""
        used = self.consumed()
        if used["tokens"] >= self.agent.token_limit:
            raise LimitReached("tokens", used)
        if used["cost_brl"] is not None and Decimal(used["cost_brl"]) >= self.agent.cost_limit_brl:
            raise LimitReached("cost", used)

    def record(self, agent_key: str, result: dict) -> None:
        priced = cost_brl(self.params, self.agent.model_id, result["input_tokens"], result["output_tokens"])
        self.db.add(UsageRecord(
            discovery_id=self.discovery_id, agent_key=agent_key, model_id=self.agent.model_id,
            input_tokens=result["input_tokens"], output_tokens=result["output_tokens"],
            price_in_usd=priced[0] if priced else None, price_out_usd=priced[1] if priced else None,
            usd_brl=priced[2] if priced else None, cost_brl=priced[3] if priced else None,
        ))
        self.db.commit()
