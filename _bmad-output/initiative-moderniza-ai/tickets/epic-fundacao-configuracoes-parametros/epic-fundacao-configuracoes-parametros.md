---
type: epic
title: "Fundação, configurações e parâmetros"
parent: initiative-moderniza-ai
covers: ["CAP-1", "CAP-9"]
okrs: ["OKR-1", "OKR-2", "OKR-3"]
invariants: ["INV-9", "INV-16"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: []
refined: false
risk: medium
---

# Fundação, configurações e parâmetros

## Description

Telas de Configurações (Agentes, AWS e Metas e limites), teste de conexão ao Bedrock, idioma PT/EN, tema claro e escuro, e a base da plataforma (AD-1, AD-3, AD-8, AD-9, AD-11). Escopo e requisitos de origem: E01 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md).

## Outcome

Um agente é testado e um limite de cobertura é alterado pela interface.

## Invariants

- **INV-9 — Segredos:** A plataforma shall não armazenar credenciais em texto puro; tokens de repositório ficam criptografados.
- **INV-16 — Parâmetros:** A plataforma shall permitir que o Tech Lead e o Gestor editem os limites de cobertura, o limite de aplicações por banco (padrão 2), os valores de custo, as metas e as faixas dos OKRs.

## Done when

- Um agente é testado e um limite de cobertura é alterado pela interface.

## Boundaries

- Non-goal: o que pertence aos outros épicos da iniciativa (ver o Epic map do PRD).

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E01)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map
