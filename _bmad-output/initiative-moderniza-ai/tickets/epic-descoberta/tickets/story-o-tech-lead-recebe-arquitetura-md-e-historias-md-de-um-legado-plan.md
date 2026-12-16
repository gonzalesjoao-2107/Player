---
title: 'O Tech Lead recebe ARQUITETURA.md e HISTORIAS.md de um legado'
type: feature
ticket: 'story-o-tech-lead-recebe-arquitetura-md-e-historias-md-de-um-legado'
created: '2026-12-16'
status: built
baseline_revision: 'e6b0177eb2211b29804545befcd9c84ed6315eaa'
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
  - prototipo/index.html
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E04-REQ-01, E04-REQ-02, E04-REQ-03, E04-REQ-04, E04-REQ-05, E04-REQ-06, E04-REQ-07, E04-REQ-16, E04-REQ-18, E04-REQ-19, E04-REQ-20, E04-REQ-21, E04-REQ-22, INV-9, INV-31, INV-32, OKR-1

**Problem:** A plataforma ainda não tem nenhum agente real: o Tech Lead não consegue apontar um legado e receber ARQUITETURA.md e HISTORIAS.md, nem acompanhar o custo dessa chamada.

**Approach:** Um módulo `discovery` ingere o legado (Git ou .zip) em modo leitura, chama o Agente de Descoberta pela interface `ModelProvider`, grava os dois documentos versionados no `ArtifactStore` e registra tokens e custo por chamada com um teto simples. Primeiro uma fatia fina de ponta a ponta (.zip, modelo simulado, API), depois Git, rejeição, volumetria, teto e tela.

## Boundaries & Constraints

**Always:** `INV-9` tokens de repositório cifrados no banco e nunca devolvidos pela API. `INV-31` a rejeição roda a Descoberta de novo com o comentário e o histórico, sem contar como ciclo de correção. `INV-32` legado .NET Framework recebe o .NET 10 como alvo. Chamadas ao modelo só pela interface `ModelProvider` (AD-3); artefatos só pelo `ArtifactStore`, com versão e hash (AD-10). O teto usa `token_limit` e `cost_limit_brl` do agente de Descoberta vigentes no E01; o custo só entra no teto quando há preço do modelo e câmbio.

**Never:** Alterar o legado, o login ou as configurações do E01. Mapa de dependências e evidências (4.2). Estratégia de banco (4.3). Máquina de estados, fila completa e retomada após reinício (E02, 2.1). Dupla aprovação (E03). Conexão direta ao Datadog. Gravar token em log ou resposta.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E04-REQ-01 | Ingestão por .zip | .zip válido | Legado lido sem alteração; projeto segue para a Descoberta | — |
| E04-REQ-01 | Ingestão por Git | URL e token só de leitura | Clone raso, sem push; token cifrado | — |
| E04-REQ-02 | Credencial inválida ou .zip corrompido | Token recusado; .zip inválido | Causa informada; projeto segue "criado" | 422 com o motivo |
| E04-REQ-03, 04 | Descoberta concluída | Legado de exemplo | ARQUITETURA.md e HISTORIAS.md; cada história ligada a RN-xxx | — |
| E04-REQ-05, OKR-1 | Medida das regras | HISTORIAS.md gerado | Total de RN-xxx e quantas têm história | — |
| E04-REQ-06 | Legado com banco | Legado com banco | Banco alvo, justificativa e tabela De → Para | — |
| E04-REQ-18, 19 | Volumetria | Informada; ausente | Usada na escolha; estimada e marcada como suposição | — |
| E04-REQ-20, INV-32 | .NET Framework | Qualquer versão | ARQUITETURA.md registra o .NET 10 como alvo | — |
| E04-REQ-07 | Edição | Tech Lead ou Arquiteto edita | Nova versão; a anterior fica | 409 se a versão base é antiga |
| E04-REQ-16, INV-31 | Rejeição | Comentário não vazio | Nova rodada com comentário e histórico; ciclos de correção inalterados | 422 sem comentário |
| E04-REQ-21 | Chamada ao modelo | Qualquer chamada | Registro com tokens, preço vigente e custo em R$ | Sem preço: custo vazio, tokens gravados |
| E04-REQ-22 | Teto | Consumo atinge `token_limit` ou `cost_limit_brl` | Descoberta interrompida, com o limite atingido e o consumo | Documentos parciais não são gravados |
| INV-9 | Token informado | Token de repositório | Cifrado no banco; ausente de respostas e logs | — |

**Decisions (dono do produto, 2026-12-16):** (1) O legado de exemplo é o repositório público `https://github.com/gonzalesjoao-2107/locadora` (C#, .NET Framework 4.7.2, MySQL); não há dado de cliente, e os testes automatizados usam um legado sintético mínimo em `backend/tests/fixtures`. (2) Limite fixo: até 5 MB e 300 arquivos de texto, escolhidos por prioridade (manifestos, configuração, código); o resto é cortado e o corte é registrado no documento; uma chamada por documento. A seleção ignora `bin`, `obj`, `packages` e arquivos binários. (3) API completa e uma tela mínima (criar projeto, ver e editar os documentos, rejeitar com comentário) na última tarefa.

</frozen-after-approval>

## Code Map

- `backend/app/configuration/bedrock.py` -- `ModelProvider` hoje só tem `catalog` e `probe`; acrescentar `converse(agent, system, user)` devolvendo texto e tokens, com os mesmos erros traduzidos e uma tentativa.
- `backend/app/configuration/schemas.py` -- `AgentConfig` já tem `token_limit`, `cost_limit_brl`, `max_tokens`; `Parameters` tem `prices` e `usd_brl`. Só ler, não mudar. O agente `discovery` tem as ferramentas `read_source` e `read_evidence`.
- `backend/app/configuration/router.py` -- `current(db, key)` e `snapshot` leem a versão vigente; reaproveitar para fixar o agente e os preços da rodada.
- `backend/app/identity/deps.py` -- `require_roles`, CSRF e sessão; reaproveitar. Papéis: criar e rodar só Tech Lead; editar e rejeitar Tech Lead e Arquiteto; ver os três.
- `backend/app/db.py`, `backend/migrations/versions/0002_configuration.py` -- `Base` e padrão de migração; nova `0003_discovery.py`.
- `backend/app/main.py`, `backend/app/worker.py` -- registrar o router e a tarefa Celery `moderniza.discovery.run`.
- `backend/tests/conftest.py` -- fixture `client` com SQLite em memória; acrescentar um provedor simulado por injeção de dependência.
- `backend/Dockerfile`, `docker-compose.yml` -- instalar `git` na imagem e passar `MODERNIZA_SECRET_KEY`.
- `frontend/components/Settings.tsx`, `frontend/lib/api.ts`, `frontend/lib/i18n.ts` -- padrão de tela, chamadas e textos PT/EN.
- Novo: `backend/app/discovery/` (`models.py`, `store.py`, `crypto.py`, `ingest.py`, `usage.py`, `agent.py`, `router.py`).

## Tasks & Acceptance

**Execution:**
- [x] `backend/app/configuration/bedrock.py` -- `converse` no `ModelProvider` e no `BedrockProvider` -- única porta para o modelo
- [x] `backend/app/discovery/models.py`, `migrations/versions/0003_discovery.py` -- `Project`, `Discovery` (rodada), `ArtifactVersion`, `UsageRecord` -- estado e histórico persistidos
- [x] `backend/app/discovery/store.py` -- `ArtifactStore` em disco com versão e hash -- AD-10
- [x] `backend/app/discovery/ingest.py` -- .zip seguro (sem path traversal, com limites) e seleção de arquivos -- E04-REQ-01, 02
- [x] `backend/app/discovery/agent.py` e `router.py` -- fatia fina: criar projeto por .zip, rodar a Descoberta com provedor simulado, ler os dois documentos, medir RN-xxx -- E04-REQ-03 a 06, 20
- [x] `backend/app/discovery/usage.py` -- registro por chamada e teto de tokens e custo -- E04-REQ-21, 22
- [x] `backend/app/discovery/crypto.py`, `ingest.py` -- Git raso somente leitura com token cifrado -- E04-REQ-01, INV-9
- [x] `backend/app/discovery/router.py` -- volumetria, edição versionada, rejeição com comentário -- E04-REQ-07, 16, 18, 19, INV-31
- [x] `backend/tests/test_discovery.py` e `backend/tests/fixtures/legacy-sample` -- testes de cada linha da matriz, com provedor simulado
- [x] `frontend/components/Discovery.tsx` e textos PT/EN -- tela mínima
- [x] `backend/Dockerfile`, `docker-compose.yml`, `docs/DECISIONS.md` -- git na imagem, chave de cifra, decisões da história

**Acceptance Criteria:**
- E04-REQ-01: WHEN o Tech Lead envia um .zip ou um repositório Git, a plataforma shall ler o legado sem alterá-lo.
- E04-REQ-02: IF a credencial é inválida ou o .zip está corrompido, THEN a plataforma shall informar a causa e manter o projeto em "criado".
- E04-REQ-03: WHEN a Descoberta termina, a plataforma shall ter ARQUITETURA.md e HISTORIAS.md em versão 1.
- E04-REQ-05 (OKR-1): WHEN HISTORIAS.md é gerado, a plataforma shall registrar o total de RN-xxx e quantas têm história ligada.
- E04-REQ-07: WHEN um artefato é editado, a plataforma shall guardar a nova versão e manter a anterior.
- E04-REQ-16 (INV-31): WHEN a Descoberta é rejeitada com comentário, a plataforma shall rodar uma nova rodada que recebe o comentário e o histórico, sem somar ciclos de correção.
- E04-REQ-21: WHEN o modelo é chamado, a plataforma shall gravar uma linha de uso por chamada.
- E04-REQ-22: IF o consumo atinge um limite, THEN a plataforma shall interromper a Descoberta e informar o limite e o consumo.
- INV-9: A API shall não devolver o token de repositório, e o banco shall guardá-lo cifrado.

## Implementation Notes

- Implementado direto, sem subagente. Arquivos: `backend/app/discovery/*`, `migrations/versions/0003_discovery.py`, `converse` em `bedrock.py`, `config.py` (secret_key, data_dir, discovery_inline), `worker.py` (tarefa), `main.py`, Dockerfile (git), compose (volume `appdata`, chave), `.env.example`, `frontend/components/Discovery.tsx`, `lib/discovery.ts`, `lib/api.ts` (upload), `lib/settings.ts` (erros), `app/page.tsx` (abas Projetos e Configurações; o Arquiteto agora vê Projetos), `docs/DECISIONS.md`.
- Verificação real achou três defeitos que os testes com modelo simulado não pegaram: `.git` não era removido no Windows (arquivos somente leitura), o modelo embrulhava o documento em cerca de código, e `token_limit` menor que 2 × `max_tokens` deixava o contexto vazio e a rodada seguia sem legado. Os três têm teste e correção.
- Teto: ver Design Notes e `docs/DECISIONS.md`; a segunda chamada pode passar do limite (`over_limit`).
- Fora da árvore de testes: `docker compose up --build` não foi rodado (Docker indisponível); o Dockerfile e o compose foram só editados.
- No bash do Windows o vitest falha por caixa do caminho; rodar pelo PowerShell.

## Plan Change Log

## Review Triage Log

Revisão `quick`, passada 1. 17 achados: 11 corrigidos como patch, 3 adiados, 1 falso, 2 agrupados.

| Verdict | Route | Finding | Evidence / action |
| --- | --- | --- | --- |
| high | patch | Dockerfile com `
` literal no lugar da continuação | Confirmado com `cat -A`; a imagem não construiria. Corrigido. |
| medium | patch | Teto de custo mostrado só em tokens | `Summary` ignorava `cost_brl`. Agora mostra R$ consumido e limite no `limit_cost`. |
| medium | patch | Orçamento do contexto ignora volumetria e documentos anteriores da nova rodada | Real (rejeição leva os dois documentos). Orçamento desconta o texto extra; teste de segunda rodada. |
| medium | patch | Corte não registrado no documento (decisão 2) | Real. O corte vai ao prompt e a uma seção no ARQUITETURA.md; teste. |
| medium | patch | `skipped_files` sem limite e devolvido a cada leitura | Real. Lista gravada limitada a 200. |
| medium | patch | Resposta vazia do modelo gravada como versão 1 | Real. Rodada falha com `empty_output`; teste. |
| medium | patch | Gravação dos dois documentos não é atômica | Real. Mesma transação (`commit=False`). |
| medium | patch | .zip: bomba descomprimida antes dos limites; corpo sem teto; caminho absoluto do Windows dá 500 | Real. Limites antes do `testzip`, leitura em fluxo com teto, `ValueError` vira `zip_unsafe`; teste. |
| medium | patch | Nova ingestão com falha destrói a fonte anterior | Real. Pasta temporária e troca só no sucesso, com repetição por antivírus no Windows; teste. |
| medium | patch | Projeto preso em `discovering` se a fila falha; corrida em `/discover` e na edição dá 500 | Real. Falha vira `failed` + 503; `IntegrityError` vira 409; teste da fila. |
| low | patch | Detecção de .NET Framework: `net10` casa, `TargetFrameworks` não casa | Real. Nova expressão; teste. |
| low | patch | Leitura de 30 s corta documentos longos | Real. `converse` usa 180 s, uma tentativa; teste do `converse`. |
| low | patch | Prompt diz "comentário do aprovador" vazio em nova tentativa | Real, texto separado. |
| low | patch | 409 de edição obsoleta mostra mensagem de configuração | Texto de `stale` generalizado. |
| medium | defer | E04-REQ-22: a segunda chamada pode passar do limite | Conferido antes de cada chamada, não durante; aceito e documentado (`over_limit`, DECISIONS). Estimar a segunda chamada antes cortaria execuções que cabem. |
| medium | defer | Qualquer host https aceito (SSRF e envio do token) | Real; o plano não pede lista de hosts e a plataforma é interna. Ver deferred-work. |
| low | defer | Checagem de ".NET 10" é por substring | Uma frase como "não migrar para .NET 10" suprimiria a seção; improvável. |
| false | — | Fluxo de entrada do `page.tsx` muda e remove o cartão do Arquiteto | A tela de Configurações não mudou; o Arquiteto passa a ver Projetos, que é o objetivo da história. |
| maybe-false | — | Regra do Next.js (ler `node_modules/next/dist/docs`) | Só APIs já usadas no projeto (`"use client"`, hooks); build e testes passam. |

## Design Notes

- **Teto.** O consumo é conhecido depois da chamada. A plataforma confere o acumulado antes de cada chamada e depois da última; se já atingiu, não chama de novo e interrompe. O custo em R$ usa o preço do modelo e o câmbio vigentes; sem preço, só vale o limite de tokens.
- **Fixar a rodada.** Cada rodada guarda a versão do agente `discovery` e dos parâmetros que usou. O E02 generaliza isso para todas as execuções.
- **Documentos.** O agente responde com dois blocos delimitados; a plataforma extrai RN-xxx e as ligações RN → história por regex sobre HISTORIAS.md. Resposta fora do formato interrompe a rodada com o motivo.
- **Segurança.** Token cifrado com Fernet e `MODERNIZA_SECRET_KEY`. O .zip é extraído com limite de tamanho e de arquivos, sem caminhos fora da pasta. O Git roda com `--depth 1`, sem hooks, e o token vai por variável de ambiente, nunca na URL registrada.

## Verification

**Commands:**
- `cd backend; uv run --no-project --python 3.13 --with-requirements <req> python -m pytest -q` -- expected: toda a suíte passa, incluindo `test_discovery.py`
- `cd frontend; npm test; npm run build` -- expected: testes e build passam

**Manual checks (if no CLI):**
- Com o repositório `locadora` e o Bedrock real, a Descoberta gera os dois documentos, e o registro de uso mostra tokens e custo.
- Com `token_limit` baixo, a Descoberta é interrompida informando o limite.
