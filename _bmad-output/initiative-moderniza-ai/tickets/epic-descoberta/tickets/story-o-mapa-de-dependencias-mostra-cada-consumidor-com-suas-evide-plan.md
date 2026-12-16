---
title: 'Mapa de dependências com consumidores informados e evidências do SQL Profiler'
type: feature
ticket: '2'
created: '2026-12-16'
status: built
baseline_revision: '5d90a11303f96c33e7642130f41689b67ea210ae'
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
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E04-REQ-08, E04-REQ-09, E04-REQ-10, E04-REQ-11, E04-REQ-12, OKR-4, INV-13, INV-27

**Problem:** A Descoberta da 4.1 não sabe quem consome o banco além do que o código mostra. O mapa fica sem os consumidores que o Tech Lead conhece e sem evidência de uso, e um CSV com dado pessoal não pode chegar ao modelo.

**Approach:** O Tech Lead informa consumidores e período e envia o CSV do SQL Profiler. Um módulo `evidence` lê o CSV em fluxo, mascara, agrega e guarda só o resumo (`EVIDENCIAS.md`, com versão e hash). A próxima rodada recebe a tabela de consumidores com a marca calculada em código; o modelo a copia para ARQUITETURA.md, e a plataforma confere e completa o que faltar.

## Boundaries & Constraints

**Always:** `INV-13` (cada consumidor com marca confirmado ou suposição) e `INV-27` (evidência usada para apontar consumidores). O modelo nunca recebe o CSV bruto nem valor pessoal (AD-12). O CSV é lido em fluxo, de arquivo temporário, e descartado. Chamadas ao modelo só pelo `ModelProvider` e artefatos só pelo `ArtifactStore`.
Marca: confirmado se o Tech Lead informou ou se o consumidor está na evidência e no código; suposição nos demais.
Só o Tech Lead informa consumidores e envia o CSV. Os três papéis veem.

**Never:** estratégia de banco e satélites (4.3); Datadog e logs de acesso; máquina de estados, fila e retomada (E02); mudar o formato do AD-12, o teto simples, as versões e a rejeição da 4.1; guardar o CSV bruto; mascarar aplicação, host, login e banco que não casam com padrão pessoal.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E04-REQ-09 | Consumidor informado | "Faturamento" informado, ausente do código | Marca confirmado no mapa | — |
| E04-REQ-10, INV-27 | CSV válido | 2 aplicações, 3 logins, UTF-8, UTF-16 ou com BOM, separador `,` `;` ou tab | Resumo por aplicação, host, login e banco com contagem; período mostrado; `EVIDENCIAS.md` versão 1 com hash; arquivo bruto removido | — |
| E04-REQ-08 | Só na evidência | Aplicação no CSV, fora do código e não informada | Marca suposição | — |
| E04-REQ-08 | Evidência e código | Nome da aplicação aparece num arquivo lido do legado | Marca confirmado | — |
| E04-REQ-08 (OKR-4) | Modelo omite um informado | 3 informados, 2 no texto | Medida 3 informados / 2 no mapa; plataforma acrescenta o omitido, marcado | — |
| E04-REQ-11 | Coluna ausente | CSV sem `QtdExecucoes` | Recusado com as colunas faltantes; nada enviado ao modelo | 422 `evidence_columns` |
| E04-REQ-11 | Grande, vazio, contagem ou texto inválidos | CSV acima do máximo; sem linhas; `QtdExecucoes` não inteiro; bytes inválidos | Recusado com o motivo | 422 `evidence_too_large`, `evidence_empty`, `evidence_count`, `evidence_encoding` |
| E04-REQ-12 | Dado pessoal | e-mail, CPF, CNPJ, telefone em qualquer coluna; `WHERE nome = 'Maria' AND id = 7` | Prompt e `EVIDENCIAS.md` só com marcadores; login de serviço intacto | — |

</frozen-after-approval>

## Code Map

- `backend/app/discovery/runner.py` -- `_run` monta o contexto (`extra`, `budget`); `ARCH_INSTRUCTIONS` define a seção de integrações; ponto de conferência da medida e do complemento, como `DOTNET_NOTE` (INV-32).
- `backend/app/discovery/router.py` -- `summary`, papéis `Lead`/`Viewer`, upload em fluxo de `add_source` (modelo do envio do CSV), `ArtifactName` e `get_artifact`.
- `backend/app/discovery/models.py` -- `Project` (campos novos), `Discovery` (medida), `ArtifactVersion` (guarda `EVIDENCIAS.md`).
- `backend/app/discovery/ingest.py` -- `select_files` devolve os textos lidos; a busca do nome no código usa esses textos.
- `backend/app/config.py` -- limites da evidência. `backend/migrations/versions/0003_discovery.py` -- modelo da migração 0004.
- `frontend/components/Discovery.tsx`, `frontend/lib/discovery.ts`, `frontend/lib/settings.ts` -- painel, chamadas e mensagens. Orientação de captura: seção "Orientação de exportação do SQL Profiler" do arch spine.
- Não mudar: `usage.py`, `store.py`, `crypto.py`, `bedrock.py`.

## Tasks & Acceptance

**Execution:**
- [x] `backend/app/discovery/evidence.py` -- novo: detecta codificação e separador, valida colunas, lê em fluxo, mascara, agrega, limita a 200 consumidores e gera o `EVIDENCIAS.md` -- AD-12, E04-REQ-10/11/12
- [x] `backend/app/config.py`, `models.py`, `backend/migrations/versions/0004_evidence.py` -- limites; `Project.consumers`, `evidence_period`, `evidence_stats`; `Discovery.consumers_total`, `consumers_in_map`, `evidence_version` -- dados da 4.2
- [x] `backend/app/discovery/router.py` -- `PUT /{id}/inputs` (consumidores e período), `POST /{id}/evidence` (fluxo para arquivo temporário, removido ao fim), `summary` com os campos novos, leitura de `EVIDENCIAS.md` -- E04-REQ-09/10
- [x] `backend/app/discovery/runner.py` -- tabela de consumidores com marca em código, contexto e instruções, medida, complemento do omitido -- E04-REQ-08, OKR-4, INV-13/27
- [x] `backend/tests/test_evidence.py`, `test_discovery.py`, `fixtures/profiler-sample.csv` -- casos da matriz; teste sobre o prompt enviado, com dado pessoal plantado em todas as colunas -- risco alto
- [x] `frontend/lib/discovery.ts`, `lib/settings.ts`, `components/Discovery.tsx`, `Discovery.test.tsx` -- painel de consumidores, período e CSV com orientação; medida no resumo; mensagens de erro
- [x] `docs/DECISIONS.md`, `deferred-work.md` -- decisões e adiados

**Acceptance Criteria:**
- E04-REQ-10: WHEN o CSV é aceito, a plataforma shall remover o arquivo temporário e guardar só `EVIDENCIAS.md`.
- E04-REQ-12: A plataforma shall enviar ao modelo apenas texto sem e-mail, CPF, CNPJ, telefone e valores do SQL.
- E04-REQ-08 (OKR-4): WHEN a Descoberta termina, a plataforma shall gravar `consumers_total` e `consumers_in_map` da rodada.
- INV-13: A plataforma shall garantir em ARQUITETURA.md uma linha com marca para cada consumidor informado e da evidência.
- INV-27: O Agente de Descoberta shall receber o resumo da evidência na rodada seguinte ao envio.

## Implementation Notes

Implementado direto, sem subagente. Arquivos: `evidence.py` (novo), `0004_evidence.py` (novo), `config.py`, `models.py`, `router.py`, `runner.py`, testes (`test_evidence.py`, `test_discovery.py`, `profiler-sample.csv`), frontend (`Discovery.tsx`, `discovery.ts`, `api.ts`, `settings.ts`, teste) e `docs/DECISIONS.md`. Verificado no Bedrock real com o Ergo (`us.amazon.ergo-1.0`, 32 mil tokens de saída), PostgreSQL 16.2 e o `locadora`: CSV ruim recusado com as colunas faltantes, CSV bom resumido, 2 de 2 informados no mapa, zero dado pessoal em qualquer arquivo gravado, pasta temporária vazia. Surpresa: o Ergo notou sozinho que `email`, `cpf` e `tel` não existem no DDL.

## Plan Change Log

## Review Triage Log

Revisão quick, 14 achados do revisor independente: 9 corrigidos, 3 rejeitados, 2 adiados.

| Veredito | Rota | Achado e evidência |
|---|---|---|
| medium | patch | SQL multilinha entrava sem achatar no Markdown e no prompt. Corrigido com `flat` em comando e colunas; teste. |
| medium | patch | Aspas duplas e comentários `--` e `/* */` não eram mascarados. Corrigido; teste. |
| medium | patch | "Está no mapa" era busca de texto no documento inteiro e inflava a medida do OKR-4. Agora exige uma linha com o nome e uma marca; teste. |
| medium | patch | A tabela era cortada em 200 sem aviso e perdia consumidores da evidência. Corte removido (máximo 300); teste. |
| low | patch | O orçamento usava uma tabela diferente da enviada. Reserva com `assume_code=True`. |
| low | patch | Nome e nota com quebra de linha passavam ao prompt. Achatados ao salvar; teste. |
| low | patch | A linha do erro do CSV era a do registro, não a física. Usa `reader.line_num`; teste. |
| low | patch | Testes sem dado pessoal em todas as colunas, sem CNPJ no prompt, sem 409 e sem limpeza do temporário. Adicionados. |
| low | patch | Formulário sem os limites de 100, 120 e 300 e sem atualizar o texto após o servidor ajustar. Corrigido. |
| false | rejeitado | Nome só com espaços: o `str_strip_whitespace` do pydantic roda antes do `min_length`, e o nome vazio é recusado. |
| low | rejeitado | Telefone mascara 8 dígitos seguidos em host ou app: é a regra aprovada ("telefone em qualquer coluna"). E-mail sem ponto no domínio e milhar no CSV: improváveis, correção maior que o ganho. |
| false | rejeitado | Valores entre colchetes: são identificadores de objeto, não valores. |
| medium | defer | Nomes sem aspas (`@nome = Maria`, `EXEC p Maria`) não são detectáveis por padrão. |
| low | defer | Um processo morto no meio do envio deixa o CSV bruto em `data/tmp`; falta limpeza na partida. |

## Design Notes

- **Marca em código, não no modelo.** `in_code` = nome da aplicação (≥3 caracteres, sem diferenciar caixa) aparece em algum arquivo lido. O modelo copia a marca da tabela; o texto do legado já está no contexto.
- **Complemento:** consumidor ausente do texto recebe linha em `## Consumidores acrescentados pela plataforma` (mesmo padrão do INV-32). A medida conta antes do complemento, para continuar honesta.
- **Quando entra:** a evidência vale na próxima rodada. Depois de "Descoberta pronta", o Tech Lead a aplica pela rejeição com comentário (4.1); permitir rodar de novo sem rejeitar é do E02.
- **Máscara:** em `ComandoResumido`, texto entre aspas e números inteiros viram `?`; e-mail, CPF, CNPJ e telefone viram `[EMAIL]`, `[CPF]`, `[CNPJ]`, `[TELEFONE]` em todas as colunas, antes de agregar.
- **Ordem do orçamento:** o resumo e a tabela entram em `extra`, que já reduz o orçamento do texto do legado.

## Verification

**Commands:**
- `uv run --no-project --python 3.13 --with-requirements <req> python -m pytest -q` (em `backend`) -- expected: todos passam, incluindo o teste do prompt sem dado pessoal
- `npx vitest run` pelo PowerShell (em `frontend`) -- expected: todos passam

**Manual checks (if no CLI):**
- Descoberta real com o Ergo no `locadora` e um CSV de exemplo com e-mail e CPF: consumidores no mapa com a marca certa, arquivo fora do formato recusado com o motivo, prompt e `EVIDENCIAS.md` sem dado pessoal, tela com painel e medida.
