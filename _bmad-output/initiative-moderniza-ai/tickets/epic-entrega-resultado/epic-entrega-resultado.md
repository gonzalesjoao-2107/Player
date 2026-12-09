---
type: epic
title: "Entrega do resultado"
parent: initiative-moderniza-ai
covers: ["CAP-8"]
okrs: []
invariants: ["INV-26"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: ["epic-infra-deploy"]
refined: false
risk: low
---

# Entrega do resultado

## Description

Download (.zip) e push para um novo repositório (AD-10). Escopo e requisitos de origem: E07 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md).

## Outcome

O código e o IaC saem da plataforma.

## Invariants

- **INV-26 — Novo repositório:** A plataforma shall publicar a aplicação modernizada em um novo repositório, sem alterar o repositório legado.

## Done when

- O código e o IaC saem da plataforma.

## Boundaries

- Non-goal: o que pertence aos outros épicos da iniciativa (ver o Epic map do PRD).

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E07)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map
