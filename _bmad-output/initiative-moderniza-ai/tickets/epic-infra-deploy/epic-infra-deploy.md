---
type: epic
title: "Infraestrutura e deploy"
parent: initiative-moderniza-ai
covers: ["CAP-5"]
okrs: []
invariants: ["INV-7", "INV-8", "INV-20", "INV-25"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: ["epic-construcao-e-testes"]
refined: false
risk: high
---

# Infraestrutura e deploy

## Description

Terraform gerado, plano com custo, confirmação do Tech Lead, deploy em homologação, testes pós-deploy e botão de destruir (AD-5, AD-7). Escopo e requisitos de origem: E06 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md).

## Outcome

A aplicação responde na URL de homologação.

## Invariants

- **INV-7 — Deploy confirmado:** A plataforma shall iniciar o deploy somente após confirmação explícita do Tech Lead.
- **INV-8 — Só homologação:** A plataforma shall implantar apenas em ambiente de homologação.
- **INV-20 — Custo AWS informativo:** A plataforma shall mostrar ao Tech Lead a estimativa de custo da AWS sem bloquear o avanço.
- **INV-25 — Ambientes separados:** A plataforma shall usar, em homologação, um banco do ambiente de homologação, nunca o banco de produção.

## Done when

- A aplicação responde na URL de homologação.

## Boundaries

- Non-goal: o que pertence aos outros épicos da iniciativa (ver o Epic map do PRD).

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E06)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map
