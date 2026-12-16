---
type: epic
title: "Descoberta do legado"
parent: initiative-moderniza-ai
covers: ["CAP-3", "CAP-10"]
okrs: ["OKR-1", "OKR-4"]
invariants: ["INV-9", "INV-13", "INV-14", "INV-21", "INV-22", "INV-23", "INV-27", "INV-31", "INV-32"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: ["epic-fundacao-configuracoes-parametros"]
refined: true
risk: high
---

# Descoberta do legado

## Description

Ingere um repositório legado e produz ARQUITETURA.md e HISTORIAS.md com mapa de dependências honesto, evidências de uso e estratégia de banco, para o Tech Lead e o Arquiteto aprovarem. Origem: E04 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md); decisões técnicas em AD-3, AD-10, AD-12 e AD-13 da [arquitetura](../../arch-spine-moderniza-ai/arch-spine-moderniza-ai.md).

## Outcome

O Tech Lead e o Arquiteto aprovam, com base em documentos gerados a partir de um legado real, uma arquitetura alvo, uma lista de histórias e um mapa de dependências sem consumidor esquecido.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Regras RN-xxx com teste aprovado, sobre o total de regras | n/a | acima de 95% | 98% | 100% | Relatório de testes do Agente de Testes; lido a cada execução, antes de aprovar a Construção | S1 |
| OKR-4 | Dependências que o Tech Lead conhece e que aparecem no mapa, cada uma marcada como confirmada ou suposição | n/a | 100% das conhecidas aparecem | 100% + as achadas no código e nos logs do banco | zero falhas de contrato com os consumidores mapeados nos testes | Mapa de dependências aprovado; contratos testados; lido na aprovação da Descoberta e no aceite final | S2 |

## Invariants

- **INV-9 — Segredos:** A plataforma shall não armazenar credenciais em texto puro; tokens de repositório ficam criptografados.
- **INV-13 — Mapa de dependências:** O Agente de Descoberta shall listar em ARQUITETURA.md cada integração e cada aplicação que usa o banco legado. Cada item recebe a marca confirmado ou suposição.
- **INV-14 — Consumidores do banco:** IF a estratégia migra o banco e outras aplicações o acessam, THEN a Descoberta shall incluir no plano a adaptação e a prioridade de modernização dessas aplicações.
- **INV-21 — Estratégia de banco:** WHEN 2 ou mais aplicações usam o mesmo banco legado (limite configurável), a Descoberta shall apresentar a escolha entre manter o banco e migrá-lo. Migrar o banco prioriza as aplicações satélites.
- **INV-22 — Decisão humana da estratégia:** A plataforma shall exigir que o Tech Lead e o Arquiteto confirmem a estratégia de banco na dupla aprovação da Descoberta.
- **INV-23 — Registro dos bancos mantidos:** WHERE a estratégia mantém o banco legado, a plataforma shall registrar cada aplicação envolvida e o banco que ela usa.
- **INV-27 — Evidências de uso:** WHERE o Tech Lead envia a exportação de logs de acesso, do SQL Profiler ou do Datadog, a Descoberta shall usá-la para identificar quem consome a API e o banco.
- **INV-31 — Rejeição da Descoberta:** WHEN um aprovador rejeita a Descoberta, o orquestrador shall rodar a Descoberta de novo com o comentário e o histórico anterior, sem contar nos ciclos de correção.
- **INV-32 — Plataforma alvo do .NET:** WHERE o legado é .NET Framework, de qualquer versão, a Descoberta shall propor o .NET 10 como plataforma alvo.

## Requirements

- **E04-REQ-01 — Ingestão somente leitura:** WHEN o Tech Lead informa um repositório Git ou um arquivo .zip, a plataforma shall ler o legado sem alterá-lo, com credencial somente leitura.
- **E04-REQ-02 — Falha na ingestão:** IF a credencial é inválida ou o .zip está corrompido, THEN a plataforma shall informar a causa e manter o projeto no estado criado.
- **E04-REQ-03 — Arquitetura:** WHEN a ingestão termina, o Agente de Descoberta shall gerar ARQUITETURA.md com stack atual, módulos, integrações, regras RN-xxx e arquitetura alvo.
- **E04-REQ-04 — Histórias:** O Agente de Descoberta shall gerar HISTORIAS.md com histórias numeradas, cada uma ligada às regras RN-xxx que ela cobre.
- **E04-REQ-05 (OKR-1) — Medida das regras:** WHEN HISTORIAS.md é gerado, a plataforma shall registrar o total de regras RN-xxx e quantas têm história ligada.
- **E04-REQ-20 — Plataforma alvo do .NET:** WHERE o legado é .NET Framework, a Descoberta shall registrar o .NET 10 como plataforma alvo em ARQUITETURA.md.
- **E04-REQ-06 — Banco alvo:** WHERE o legado tem banco, o Agente de Descoberta shall registrar o banco alvo escolhido, a justificativa e a tabela De → Para.
- **E04-REQ-18 — Volumetria:** WHEN o Tech Lead informa a volumetria (transações por segundo, registros por tabela, crescimento e padrões de consulta), a Descoberta shall usá-la na escolha do banco alvo.
- **E04-REQ-19 — Volumetria ausente:** IF o Tech Lead não informa a volumetria, THEN a Descoberta shall estimá-la a partir do código e marcar a estimativa como suposição.
- **E04-REQ-07 — Versões dos artefatos:** WHEN o Tech Lead ou o Arquiteto edita um artefato, a plataforma shall guardar uma nova versão e manter a anterior.
- **E04-REQ-08 (OKR-4) — Mapa de dependências:** O Agente de Descoberta shall listar no mapa cada integração e cada aplicação que usa o banco, marcada como confirmada ou suposição.
- **E04-REQ-09 — Consumidores informados:** WHEN o Tech Lead informa os consumidores que conhece, a Descoberta shall incluí-los no mapa como confirmados.
- **E04-REQ-10 — Evidência do SQL Profiler:** WHEN o Tech Lead envia o CSV do SQL Profiler, a plataforma shall resumi-lo por consumidor e acrescentar o resultado ao mapa.
- **E04-REQ-11 — Arquivo inválido:** IF o CSV foge do formato esperado ou passa do tamanho máximo, THEN a plataforma shall recusá-lo com o motivo e não enviar nada ao modelo.
- **E04-REQ-12 — Dado pessoal:** WHEN a plataforma resume uma evidência, ela shall mascarar valores pessoais antes de enviar o resumo ao modelo.
- **E04-REQ-13 — Escolha de estratégia:** WHEN 2 ou mais aplicações registradas usam o mesmo banco, a Descoberta shall apresentar a escolha entre manter o banco e migrá-lo.
- **E04-REQ-14 — Plano para os satélites:** IF a estratégia migra o banco e outras aplicações o acessam, THEN o plano shall incluir a adaptação e a prioridade dessas aplicações.
- **E04-REQ-15 — Registro do banco mantido:** WHERE a estratégia mantém o banco legado, a plataforma shall registrar cada aplicação envolvida e o banco que ela usa.
- **E04-REQ-16 — Rejeição:** WHEN a Descoberta recebe a rejeição de um aprovador com comentário, a plataforma shall rodar a Descoberta de novo com o comentário e o histórico anterior.

- **E04-REQ-21 — Registro mínimo da execução:** WHEN o Agente de Descoberta chama o modelo, a plataforma shall gravar os tokens, o preço vigente e o custo em R$ da chamada.
- **E04-REQ-22 — Teto simples:** IF o consumo de uma Descoberta atinge o limite vigente de tokens do agente ou o limite de custo, THEN a plataforma shall interromper a Descoberta.
- **E04-REQ-22 — Motivo do teto:** WHEN a plataforma interrompe a Descoberta pelo teto, ela shall informar ao Tech Lead qual limite foi atingido e quanto foi consumido.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | O Tech Lead aponta um legado, recebe ARQUITETURA.md e HISTORIAS.md para revisar e editar, e a Descoberta roda de novo quando há rejeição com comentário | E04-REQ-01..07, E04-REQ-16, E04-REQ-18..22 | INV-9, INV-31, INV-32 | OKR-1 |
| **S2** | O mapa de dependências mostra cada consumidor, com as evidências enviadas pelo Tech Lead | E04-REQ-08..12 | INV-13, INV-27 | OKR-4 |
| **S3** | O Tech Lead e o Arquiteto decidem a estratégia do banco com as aplicações satélites registradas | E04-REQ-13..15 | INV-14, INV-21, INV-22, INV-23 | OKR-4 |

## Done when

- Um legado de exemplo gera ARQUITETURA.md e HISTORIAS.md, e cada regra RN-xxx tem história ligada (OKR-1).
- O mapa lista cada consumidor conhecido, cada um marcado como confirmado ou suposição (OKR-4, INV-13).
- Com 2 ou mais aplicações no mesmo banco, a escolha entre manter e migrar aparece e a decisão fica registrada (INV-21, INV-22, INV-23).
- Uma rejeição com comentário gera uma nova versão da Descoberta sem perder a anterior (INV-31).

## Boundaries

- Non-goal: gerar código, testes ou infraestrutura (E05 e E06).
- Non-goal: dupla aprovação, custos, login, máquina de estados e retomada após reinício (E02 e E03). Esta Descoberta entrega o que será aprovado e roda de novo após a rejeição, que o E03 aciona.
- Non-goal: conexão direta ao Datadog (fica para depois); só o CSV do SQL Profiler no MVP. Formato das exportações do Datadog e dos logs de acesso, a decidir antes de implementar.
- Touch point: orquestrador e estados — o E02 passa a executar e retomar a Descoberta (a retomada após reinício, INV-12, é do E02); owner: epic-orquestrador-painel-custos
- Touch point: registro de aprovações e papéis — usado para pedir a aprovação; owner: epic-identidade-aprovacoes

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E04)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-3, AD-10, AD-12, AD-13)

## Notes

- Decision: 2026-12-09, o formato aceito do SQL Profiler é o CSV de `fn_trace_gettable` (ver AD-12).
- Decision: 2026-12-09, o E04 vem logo depois do E01, antes de E02 e E03, para medir a qualidade da IA num legado real cedo. Até o E02 existir, a Descoberta roda com um registro de execução mínimo.
- Open question: conjunto de legados de referência para medir a qualidade dos agentes (dono: produto; antes do primeiro legado real).
- Decision: 2026-12-16, o E04 aplica um teto simples de tokens e custo por Descoberta, com o registro mínimo de cada chamada (E04-REQ-21 e 22), usando os limites vigentes do E01. O E02 generaliza o teto e fixa as versões por execução (decisão do dono do produto).
