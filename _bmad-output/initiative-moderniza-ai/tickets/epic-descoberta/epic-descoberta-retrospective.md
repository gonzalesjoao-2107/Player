---
epic: epic-descoberta
date: 2026-12-17
verdict: accepted-with-open-items
criteria: declared
headless: false
---

# Retrospectiva do E04 — Descoberta do legado

## Epic summary

| Ticket | Status | Faixa do plano (baseline → fim) | Cobre |
| --- | --- | --- | --- |
| 4.1 O Tech Lead recebe ARQUITETURA.md e HISTORIAS.md de um legado | done | `e6b0177` → `5d90a11` (5 commits, 2 merges) | REQ-01..07, 16, 18..22; INV-9, INV-31, INV-32 |
| 4.2 O mapa de dependências mostra cada consumidor com suas evidências | done | `5d90a11` → `60587af` (6 commits, 3 merges) | REQ-08..12; INV-13, INV-27; OKR-4 |
| 4.3 O Tech Lead e o Arquiteto decidem a estratégia do banco | done | `60587af` → `df21941` (4 commits, 2 merges) | REQ-13..15; INV-14, INV-21, INV-22, INV-23 |

- `pending_tickets` vazio. Os três tickets foram marcados `done` em 2026-12-17 (commit `516ddbe`, ainda numa branch local, fora da main).
- Todas as baselines estão na história da `main`; as faixas são as recorridas do plano 4.1 → 4.2 → 4.3, a última até o merge do PR #14. A faixa da 4.2 inclui o refinamento da 4.3 (`docs`, PR #12), por ser anterior ao plano da 4.3.
- `tickets.py trace`: limpo. Nenhum REQ descoberto, nenhum OKR sem mapa, nenhum plano com ID faltando. OKR-1 → 4.1; OKR-4 → 4.2 (a 4.3 também o reivindica).
- Correções fora das histórias, mas do épico: PR #9 (tokens de cache do Ergo, `2a95451`), PR #11 (SQL do Profiler estoura o cartão, `bd394fd`) e PR #14 (botões de opção da estratégia, `56621a3`).
- Evidência disponível: épico, 3 histórias, 3 planos (com Review Triage Log das 3), `git_evidence.py` por faixa, `docs/DECISIONS.md`, `deferred-work.md`, a retrospectiva do E01 e a conversa desta sessão como registro (execuções reais e validações no navegador). Ausente: registros separados por ticket das sessões da 4.1; o epic não tem pasta de run (`<type>-*/`) nem companion além do arch spine.
- Volume do épico (somando não-merge, `files` de `git_evidence.py`): maiores acréscimos em `backend/tests/test_discovery.py`, `backend/app/discovery/router.py`, `runner.py`, `evidence.py`, `ingest.py` e `frontend/components/Discovery.tsx`.

## Findings

### Reconciliação spec ↔ implementação

1. **`E04-REQ-22` está duplicado no épico.** Duas linhas usam o mesmo ID ("Teto simples" e "Motivo do teto"). Fonte: `epic-descoberta.md` linhas 69 e 70. O `trace` enxerga um ID só e a 4.1 declara `E04-REQ-22` uma vez, então a segunda cláusula (motivo e consumo ao interromper) não tem ID próprio rastreável. A implementação existe (`limit_tokens`, `limit_cost` com `detail.consumed`/`limits`, mensagem na tela). **Disposição: reconciliar a spec** (renumerar a segunda para `E04-REQ-23` e cobrir na 4.1). **Prevenção:** `spec_lint` ou `trace` deveria acusar ID repetido no mesmo épico.
2. **INV-22 está entregue pela metade, por desenho.** O épico diz que a plataforma "exige" a confirmação dos dois na dupla aprovação; a 4.3 registra a escolha e a confirmação de cada papel e deixa o bloqueio ao E03 (`story ...estrategia-do-banco.md`, Invariants & Boundaries). Fonte também: `deferred-work.md` (confirmação sem a escolha que o aprovador viu). **Disposição: aceitar no E04, com ação no E03** (item de ação 5).
3. **OKR-4 só tem medida para o nível "Passable".** O nível "Good" ("as achadas no código e nos logs do banco") não tem medida: `consumers_total` e `consumers_in_map` contam só os informados (`runner.py`, fim de `_run`). **Disposição: aceitar**; a medida do nível Good pode usar o `consumer_map` que a 4.3 passou a gravar.
4. **REQ-13..15 e REQ-08..12 estão atendidos.** Cada um tem teste ou verificação registrada nos planos (matrizes da 4.2 e da 4.3 auditadas; execuções reais com o Ergo). O registro do banco mantido lista os bancos de cada aplicação juntos, num campo (Open question da 4.3, já em `deferred-work.md`).

### Verificação e comportamento

5. **O caminho de produção (fila Celery e worker) nunca foi exercitado no épico inteiro.** Todas as execuções usaram `MODERNIZA_DISCOVERY_INLINE=true`; só o erro `queue_unavailable` foi simulado. Fonte: `router.py` `start_round` (linhas ~298–303), `worker.py` (`moderniza.discovery.run`), `docker-compose.yml` (worker e volume `appdata`), `tests/test_discovery.py` (fixture `env` com `INLINE=true`). O Docker segue sem subir (ação 3 da retrospectiva do E01 ainda aberta). **Disposição: adiar com prova exigida:** `docker compose up --build` e uma Descoberta pelo worker, com a API e o worker enxergando o mesmo diretório de dados.
6. **Um processo morto no meio da rodada deixa o projeto preso em "Descobrindo".** Observado em 2026-12-17: o projeto 2 do banco de validação, interrompido ao parar a execução acidental do script, continuou em "Discovering" na tela. Fonte: sessão no navegador; o épico já trata a retomada como do E02 (Boundaries, touch point "orquestrador e estados"). **Disposição: adiar para o E02**, com a conferência de que o E02 cobre rodada presa (item 6).
7. **A limpeza de `data/tmp` na partida continua adiada** (4.2). Fonte: `deferred-work.md`. **Disposição: adiar.**

### Custo e qualidade do modelo (peso pedido pelo usuário)

8. **O preço do Ergo ainda é provisório.** Os registros de uso gravam 0,0005 USD de entrada e 0,002 USD de saída por mil tokens e câmbio 5,5. Fonte: `docs/DECISIONS.md` (bullet do Ergo, "preço oficial… ainda precisa ser conferido"); resposta de `/usage` da execução da 4.3. Com isso, o custo em R$ e o teto de custo (E04-REQ-21/22) só valem como ordem de grandeza. **Disposição: fix now (ação 2).**
9. **Custo medido, com o preço provisório.** No `locadora`, com o CSV de exemplo: a primeira rodada (2 chamadas) custou cerca de R$ 0,30 e a rodada de migração (17,6 mil + 5,5 mil tokens de entrada, 11,3 mil + 10,5 mil de saída) cerca de R$ 0,30. Fonte: `/usage` da execução em 2026-12-17. A segunda chamada (HISTORIAS.md) é de 40 a 45% do custo de cada rodada. O `locadora` é pequeno; um legado real pesa mais.
10. **Cada rodada refaz os dois documentos.** Uma rejeição ou uma mudança de estratégia regenera `HISTORIAS.md` mesmo quando só uma seção de ARQUITETURA.md mudou. Fonte: `runner.py` `_run` (as duas chamadas `provider.converse`). **Disposição: adiar para o E02** (custos), como oportunidade: regenerar as histórias só se as regras RN mudaram.
11. **Armadilha de configuração do Ergo.** O raciocínio do modelo conta como saída; com 8 mil ou 16 mil `max_tokens` a rodada falhou (`output_truncated`), e com 32 mil funcionou. O padrão do agente é 2048 (`schemas.py:41`) e a regra `token_limit ≥ 2 × max_tokens` esvazia o contexto se não for respeitada. A tela mostra a mensagem do erro ("aumente o máximo de tokens"), mas a orientação para modelos que raciocinam só está em `docs/DECISIONS.md`. **Disposição: ação 7.**
12. **Qualidade observada (positiva).** O Ergo gerou regras RN rastreáveis, separou confirmado de suposição, apontou colunas do SQL ausentes do DDL (`email`, `cpf`, `tel`), notou que `Sistema [CNPJ]` aponta para outro banco, marcou a aplicação principal como "adaptação: nenhuma" e ordenou as 6 satélites por execuções e porte. Fonte: execuções reais da 4.2 e da 4.3 (`ARQUITETURA.md` v2 do projeto 1). **Limite da evidência:** só um legado minúsculo foi testado (4 a 5 regras). A pergunta aberta dos legados de referência (`epic-descoberta.md`, Notes) continua sem resposta, então qualidade e custo em escala real são extrapolação. **Disposição: manter a Open question (ação 9).**

### Agregados

13. **Dado pessoal em texto livre: a máscara é aplicada campo a campo, não num ponto único.** Nome, nota, período e justificativa da estratégia passam por `mask_name` (`runner.py` linhas ~126–196). A volumetria (`str(project.volumetry)`, `runner.py:109`) e o comentário de rejeição do aprovador (`runner.py:96`, via `previous_context`) chegam ao prompt sem máscara. Cada revisão achou um caminho esquecido (4.2: aspas e comentários; 4.3: a justificativa pelo comentário da rodada). **Disposição: fix now (ação 1).** **Prevenção:** uma única função que monta texto livre para o prompt e aplica a máscara.
14. **Tamanho.** `backend/tests/test_discovery.py` tem 812 linhas misturando 4.1, 4.2 e 4.3; a retrospectiva do E01 marcou ~600 como ponto de separar. `router.py` tem 423 linhas, `runner.py` 357 (monta prompt, mapa, registro e plano) e `Discovery.tsx` 290 com cinco componentes. Nenhum é god-class. **Disposição: separar o arquivo de testes por história (ação 8); aceitar o resto**, reavaliando quando o E05 mexer em `runner.py`.
15. **Duplicação.** O achatamento de espaços (`" ".join(x.split())`) existe em `evidence.flat`, duas vezes em `router.py` e em `runner.cell`; `complete_map` (4.2) e `complete_plan` (4.3) têm a mesma forma com regras de casamento diferentes, e só a segunda exige que a linha comece pelo nome. Fonte: `evidence.py:45`, `router.py` (`set_inputs`, `set_strategy`), `runner.py`. **Disposição: aceitar o achatamento; o `complete_map` está adiado** (`deferred-work.md`).
16. **Delta de arquitetura.** Sem ciclo novo: `router → runner → (evidence, ingest, models, store, usage)`, e o frontend usa só `lib/discovery.ts`. Uma divergência de camada: o `router` chama `runner` para persistir (`save_artifact`, `latest`, `render_registry`) e formatar texto. **Disposição: aceitar**; mover para um módulo de serviço quando o E02 criar o orquestrador.
17. **Formato de erro.** `router.py` mistura erros com `{code, field}` e texto simples (`strategy_not_offered`, `not_allowed`). `settings.ts` trata os dois. Já aceito na retrospectiva do E01. **Disposição: aceitar.**

### Itens já adiados e rastreados

`deferred-work.md` tem 13 entradas de plano do E04 (3 da 4.1, 4 da 4.2, 5 da 4.3, mais as do E01): nomes sem aspas no SQL, nome curto na busca no código, limpeza de `data/tmp`, conferência de `complete_map`, confirmação sem a versão da escolha, vários bancos por aplicação e consumidores fora do corte do resumo.

### Lições de processo

- **Dois defeitos visuais só apareceram no navegador, depois de tudo verde e do merge** (SQL que estoura o cartão, PR #11; botões de opção desalinhados, PR #14). Os testes jsdom não medem layout. **Lição:** nas histórias com tela, validar no navegador antes de abrir o PR.
- **Trocar o modelo depois do merge da 4.1 trouxe três incompatibilidades** (perfil de inferência, tokens de raciocínio, tokens de cache) corrigidas no PR #9. **Lição:** verificar cada história com o modelo escolhido para o épico antes do merge.
- **A revisão independente achou defeito real em todas as histórias** (4.2: 9 correções, 4.3: 3 de grau médio), e a mesma classe voltou (máscara, casamento por nome). **Lição:** manter a revisão `quick` pelo menos em risco médio ou alto, e tratar a repetição como sinal para centralizar (achado 13).
- **Dois erros de execução custaram tempo e centavos:** rodar de novo, por engano, um script que chama o Bedrock pago (o `head -0` não impede a execução), e a corrupção de `\n` em scripts por heredoc (4.2 e 4.3). **Lição:** scripts que chamam API paga ganham uma trava; textos com barra invertida vão pela ferramenta de edição.
- Registro de sessão: só a conversa desta sessão foi usada como registro; as sessões da 4.1 não têm registro separado.

## Behavior verification

Exercitado em sessões do épico, não de novo nesta retrospectiva (para não gastar chamadas do Bedrock):
- **4.1:** legado `locadora` por Git, com Nova Lite e depois Ergo, PostgreSQL 16.2: documentos gerados, `.NET 10` garantido, medida das regras gravada. Três defeitos que os testes com modelo simulado não pegaram (plano 4.1, Implementation Notes).
- **4.2:** Ergo e o CSV de exemplo: CSV sem coluna recusado, CSV bom resumido, 2 de 2 informados no mapa, nenhum dado pessoal em arquivo algum, pasta temporária vazia. No navegador (2026-12-17): consumidores, período, envio do CSV e orientação do SQL Profiler; um defeito visual corrigido.
- **4.3:** Ergo: "manter" gravou `BANCOS-MANTIDOS.md` sem chamada ao modelo; "migrar" gerou rodada 2 com as 6 satélites e prioridade. No navegador, como Arquiteto: escolha trocada para "manter", confirmação gravada, aba do registro com o documento; um defeito visual corrigido.

Não exercitado: o caminho de fila (Celery e Redis) e o `docker compose up`; a tela vista como Tech Lead (confirmar a escolha) e como Gestor (só jsdom); legados maiores que o `locadora`; a troca de idioma na tela de projetos.

## Previous-retro follow-through

Retrospectiva anterior: `epic-fundacao-configuracoes-parametros-retrospective.md` (E01, aceito com itens abertos).

| # | Item e dono | Landou? Evidência |
| --- | --- | --- |
| 1 | Reconciliar o épico: REQ-15, 16 e 19 passam a "guardar e expor" (Sofia) | Sim. `epic-fundacao-configuracoes-parametros.md` (linha 100, Decision de 2026-12-16) e REQ-15/16/19 reescritos; PR #7 (`e6b0177`). |
| 2 | Conferir se o E02 tem requisitos para aplicar metas, limites e preço, e fixar a versão dos parâmetros por execução (Sofia) | Sim. `epic-orquestrador-painel-custos.md` E02-REQ-08 (versões fixadas por execução), E02-REQ-09 e E02-REQ-10 (consumo e limites) e a Decision da linha 73. |
| 3 | Migração `0002` no PostgreSQL e `docker compose up --build` completo (Tech Lead) | Em parte. As migrações 0003, 0004 e 0005 rodaram em PostgreSQL 16.2 sem Docker, nas sessões do E04. Sem evidência de `docker compose up` completo (worker, Redis, PostgreSQL 18). |
| 4 | Conferir idioma e tema no navegador (Tech Lead) | Sim, já registrado como verificado na retrospectiva do E01. |
| 5 | Construir o E02 pelo `bmad-build`, plano antes do código (Equipe) | Aplicado ao E04: as 3 histórias têm plano com `baseline_revision`, revisão e triagem. O E02 ainda não começou. |
| 6 | Marcar as histórias 1.1 a 1.3 como concluídas quando 3 e 4 passarem (Sofia) | Feito em 2026-12-17 por pedido do usuário (commit `516ddbe`, branch local), embora a ação 3 siga em parte. |

## Action items

| # | Ação | Dono | Tipo |
| --- | --- | --- | --- |
| 1 | Aplicar `mask_identity` à volumetria e ao comentário de rejeição antes do prompt, com teste; considerar uma única função que monte o texto livre do prompt | Dev (Amelia) | Remediação — proposta |
| 2 | Conferir o preço oficial do Ergo e gravar em Parâmetros | Tech Lead | Verificação |
| 3 | Subir o `docker compose up --build` e rodar uma Descoberta pelo worker (sem `INLINE`) | Tech Lead | Verificação — bloqueada pelo Docker |
| 4 | Renumerar a segunda cláusula `E04-REQ-22` do épico e cobri-la na 4.1 | Sofia (`bmad-agent-po`) | Reconciliação de spec — proposta |
| 5 | Garantir que o E03 exige as duas confirmações da estratégia e amarra a confirmação à versão da escolha | Sofia | Reconciliação de spec — proposta |
| 6 | Garantir que o E02 cobre rodada presa em "Descobrindo" (retomada) | Sofia | Reconciliação de spec — proposta |
| 7 | Orientar na tela do agente o `max_tokens` para modelos que raciocinam, ou fixar um padrão por modelo | Sofia (candidato a história do E01 ou E02) | Spec — proposta |
| 8 | Separar `test_discovery.py` por história | Dev | Remediação — proposta |
| 9 | Definir os legados de referência para medir qualidade e custo (Open question do épico) | Dono do produto | Pergunta aberta |
| 10 | Avaliar regenerar `HISTORIAS.md` só quando as regras RN mudarem, no E02 (custos) | Sofia | Oportunidade |
| 11 | Validar telas no navegador antes do PR e verificar cada história com o modelo do épico antes do merge | Equipe | Processo |

Nenhuma ação foi aplicada nesta retrospectiva.

## Decision records

Nenhuma decisão passa no teste de registro. As candidatas (a marca confirmado/suposição calculada em código; o CSV bruto nunca guardado; escolha "migrar" como nova rodada do modelo e "manter" sem modelo; Ergo só por perfil de inferência) já estão em `docs/DECISIONS.md` (seções 4.1, 4.2 e 4.3). Nenhum `adr-*.md` foi escrito.

## Acceptance verdict

**Accepted-with-open-items** (critérios declarados).

Done when:
1. Um legado de exemplo gera os dois documentos e cada regra RN tem história ligada (OKR-1): atendido com ressalva. A medida é gravada por rodada e os testes cobrem 100%; as execuções reais registram regras ligadas, mas o planos não anotam a razão exata com o Ergo.
2. O mapa lista cada consumidor conhecido, com marca (OKR-4, INV-13): atendido (4.2: 2 de 2 informados com o Ergo; marca calculada em código).
3. Com 2 ou mais aplicações no mesmo banco, a escolha aparece e a decisão fica registrada (INV-21, INV-22, INV-23): atendido (4.3: Ergo, API e navegador). O bloqueio da aprovação sem as duas confirmações é do E03.
4. Uma rejeição com comentário gera nova versão sem perder a anterior (INV-31): atendido (testes; rodada 2 do `locadora` com versões 1 e 2 listadas na tela).

Todos os requisitos E04-REQ-01..22 têm teste ou verificação registrada; INV-9, INV-13, INV-14, INV-21, INV-23, INV-27, INV-31 e INV-32 estão cobertos; INV-22 está coberto até o limite do E04. Os itens abertos são de verificação (fila e Docker), de spec (ID duplicado; E02 e E03) e uma correção pequena (máscara de texto livre), sem defeito bloqueante aberto.

## Open questions

- Quais legados servem de referência para medir qualidade e custo (dono: produto)? Hoje só há o `locadora`.
- Qual é o preço oficial do Ergo por mil tokens?
- O Tech Lead aceita o E04 com a fila e o Docker ainda sem verificar, ou quer fechar a ação 3 antes de seguir para o E02?
