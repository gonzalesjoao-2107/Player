---
type: epic
title: "Construção e testes"
parent: initiative-moderniza-ai
covers: ["CAP-4", "CAP-10"]
okrs: ["OKR-1", "OKR-2", "OKR-3", "OKR-4"]
invariants: ["INV-5", "INV-6", "INV-10", "INV-17", "INV-18", "INV-24"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: ["epic-descoberta", "epic-identidade-aprovacoes"]
refined: false
risk: high
---

# Construção e testes

## Description

Sandbox, Agente de Codificação, Agente de Testes, autocorreção com histórico, testes de contrato e feature toggle de banco (AD-5, AD-6, AD-13). Escopo e requisitos de origem: E05 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md).

## Outcome

Uma falha proposital é corrigida no ciclo seguinte e as coberturas passam dos limites.

## Invariants

- **INV-5 — Continuação da falha:** WHEN um agente corrige uma falha, o orquestrador shall entregar a ele o histórico do agente que produziu a falha.
- **INV-6 — Limite de ciclos:** IF os ciclos de correção atingem o limite configurado (padrão 3), THEN o orquestrador shall pausar a execução e pedir intervenção humana.
- **INV-10 — Sandbox:** O Agente de Codificação e o Agente de Testes shall executar comandos somente no sandbox isolado, com lista de comandos permitida.
- **INV-17 — Contratos preservados:** O Agente de Testes shall validar, com testes de contrato, que as APIs modernizadas mantêm a chamada e o retorno usados pelos consumidores mapeados.
- **INV-18 — Cobertura mínima:** IF uma cobertura medida fica abaixo do limite configurado, THEN o orquestrador shall impedir o pedido de aprovação da Construção e Testes. Padrão: regras de negócio acima de 95%, unitários e usabilidade acima de 90%.
- **INV-24 — Feature toggle de banco:** WHERE a estratégia mantém o banco legado, o Agente de Codificação shall implementar uma feature toggle que ajusta a string de conexão em cada ambiente.

## Done when

- Uma falha proposital é corrigida no ciclo seguinte e as coberturas passam dos limites.

## Boundaries

- Non-goal: o que pertence aos outros épicos da iniciativa (ver o Epic map do PRD).

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E05)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map
