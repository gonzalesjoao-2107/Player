---
title: 'Estratégia do banco: manter ou migrar, com o registro e o plano das satélites'
type: feature
ticket: '3'
created: '2026-12-17'
status: built
baseline_revision: '60587afb9aeded450ed99503371cf68ee006cde7'
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E04-REQ-13, E04-REQ-14, E04-REQ-15, OKR-4, INV-14, INV-21, INV-22, INV-23

**Problem:** A Descoberta termina sem perguntar o que fazer com o banco quando várias aplicações o usam. Ninguém registra a escolha, quem a confirmou, nem o plano de adaptação das satélites.

**Approach:** A rodada grava o mapa de aplicações (marca, porte, execuções, bancos). Com aplicações a partir de `shared_db_apps`, o Tech Lead ou o Arquiteto escolhe manter ou migrar, e os dois confirmam. Manter gera `BANCOS-MANTIDOS.md` sem modelo. Migrar roda uma rodada nova com a escolha, e a plataforma completa as satélites que o plano omitir.

## Boundaries & Constraints

**Always:** `INV-14`, `INV-21`, `INV-22`, `INV-23`. Só aplicação conta (tabela de consumidores da 4.2); integração não conta. Mudar a escolha apaga as confirmações; toda rodada nova também. Escolha e confirmação só do Tech Lead e do Arquiteto, com a Descoberta pronta. Chamadas ao modelo só pelo `ModelProvider` e artefatos só pelo `ArtifactStore`, com versão e hash. A rodada da escolha não soma ciclo de correção.

**Never:** bloquear a aprovação sem as duas confirmações e a dupla aprovação (E03); feature toggle e migração de dados (E05); mudar a máscara, o resumo, a ingestão, o teto e as versões da 4.1 e 4.2; chamar o modelo ao escolher manter.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E04-REQ-13, INV-21 | Limite atingido | 2 aplicações no mapa, `shared_db_apps` 2 | `strategy.offered` verdadeiro; tela mostra a escolha | — |
| E04-REQ-13 | Abaixo do limite | 1 aplicação e integrações no mapa; ou limite 4 com 3 aplicações | Escolha não oferecida | PUT da escolha 409 `strategy_not_offered` |
| E04-REQ-13, INV-22 | Escolha e confirmação | Arquiteto escolhe com justificativa; Tech Lead e Arquiteto confirmam | Escolha, justificativa, autor e data gravados; duas confirmações com data | Gestor: 403; Descoberta não pronta: 409 `not_allowed` |
| INV-22 | Mudança de escolha | Escolha trocada depois das confirmações | Nenhuma confirmação | Mesma escolha e justificativa: 409 `strategy_unchanged` |
| E04-REQ-15, INV-23 | Manter | 2 aplicações, uma só com banco na evidência | `BANCOS-MANTIDOS.md` versão nova com as duas; a outra com "não informado"; modelo não chamado | — |
| E04-REQ-14, INV-14 | Migrar | 2 satélites; modelo cita só uma | Rodada nova com escolha, justificativa, porte e execuções no prompt; a omitida acrescentada ao plano; ciclos de correção iguais | — |
| E04-REQ-14 | Porte | Linha `Faturamento \| grande \| nota` | Porte `grande` guardado; linha da 4.2 sem porte continua válida e o segundo campo vira nota | — |

</frozen-after-approval>

## Code Map

- `backend/app/discovery/runner.py` -- `consumer_table` (acrescentar porte, execuções, bancos), `consumers_text`, `complete_map` (modelo do novo `complete_plan`), `previous_context`, fim de `_run` (grava o mapa da rodada e refaz o registro quando a escolha é manter).
- `backend/app/discovery/router.py` -- `ConsumerIn`/`set_inputs` (porte), `add_evidence` (`evidence_stats` com `app_stats`), `start_round` (zera confirmações), `summary`, `ReadName`; papéis `Approver`; `current(db, "parameters")` dá `shared_db_apps`.
- `backend/app/discovery/models.py`, `backend/migrations/versions/0004_evidence.py` (modelo da migração 0005) -- `Project.db_strategy`, `Discovery.consumer_map`.
- `backend/app/configuration/schemas.py` -- `Parameters.shared_db_apps` já existe (padrão 2); não mudar.
- `frontend/components/Discovery.tsx`, `frontend/lib/discovery.ts`, `frontend/lib/settings.ts` -- painel da estratégia, porte no campo de consumidores, aba somente leitura, mensagens.
- `backend/tests/test_discovery.py` (provider falso e `login`/`configure`) e `frontend/components/Discovery.test.tsx` -- modelos dos testes.
- Não mudar: `evidence.py` (máscara e resumo), `usage.py`, `store.py`, `crypto.py`, `bedrock.py`, `ingest.py`.

## Tasks & Acceptance

**Execution:**
- [x] `backend/app/discovery/models.py`, `backend/migrations/versions/0005_strategy.py` -- `Project.db_strategy` (JSON) e `Discovery.consumer_map` (JSON) -- dados da escolha e do mapa
- [x] `backend/app/discovery/router.py` -- `size` no consumidor; `app_stats` (execuções e bancos por aplicação) na evidência -- porte e registro
- [x] `backend/app/discovery/runner.py` -- tabela com porte, execuções e bancos; texto da estratégia e do plano; `complete_plan`; gravar `consumer_map`; refazer `BANCOS-MANTIDOS.md` ao fim de uma rodada com "manter" -- E04-REQ-14/15
- [x] `backend/app/discovery/router.py` -- `PUT /{id}/strategy`, `POST /{id}/strategy/confirm`, `summary.strategy`, zerar confirmações em `start_round`, leitura do registro -- E04-REQ-13, INV-21/22
- [x] `backend/tests/test_discovery.py` -- casos da matriz, incluindo limite vindo dos parâmetros, papéis, prompt com porte e execuções, modelo não chamado ao manter
- [x] `frontend/lib/discovery.ts`, `lib/settings.ts`, `components/Discovery.tsx`, `Discovery.test.tsx` -- painel da estratégia (escolha, justificativa, confirmações), porte na linha do consumidor, aba do registro, mensagens
- [x] `docs/DECISIONS.md`, `_bmad-output/initiative-moderniza-ai/deferred-work.md` -- decisões e adiados

**Acceptance Criteria:**
- E04-REQ-13: IF o mapa tem menos aplicações que `shared_db_apps`, THEN a plataforma shall recusar a escolha de estratégia.
- E04-REQ-13: WHEN alguém escolhe a estratégia, a plataforma shall gravar escolha, justificativa, autor e data.
- INV-22: WHEN o Tech Lead e o Arquiteto confirmam, a plataforma shall gravar uma confirmação por papel, com a data.
- INV-22: WHEN a escolha muda ou uma rodada nova começa, a plataforma shall apagar as confirmações.
- INV-23: WHERE a escolha é manter, a plataforma shall gravar `BANCOS-MANTIDOS.md` com cada aplicação e seu banco, sem chamar o modelo.
- INV-14: WHERE a escolha é migrar, a plataforma shall garantir em ARQUITETURA.md uma linha com prioridade para cada aplicação.
- E04-REQ-14: A rodada de migração shall deixar `correction_cycles` do projeto como estava.
- OKR-4: A plataforma shall gravar em cada rodada o mapa de aplicações usado na contagem do limite.

## Implementation Notes

Implementado direto, sem subagente. Arquivos: `models.py`, `0005_strategy.py` (novo), `evidence.py` (só soma por aplicação antes do corte), `router.py` (porte, `PUT /strategy`, `POST /strategy/confirm`, `strategy` no resumo), `runner.py` (tabela com porte, execuções e bancos; estratégia; `complete_plan`; registro; `consumer_map`), testes (backend e frontend), `Discovery.tsx`, `discovery.ts`, `settings.ts`, `DECISIONS.md`. Verificado no Bedrock real com o Ergo (`us.amazon.ergo-1.0`), PostgreSQL 16.2 e o `locadora` com o CSV de exemplo: registro de manter com as 6 aplicações e os bancos, sem chamada ao modelo; rodada de migrar com as 6 satélites com prioridade (execuções e porte considerados), a principal marcada "nenhuma" e uma divergência de banco apontada pelo modelo. Surpresa: a segunda execução acidental do script gastou chamadas do Ergo (parada logo) e deixou o projeto 2 do banco de validação em "discovering", sem efeito no repositório.

## Plan Change Log

## Review Triage Log

Revisão quick, 9 achados do revisor independente: 4 corrigidos, 1 só nos testes, 1 adiado, 3 rejeitados.

| Veredito | Rota | Achado e evidência |
|---|---|---|
| medium | patch | A justificativa ia ao prompt sem máscara pelo comentário da rodada (`previous_context`) e era gravada crua em `Discovery.comment`. Agora o comentário usa `mask_name`; teste. |
| medium | patch | `complete_plan` casava o nome por "contido na linha": "CRM" passava por "Portal CRM". Agora a linha tem de começar pelo nome (depois de marcador, negrito ou barra) e ter "prioridade"; teste, inclusive nome começando por dígito. |
| medium | patch | `app_stats` saía das tuplas já cortadas no resumo e somava a menos. A soma por aplicação e os bancos agora vêm do `parse`, antes do corte; teste. |
| low | patch | Faltavam testes: limite na fronteira, mapa só com integrações, `correction_cycles` diferente de zero, confirmar sem Descoberta pronta e rodada de migração que falha. Adicionados. |
| low | defer | A confirmação não guarda qual escolha o aprovador viu. Exige duas pessoas ao mesmo tempo; o E03 amarra a aprovação à versão. Em `deferred-work.md`. |
| low | rejeitado | Rodada de migração que falha deixa `offered` falso e esconde o painel: o painel e as ações só valem com a Descoberta pronta, que só vem de rodada concluída com `consumer_map`; o teste novo confirma a recuperação. |
| false | rejeitado | `consumer_map` só em rodada concluída: a escolha só existe depois de uma rodada concluída. |
| false | rejeitado | Nome informado mascarado perde estatística: a evidência também é mascarada pela mesma função, então as chaves coincidem. O radio começa em "manter", mas exige justificativa e clique explícito. |
| low | rejeitado | Registro velho frente a CSV novo: é a regra aprovada da 4.2 (evidência vale na próxima rodada). Documentado em `DECISIONS.md`. |

## Design Notes

- **Contagem.** `Discovery.consumer_map` guarda a tabela final da rodada (nome, marca, origem, porte, execuções, bancos). `offered` = `len(consumer_map) >= shared_db_apps` lido dos parâmetros vigentes; a tabela só tem aplicações (informadas ou da evidência).
- **Satélite.** A plataforma não sabe qual aplicação é a do legado em modernização, então trata todas as aplicações do mapa como satélites na conferência; o modelo pode escrever "sem adaptação" para a principal.
- **Plano.** Instrução ao modelo: seção `## Plano das aplicações satélites`, uma linha por aplicação no formato `- **<nome>** — prioridade <N> — adaptação: <texto>`. Uma aplicação sem linha com o nome e a palavra "prioridade" nessa seção vai para `## Aplicações satélites acrescentadas pela plataforma` com "prioridade a definir" (mesmo padrão de `complete_map`).
- **Escolha migrar.** `PUT /strategy` grava `db_strategy` e chama `start_round` com o comentário `Estratégia do banco: migrar. <justificativa>`; a rodada nova lê `db_strategy` e injeta a decisão e as satélites no prompt. O registro `BANCOS-MANTIDOS.md` anterior fica como histórico.
- **Escolha manter.** O registro sai do `consumer_map` da última rodada: aplicação, marca, banco(s) da evidência ou "não informado", execuções. Rodada nova com "manter" o refaz ao fim.
- **Porte.** Linha `nome | porte | nota`; só `pequeno`, `médio` e `grande` valem como segundo campo. Internamente `pequeno`, `medio`, `grande`.

## Verification

**Commands:**
- `uv run --no-project --python 3.13 --with-requirements <req> python -m pytest -q` (em `backend`) -- expected: todos passam
- `npx vitest run` pelo PowerShell (em `frontend`) -- expected: todos passam; `npx tsc --noEmit` limpo
- `uv run _bmad/method/scripts/tickets.py --project-root . trace _bmad-output/initiative-moderniza-ai/tickets/epic-descoberta` -- expected: `clean: true`

**Manual checks (if no CLI):**
- Descoberta real com o Ergo no `locadora` e o CSV de exemplo (5 consumidores): escolha aparece; manter grava o registro sem nova chamada; migrar gera rodada nova com cada satélite e prioridade; tela com painel, confirmações e aba do registro.
