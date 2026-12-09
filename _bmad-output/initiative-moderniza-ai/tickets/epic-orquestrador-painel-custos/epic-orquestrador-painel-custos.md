---
type: epic
title: "Orquestrador, painel e custos"
parent: initiative-moderniza-ai
covers: ["CAP-2", "CAP-7"]
okrs: []
invariants: ["INV-11", "INV-12"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: ["epic-fundacao-configuracoes-parametros"]
refined: false
risk: high
---

# Orquestrador, painel e custos

## Description

Máquina de estados persistida, fila, log em tempo real, dashboard e custo por agente e projeto (AD-2, AD-9). Escopo e requisitos de origem: E02 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md).

## Outcome

Uma execução simulada passa pelos estados e reinicia sem perder o ponto.

## Invariants

- **INV-11 — Limite de custo:** IF o consumo atinge o limite configurado de tokens ou custo, THEN o orquestrador shall interromper a execução.
- **INV-12 — Histórico completo:** O orquestrador shall persistir cada transição de estado e retomar do último estado após reinício.

## Done when

- Uma execução simulada passa pelos estados e reinicia sem perder o ponto.

## Boundaries

- Non-goal: o que pertence aos outros épicos da iniciativa (ver o Epic map do PRD).

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E02)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map
