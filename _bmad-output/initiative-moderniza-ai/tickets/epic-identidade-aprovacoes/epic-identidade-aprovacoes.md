---
type: epic
title: "Identidade e aprovações"
parent: initiative-moderniza-ai
covers: ["CAP-6"]
okrs: []
invariants: ["INV-1", "INV-2", "INV-3", "INV-4", "INV-7", "INV-15", "INV-19", "INV-28", "INV-29", "INV-30"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: ["epic-orquestrador-painel-custos"]
refined: false
risk: medium
---

# Identidade e aprovações

## Description

Dupla aprovação da Descoberta, relatório de custo, aprovação do fim da Construção e Testes, confirmação de deploy e aceite com checklist (AD-4, AD-11). Escopo e requisitos de origem: E03 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md).

## Outcome

A Construção e Testes só inicia com as duas aprovações registradas.

## Invariants

- **INV-1 — Dupla aprovação:** IF a Descoberta não tem a aprovação do Tech Lead e a do Arquiteto, THEN o orquestrador shall bloquear o início da Construção e Testes.
- **INV-2 — Registro da aprovação:** A plataforma shall registrar, em cada aprovação, quem aprovou, o papel (Tech Lead, Arquiteto ou Gestor), a data e a hora.
- **INV-3 — Mesma pessoa:** A plataforma shall aceitar que uma mesma pessoa dê a aprovação do Tech Lead e a do Arquiteto, registradas separadamente.
- **INV-4 — Aceite de modernizado:** A plataforma shall marcar uma execução como modernizada somente após o aceite do Tech Lead, mesmo quando ele aprovou a arquitetura.
- **INV-7 — Deploy confirmado:** A plataforma shall iniciar o deploy somente após confirmação explícita do Tech Lead.
- **INV-15 — Relatório de custo:** IF o custo estimado de tokens de IA passa de R$ 200,00, THEN a plataforma shall incluir o relatório de custo no pedido de aprovação antes da Construção e Testes.
- **INV-19 — Aprovação da construção:** A plataforma shall exigir a aprovação do Tech Lead para passar da Construção e Testes para a Infraestrutura e Deploy.
- **INV-28 — Aprovação do Gestor:** A plataforma shall aceitar a aprovação do Gestor como a do Tech Lead ou a do Arquiteto na dupla aprovação da Descoberta.
- **INV-29 — Verificações automáticas do aceite:** IF alguma verificação automática do aceite não passou, THEN a plataforma shall bloquear o aceite, salvo justificativa registrada do Tech Lead.
- **INV-30 — Checklist do Tech Lead:** A plataforma shall exigir que o Tech Lead marque todos os itens do checklist de aceite, com comentário livre opcional, antes de marcar a execução como modernizada.

## Done when

- A Construção e Testes só inicia com as duas aprovações registradas.

## Boundaries

- Non-goal: o que pertence aos outros épicos da iniciativa (ver o Epic map do PRD).

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E03)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map

## Notes

- Decision: 2026-12-09, o login local com os 3 papéis é entregue pelo E01 (AD-11). Este épico usa esse login e entrega as aprovações, o aceite e o checklist.
