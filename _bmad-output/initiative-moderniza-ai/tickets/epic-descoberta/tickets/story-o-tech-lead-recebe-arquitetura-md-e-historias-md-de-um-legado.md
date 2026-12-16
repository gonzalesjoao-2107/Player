---
id: 1
type: story
title: "O Tech Lead recebe ARQUITETURA.md e HISTORIAS.md de um legado"
parent: epic-descoberta
covers: [E04-REQ-01, E04-REQ-02, E04-REQ-03, E04-REQ-04, E04-REQ-05, E04-REQ-06, E04-REQ-07, E04-REQ-16, E04-REQ-18, E04-REQ-19, E04-REQ-20, E04-REQ-21, E04-REQ-22]
okrs: [OKR-1]
invariants: [INV-9, INV-31, INV-32]
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
  - prototipo/index.html
after: [epic-fundacao-configuracoes-parametros]
refined: true
hitl: true
risk: high
---

# O Tech Lead recebe ARQUITETURA.md e HISTORIAS.md de um legado

## Description

O Tech Lead aponta um repositório Git ou um .zip, informa a volumetria (opcional) e recebe ARQUITETURA.md e HISTORIAS.md para visualizar e editar, com versões guardadas. Uma rejeição com comentário gera uma nova rodada da Descoberta. Cada chamada ao modelo grava tokens e custo, e um teto simples interrompe a Descoberta. Este é o primeiro agente real da plataforma.

## Requirements

- **E04-REQ-01 — Ingestão somente leitura:** WHEN o Tech Lead informa um repositório Git ou um arquivo .zip, a plataforma shall ler o legado sem alterá-lo, com credencial somente leitura.
- **E04-REQ-02 — Falha na ingestão:** IF a credencial é inválida ou o .zip está corrompido, THEN a plataforma shall informar a causa e manter o projeto no estado criado.
- **E04-REQ-03 — Arquitetura:** WHEN a ingestão termina, o Agente de Descoberta shall gerar ARQUITETURA.md com stack atual, módulos, integrações, regras RN-xxx e arquitetura alvo.
- **E04-REQ-04 — Histórias:** O Agente de Descoberta shall gerar HISTORIAS.md com histórias numeradas, cada uma ligada às regras RN-xxx que ela cobre.
- **E04-REQ-05 (OKR-1) — Medida das regras:** WHEN HISTORIAS.md é gerado, a plataforma shall registrar o total de regras RN-xxx e quantas têm história ligada.
- **E04-REQ-06 — Banco alvo:** WHERE o legado tem banco, o Agente de Descoberta shall registrar o banco alvo escolhido, a justificativa e a tabela De → Para.
- **E04-REQ-07 — Versões dos artefatos:** WHEN o Tech Lead ou o Arquiteto edita um artefato, a plataforma shall guardar uma nova versão e manter a anterior.
- **E04-REQ-16 — Rejeição:** WHEN a Descoberta recebe a rejeição de um aprovador com comentário, a plataforma shall rodar a Descoberta de novo com o comentário e o histórico anterior.
- **E04-REQ-18 — Volumetria:** WHEN o Tech Lead informa a volumetria (transações por segundo, registros por tabela, crescimento e padrões de consulta), a Descoberta shall usá-la na escolha do banco alvo.
- **E04-REQ-19 — Volumetria ausente:** IF o Tech Lead não informa a volumetria, THEN a Descoberta shall estimá-la a partir do código e marcar a estimativa como suposição.
- **E04-REQ-20 — Plataforma alvo do .NET:** WHERE o legado é .NET Framework, a Descoberta shall registrar o .NET 10 como plataforma alvo em ARQUITETURA.md.
- **E04-REQ-21 — Registro mínimo da execução:** WHEN o Agente de Descoberta chama o modelo, a plataforma shall gravar os tokens, o preço vigente e o custo em R$ da chamada.
- **E04-REQ-22 — Teto simples:** IF o consumo de uma Descoberta atinge o limite vigente de tokens do agente ou o limite de custo, THEN a plataforma shall interromper a Descoberta.
- **E04-REQ-22 — Motivo do teto:** WHEN a plataforma interrompe a Descoberta pelo teto, ela shall informar ao Tech Lead qual limite foi atingido e quanto foi consumido.

## Invariants & Boundaries

- Binding invariants: `INV-9` (tokens de repositório cifrados), `INV-31` (rejeição roda de novo sem contar ciclo), `INV-32` (.NET 10 como alvo).
- Must not change: o login, as configurações e os parâmetros do E01 (esta história só lê os valores vigentes).
- Fora do escopo: mapa de dependências e evidências (4.2); estratégia de banco (4.3); máquina de estados, retomada após reinício e fila completa (E02); dupla aprovação (E03). A Descoberta roda com um registro de execução mínimo, e o E02 generaliza o teto.
- Todas as chamadas ao modelo passam pela interface `ModelProvider` (AD-3); os artefatos passam pela interface `ArtifactStore`, com versão e hash (AD-10).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-01 | Repositório de exemplo e .zip válido | Legado lido sem alteração; credencial só de leitura | Teste automatizado, modelo simulado |
| E04-REQ-02 | Credencial inválida; .zip corrompido | Causa informada; projeto segue "criado" | Teste automatizado |
| E04-REQ-03, 04, 05 | Legado de exemplo | ARQUITETURA.md e HISTORIAS.md; cada RN-xxx ligada a uma história; total e ligadas registrados | Teste automatizado e revisão do Tech Lead |
| E04-REQ-06, 18, 19, 20 | Legado .NET Framework com banco, com e sem volumetria | Banco alvo com justificativa e De → Para; estimativa marcada como suposição; .NET 10 como alvo | Teste automatizado, modelo simulado |
| E04-REQ-07 | Edição de um artefato | Nova versão; a anterior fica | Teste automatizado |
| E04-REQ-16, INV-31 | Rejeição com comentário | Nova rodada com o comentário e o histórico anterior; não conta como ciclo de correção | Teste automatizado |
| E04-REQ-21 | Uma chamada ao modelo | Registro com tokens, preço vigente e custo em R$ | Teste automatizado |
| E04-REQ-22 | Limite de tokens baixo | Descoberta interrompida; mensagem com o limite atingido e o consumo | Teste automatizado |
| INV-9 | Token de repositório informado | Cifrado no banco e nunca devolvido pela API | Teste automatizado |

Verify: Com um legado de exemplo, a Descoberta roda no Bedrock real e gera os dois documentos, cada regra RN-xxx aparece ligada a uma história, uma edição cria uma versão nova sem apagar a anterior, uma rejeição com comentário gera uma nova versão que responde ao comentário, e um limite de tokens baixo interrompe a Descoberta informando o limite atingido.

## References

- parent — _bmad-output/initiative-moderniza-ai/tickets/epic-descoberta/epic-descoberta.md, section Requirements
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-3, AD-10, AD-13)
- decisions — docs/DECISIONS.md

## Notes

- Decision: 2026-12-16, o teto simples de tokens e custo mora no E04 e usa os limites vigentes do E01 (limite de tokens do agente e limite de custo). O E02 generaliza.
- Assumption: 2026-12-16, o limite de custo só vale quando o preço do token e o câmbio estão configurados; sem eles, vale só o limite de tokens.
- Open question: conjunto de legados de referência e o legado de exemplo desta história (dono: produto; antes do primeiro legado real).
- Open question: tamanho máximo do legado aceito na ingestão e como o conteúdo é dividido para caber no contexto do modelo (dono: arquitetura; a decidir no plano).
