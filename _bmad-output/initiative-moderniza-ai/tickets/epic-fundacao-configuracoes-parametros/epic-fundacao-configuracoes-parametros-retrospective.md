---
epic: epic-fundacao-configuracoes-parametros
date: 2026-12-16
verdict: accepted-with-open-items
criteria: declared
headless: false
---

# Retrospectiva do E01 — Fundação, configurações e parâmetros

## Epic summary

| Ticket | Status | Plano (baseline → fim) | Cobre |
| --- | --- | --- | --- |
| 1.1 A equipe sobe a plataforma e entra com o seu papel | built | `cc74938` → `d954560` (inferido) | REQ-01..07 |
| 1.2 O Tech Lead configura os agentes e a AWS e testa o Bedrock | built | `d954560` → `745fbdc` (9 commits, 2 PRs) | REQ-08..14, INV-9 |
| 1.3 O Tech Lead e o Gestor ajustam metas, limites e preço do token | built | `745fbdc` → `cdc7bdc` (3 commits, 1 PR) | REQ-15..19, INV-16 |

- Nenhum ticket pendente (`pending_tickets` vazio). Os três continuam em `built`, não em `done`.
- `tickets.py trace`: limpo. Nenhum REQ descoberto, nenhum OKR sem mapa, nenhum plano com ID faltando. OKR-1, OKR-2 e OKR-3 mapeados à 1.3 por REQ-15.
- Evidência disponível: epic, 3 histórias, 3 planos, `git_evidence.py` por faixa, `docs/DECISIONS.md`, `deferred-work.md`, Code Review da 1.2 e o registro desta sessão (1.2 e 1.3). Ausente: registro das sessões da 1.1 e retrospectiva anterior (este é o primeiro épico).
- Nota de atribuição: a faixa da 1.1 contém o commit `9614d90` ("wip: configurações… e piloto Locadora"), que é o código de 1.2 e 1.3 escrito com o ChatGPT fora do fluxo. Os números por ticket da 1.1 incluem esse código.

## Findings

### Reconciliação spec ↔ implementação

1. **REQ-15, REQ-16 e REQ-19 do épico pedem "aplicar" e "usar nos cálculos"; a história 1.3 entregou "guardar e expor".** Fonte: epic `Requirements` (REQ-15 "aplicar o novo valor nas próximas execuções", REQ-19 "usar o novo preço nos cálculos seguintes") contra a 1.3 `Requirements` e `Invariants & Boundaries` ("aplicar… é do E02") e `docs/DECISIONS.md`, seção Concorrência. A divisão é coerente e decidida, mas o épico não foi atualizado. O `trace` mostra OKR-1..3 como "movidos" pela 1.3, e o código só guarda as metas; a medição ("lido a cada execução") só existe quando o E02 aplicar. **Disposição: reconciliar a spec.** O texto do épico deve dizer "guardar" no E01 e o E02 deve ser o dono de aplicar.
2. **Campos salvos e ainda sem efeito:** `token_limit`, `cost_limit_brl`, `guardrail_id`, `knowledge_base_id` e `max_cycles` são validados e guardados, e nenhum código os aplica. Fonte: `backend/app/configuration/schemas.py`; nota do épico de 2026-12-15 (fora do escopo do E01). **Disposição: aceitar no E01**, com ação no E02 (item 2 abaixo).
3. **REQ-14 sem cifragem.** O épico pedia credencial cifrada na redação original; a decisão de 2026-12-15 passou para "só referência de perfil e papel". Fonte: epic `Notes`, 1.2 plan Verification (resposta da API e banco sem campo de credencial). **Disposição: desvio aceito, já registrado.** Não reportar de novo.

### Verificação e comportamento

3. **Banco de produção nunca exercitado com a configuração.** A migração `0002_configuration.py` só rodou em SQLite (testes e verificação pela tela). O `docker compose up --build` com PostgreSQL foi verificado na 1.1, antes de existir a tabela de configurações. Fonte: 1.1 plan Implementation Notes (compose com 5 serviços saudáveis); `backend/migrations/versions/0002_configuration.py` (`sa.JSON`, sem tipo específico de dialeto, baixo risco). Nesta retrospectiva o Docker Desktop estava desligado e não foi possível verificar. **Disposição: adiar com prova exigida:** `docker compose up --build` e salvar uma configuração.
4. **Idioma e tema sem verificação em navegador.** "Done when" pede troca sem recarregar. A 1.1 registra "não verificado em navegador". Nas sessões da 1.2 e 1.3 a tela abriu em PT, mas a troca EN/PT e claro/escuro não foi exercitada. Fonte: 1.1 plan Implementation Notes. **Disposição: adiar com prova exigida.**
5. **Defeitos reais no código de fora do fluxo.** A revisão da 1.2 achou 2 defeitos reais (motivo da recusa de validação perdido; catálogo com erro 500 sem `modelName`) e 10 lacunas de teste, com 23 testes de backend passando. Fonte: 1.2 plan, seção Code Review, 12 correções no commit `c550538`. Foram corrigidos. **Disposição: feito.**

### Agregados

- **Tamanho:** `backend/tests/test_configuration.py` tem 414 linhas misturando 1.2 e 1.3; `frontend/components/Settings.tsx` tem 243 linhas (`AwsForm` e `AgentForm` no mesmo arquivo). Nenhum chega ao tamanho de god-class. **Disposição: aceitar; separar o teste por assunto se passar de ~600 linhas.**
- **Duplicação:** os testes de componente repetem o stub de `fetch` (`route` em `Settings.test.tsx`, `serve` em `ParametersForm.test.tsx`). **Disposição: aceitar até um terceiro uso; então extrair um helper.**
- **Divergência de padrão:** erros de API em dois formatos (`detail` texto e `{code, field}`); `frontend/lib/api.ts` trata os dois. **Disposição: aceitar.**
- **Dependências entre tickets:** nenhum ciclo novo; a 1.3 reaproveita o `save()` e o histórico da 1.2 sem acoplamento além do `Revision`.

### Itens já adiados e tracked

`deferred-work.md` (login sem limite de tentativas), e as rejeições de baixa gravidade da revisão da 1.2 (`ExternalId` no `assume_role`, limite de taxa do teste pago) seguem como endurecimento fora do E01.

## Behavior verification

Exercitado nesta sessão, com API local (SQLite temporário) e navegador via DevTools, e Bedrock real:
- Tech Lead: AWS salva, 75 modelos e 104 perfis listados na conta real, modelo digitado, teste de conexão pela tela ("OK", 1453 ms), três falhas com causa (1.2 plan).
- Gestor: piso das regras 95 → 96, histórico "v1 · gestor · 95 → 96", faixa inválida recusada; Arquiteto 403 na leitura, histórico e escrita (1.3 plan).
- Chamada real ao Bedrock pelo AWS CLI (`us.amazon.nova-micro-v1:0`, 577 ms).

Não exercitado: `docker compose up` com PostgreSQL desde a 1.2, e troca de idioma e tema (itens 3 e 4).

## Previous-retro follow-through

Sem retrospectiva anterior: este é o primeiro épico, então não havia itens a conferir.

## Action items

| # | Ação | Dono | Tipo |
| --- | --- | --- | --- |
| 1 | Reconciliar o épico: REQ-15, 16 e 19 passam a "guardar e expor o valor vigente"; "aplicar" fica no E02 | Sofia (`bmad-agent-po`) | Spec reconciliation — proposta |
| 2 | Conferir se o E02 tem requisitos para aplicar metas (OKR), limites de tokens e custo, preço do token e câmbio, e para fixar a versão dos parâmetros por execução (`docs/DECISIONS.md`). Hoje só o INV-11 cita o limite | Sofia | Spec reconciliation — proposta |
| 3 | Migração `0002` no PostgreSQL: **verificada em 2026-12-16** com PostgreSQL 16.2 sem Docker (`pgserver`): `alembic upgrade head`, AWS, agente e parâmetros salvos (v1), 409 na versão antiga e histórico lido. Resta só o `docker compose up --build` completo (worker, Redis e PostgreSQL 18) | Tech Lead | Verificado em parte |
| 4 | ~~Conferir no navegador a troca de idioma, de tema e a persistência após recarregar~~ Feito em 2026-12-16: PT→EN e claro→escuro trocaram sem recarregar (marcador em memória mantido) e persistiram após recarregar (`localStorage`) | Tech Lead | Verificado |
| 5 | Construir o E02 já pelo fluxo `bmad-build` (plano antes do código), sem código prévio fora do BMAD | Equipe | Processo |
| 6 | Marcar as histórias 1.1, 1.2 e 1.3 como concluídas quando 3 e 4 passarem | Sofia | Fechamento |

Nenhuma ação foi aplicada nesta retrospectiva.

## Decision records

Nenhuma decisão passa no teste de registro: as três candidatas (credencial só por referência, "E01 guarda e E02 aplica", direção de arquitetura do ChatGPT) já estão em `docs/DECISIONS.md` e nas Notes do épico. Nenhum `adr-*.md` foi escrito.

## Acceptance verdict

**Accepted-with-open-items** (critérios declarados).

Done when:
1. Um usuário de cada papel entra e só Tech Lead e Gestor alteram metas: atendido (1.1 plan; Gestor e Arquiteto na tela e API, 1.3).
2. Agente testado no Bedrock real, latência e resposta na tela: atendido (1.2 plan).
3. Cobertura das regras de 95% para outro valor pela interface, e o histórico mostra: atendido (1.3 plan, 95 → 96).
4. Nenhuma credencial em texto puro no banco nem na interface: atendido (1.2 plan e 4 testes de API).
5. Idioma e tema trocam sem recarregar: atendido em 2026-12-16 (ação 4: trocou sem recarregar e persistiu após recarregar).

Os 19 REQ têm teste ou verificação registrada; INV-9 e INV-16 estão cobertos. As lacunas abertas são verificação (itens 3 e 4) e reconciliação de spec (itens 1 e 2), sem defeito bloqueante aberto.

## Open questions

- O Tech Lead aceita o épico com os itens 3 e 4 ainda por verificar, ou prefere fechá-los antes de marcar as histórias como `done`?
- O E02 aplica os limites por execução (fixando a versão dos parâmetros), como a nota de `docs/DECISIONS.md` pressupõe?

## Atualização de 2026-12-16

- Ação 4 verificada no navegador (idioma e tema).
- Ação 3 verificada em parte: o Docker Desktop não sobe com a memória livre do notebook (19,8 GB de RAM, 2,4 GB livres). A migração `0002` e as rotas de configuração rodaram num PostgreSQL 16.2 sem Docker. Foi criado `~/.wslconfig` (`memory=4GB`, `processors=2`, `swap=2GB`), que vale após `wsl --shutdown`. Falta rodar o `docker compose up --build` completo (PostgreSQL 18, Redis e worker) quando o Docker subir.
- Veredito: sem mudança (aceito com itens abertos). Os itens restantes são o `compose up` completo (ação 3) e as ações 1, 2 e 6 (Sofia).
