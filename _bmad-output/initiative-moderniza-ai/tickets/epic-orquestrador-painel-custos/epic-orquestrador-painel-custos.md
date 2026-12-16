---
type: epic
title: "Orquestrador, painel e custos"
parent: initiative-moderniza-ai
covers: ["CAP-2", "CAP-7"]
okrs: ["OKR-1", "OKR-2", "OKR-3"]
invariants: ["INV-6", "INV-11", "INV-12", "INV-18"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: ["epic-fundacao-configuracoes-parametros"]
refined: true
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

- **INV-6 — Limite de ciclos:** IF os ciclos de correção atingem o limite configurado (padrão 3), THEN o orquestrador shall pausar a execução e pedir intervenção humana.
- **INV-18 — Cobertura mínima:** IF uma cobertura medida fica abaixo do limite configurado, THEN o orquestrador shall impedir o pedido de aprovação da Construção e Testes.

## Done when

- Uma execução simulada passa pelos estados e reinicia sem perder o ponto.

## Requirements

- **E02-REQ-01 — Criar projeto e execução:** WHEN o Tech Lead cria um projeto com repositório, stack alvo e volumetria, a plataforma shall criar a execução no estado "descobrindo".
- **E02-REQ-02 — Transições e histórico (INV-12):** WHEN o orquestrador muda o estado de uma execução, a plataforma shall gravar um evento com estado anterior, novo estado e data e hora.
- **E02-REQ-02 — Quem muda o estado:** IF outro componente tenta mudar o estado de uma execução, THEN a plataforma shall recusar a mudança.
- **E02-REQ-03 — Retomada (INV-12):** WHEN o worker reinicia, o orquestrador shall retomar cada execução do último estado gravado, sem repetir passo concluído.
- **E02-REQ-04 — Execução simulada:** WHEN o Tech Lead inicia uma execução simulada, o orquestrador shall percorrer todos os estados sem chamar o Bedrock.
- **E02-REQ-05 — Limite de ciclos de correção:** IF os ciclos de correção de uma execução atingem o limite vigente, THEN o orquestrador shall pausar a execução e pedir intervenção do Tech Lead.
- **E02-REQ-06 — Cancelamento:** WHEN o Tech Lead cancela uma execução, a plataforma shall movê-la para "cancelada" e não executar mais passos dela.
- **E02-REQ-07 — Falha do Bedrock:** IF uma chamada ao Bedrock falha, THEN o orquestrador shall tentar de novo com espera crescente e, esgotadas as tentativas, pausar a execução.
- **E02-REQ-08 — Versões fixadas por execução (OKR-1) (OKR-2) (OKR-3):** WHEN uma execução inicia, o orquestrador shall registrar as versões vigentes dos parâmetros e das configurações dos agentes.
- **E02-REQ-08 — Só as versões fixadas:** WHILE a execução está em curso, o orquestrador shall usar só as versões registradas ao iniciar.
- **E02-REQ-09 — Consumo por chamada:** WHEN um agente chama o modelo, o orquestrador shall gravar os tokens, o preço vigente e o custo em R$, por agente e por projeto.
- **E02-REQ-10 — Limite de tokens e custo (INV-11):** IF o consumo atinge um limite de tokens ou de custo, da execução ou do agente, THEN o orquestrador shall interromper a execução.
- **E02-REQ-10 — Motivo da interrupção:** WHEN o orquestrador interrompe uma execução por limite, a plataforma shall registrar qual limite foi atingido.
- **E02-REQ-11 — Metas de cobertura (INV-18) (OKR-1) (OKR-2) (OKR-3):** IF uma cobertura medida está abaixo do piso vigente fixado na execução, THEN o orquestrador shall impedir a passagem para "aguardando aprovação".
- **E02-REQ-12 — Log ao vivo:** WHEN a execução registra um evento, o log shall mostrá-lo sem recarregar a página, com os segredos mascarados.
- **E02-REQ-13 — Dashboard:** WHEN um usuário abre o dashboard, a plataforma shall listar os projetos e as execuções com estado, etapa e custo acumulado.
- **E02-REQ-14 — Histórico e custos:** WHEN um usuário abre uma execução, a plataforma shall mostrar o histórico de transições e os tokens e o custo por agente e por projeto.

## Boundaries

- Non-goal: o que pertence aos outros épicos da iniciativa (ver o Epic map do PRD).
- Non-goal: o conteúdo real dos agentes (Descoberta no E04, Construção e Testes no E05); aqui a execução é conduzida e simulada.
- Non-goal: as aprovações, o relatório de custo acima de R$ 200 e o aceite são do E03. O E02 só expõe o custo acumulado.
- Quem vê e quem age: os três papéis veem o painel e os custos; só o Tech Lead cria, cancela e retoma execuções.

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E02)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map

## Notes

- Decision: 2026-12-16, o E02 aplica os limites de tokens e custo e fixa as versões dos parâmetros por execução (reconciliação do E01, ações 1 e 2 da retrospectiva). O E04 roda antes, com o registro de execução mínimo do PRD e um teto simples de tokens e custo por execução (decisão do dono do produto); o E02 generaliza esse teto.
- Decision: 2026-12-16, o épico não passa por UX nem por arquitetura própria: o protótipo já tem o dashboard e a história 2.1 define o formato do evento de estado no plano (ofertas recusadas pelo dono do produto, por velocidade).
- Decision: 2026-12-16, fatiamento em 3 histórias: 2.1 execução simulada que sobrevive a reinício, 2.2 custos e limites aplicados, 2.3 painel.
- Assumption: 2026-12-16, os três papéis veem o painel e os custos; só o Tech Lead cria, cancela e retoma execuções.
- Assumption: 2026-12-16, o relatório de custo acima de R$ 200 é do E03.
- Open question: valores dos limites de ciclos e de tentativas do Bedrock; vêm de parâmetros vigentes (padrões a fixar no plano da 2.1; dono: Tech Lead).
