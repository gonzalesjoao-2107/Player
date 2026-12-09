---
title: 'A equipe sobe a plataforma e entra com o seu papel'
type: feature
ticket: '1'
created: '2026-12-09'
status: built
baseline_revision: 'cc7493849e872f6882fc1eed0bc49fa1ece4eaec'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [self-review]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - prototipo/index.html
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-06, E01-REQ-07, INV-16

**Problem:** Não existe código da plataforma. Sem uma base executável com login por papel, as telas de Configurações (S2, S3) e o resto do produto não têm onde rodar nem como proteger a edição de parâmetros.

**Approach:** Criar o esqueleto do monólito modular (FastAPI, worker Celery, PostgreSQL, Redis, Next.js) subindo com `docker compose up`, com login local por papéis, idioma PT/EN, tema claro/escuro e o aviso de backup no primeiro login.

## Boundaries & Constraints

**Always:** `INV-16` (parâmetros editados só por Tech Lead e Gestor): a conferência de papel fica na API, nunca só na interface. Senha com hash argon2id e sessão por cookie seguro com expiração e proteção contra CSRF (AD-11). Módulos de fronteira clara (AD-1). Português é o idioma base.

**Never:** telas de Configurações, aprovações e cadastro de usuários pela interface (S2, S3, E03). Credencial em texto puro no código ou no repositório. Qualquer outro provedor de modelos. Tailwind e shadcn/ui ficam para quando houver componentes que os justifiquem.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-04 | Subida local | `docker compose up` em máquina limpa | API, worker, Redis, PostgreSQL e interface saudáveis; interface abre | Serviço fora do ar: o `healthcheck` do compose reprova |
| E01-REQ-01 | Login válido | Usuário de cada papel, senha correta | Sessão aberta e papel exibido | No error expected |
| E01-REQ-02 | Credencial inválida | Senha errada; usuário inexistente | Mesma resposta nos dois casos, sem dizer o campo errado; nenhuma sessão | 401 genérico |
| E01-REQ-03 | Papel insuficiente | Arquiteto em rota restrita a Tech Lead e Gestor | Acesso negado, nada muda | 403 |
| E01-REQ-05 | Idioma | PT↔EN, depois recarrega | Textos trocam sem recarregar e a escolha persiste | Valor salvo inválido: volta ao PT |
| E01-REQ-06 | Tema | Claro↔escuro, depois recarrega | Tema muda e persiste | Valor salvo inválido: segue o tema do sistema |
| E01-REQ-07 | Aviso de backup | 1º login e 2º login do mesmo usuário | Aviso exibido no 1º; não bloqueia o 2º | Falha ao gravar o aceite: o aviso reaparece |
| INV-16 | Sessão ausente ou expirada | Rota protegida sem cookie | Negado | 401 |

</frozen-after-approval>

## Code Map

Projeto novo: nada a reutilizar. Referência de UX apenas: `prototipo/index.html` (seletor de idioma com bandeiras, variáveis de tema claro e escuro).

- `docker-compose.yml`, `.env.example`, `README.md` -- subida local e instruções
- `backend/` -- FastAPI, Celery e Alembic (Python 3.13)
- `backend/app/identity/` -- usuários, papéis, sessões, aceite do aviso
- `frontend/` -- Next.js 16 (App Router, TypeScript)

## Tasks & Acceptance

**Execution:**
- [x] `backend/pyproject.toml`, `backend/Dockerfile` -- dependências com versões fixadas depois de resolvidas (FastAPI 0.165, SQLAlchemy 2, Alembic, argon2-cffi, Celery 5.6, redis, psycopg 3, pytest) -- base do monólito (AD-1)
- [x] `backend/app/main.py`, `config.py`, `db.py`, `worker.py` -- app FastAPI com `/api/health`, configuração por variáveis de ambiente, sessão do banco e app Celery com tarefa de ping -- subida local
- [x] `backend/app/identity/` (`models.py`, `security.py`, `deps.py`, `router.py`, `seed.py`) -- usuário com papel, sessão no banco, login/logout/`me`/aceite do aviso, dependência `require_roles`, rota restrita de exemplo para Tech Lead e Gestor, carga inicial dos usuários -- REQ-01 a 03, 07
- [x] `backend/migrations/` -- migração inicial de `user` e `session` -- esquema versionado
- [x] `backend/tests/` -- testes da API para REQ-01, 02, 03, 07 e INV-16 (SQLite em memória) -- cobrir a matriz
- [x] `docker-compose.yml`, `.env.example` -- postgres:18, redis:8, api (migra e semeia ao subir), worker, web, com healthchecks -- REQ-04
- [x] `frontend/` (`package.json`, `next.config.ts`, `Dockerfile`) -- Next.js 16 com proxy `/api` para a API -- interface
- [x] `frontend/lib/i18n.ts`, `theme.ts`, `api.ts` -- dicionário PT/EN, persistência em `localStorage`, cliente da API -- REQ-05, 06
- [x] `frontend/app/` (`layout.tsx`, `login/page.tsx`, `page.tsx`) e `components/` (seletores de idioma e tema, aviso de backup) -- login, início com o papel e aviso -- REQ-01, 05, 06, 07
- [x] `frontend/**/*.test.ts` -- testes de i18n e de persistência de idioma e tema -- REQ-05, 06

**Acceptance Criteria:**
- E01-REQ-04: WHEN o time executa `docker compose up`, a plataforma shall subir a API, o worker, o Redis, o PostgreSQL e a interface.
- E01-REQ-01: WHEN um usuário informa credenciais válidas, a plataforma shall abrir a sessão com o papel dele.
- E01-REQ-02: IF as credenciais são inválidas, THEN a plataforma shall recusar o acesso sem indicar qual campo está errado.
- E01-REQ-03: IF um usuário sem o papel exigido acessa uma rota restrita, THEN a plataforma shall negar o acesso.
- E01-REQ-05: WHEN o usuário troca o idioma, a interface shall exibir o novo idioma sem recarregar e lembrar a escolha.
- E01-REQ-06: WHEN o usuário troca o tema, a interface shall aplicar o tema e lembrar a escolha.
- E01-REQ-07: WHEN um usuário entra pela primeira vez, a plataforma shall avisar que o backup não é automático.

## Implementation Notes

- Implementado direto, sem subagente (não autorizado nesta sessão). A revisão foi feita por inspeção pelo próprio implementador, não por lente independente.
- Versões resolvidas diferentes das citadas no plano: FastAPI 0.166.0, Celery 5.7.0, Next 16.5.1, React 19.3.1, Vitest 5.1.2.
- `docker-compose.yml` ganhou `name: moderniza` (o nome da pasta `Player_` gera referência de imagem inválida) e `alembic.ini` ganhou `prepend_sys_path`.
- `vitest.config.mts` (o `.ts` falhava como CJS). `README.md` existente tinha só "Primeiro checkin" e foi substituído.
- Verificado: pytest 15 ok; vitest 6 ok; `npm run build` ok; `docker compose config -q` ok; `docker compose up --build` com 5 serviços saudáveis; login, rota restrita e 401 via proxy da interface em :3000. Não verificado em navegador: troca visual de idioma/tema e o modal.

## Plan Change Log

## Review Triage Log

| Achado | Veredito | Evidência |
|---|---|---|
| Login sem limite de tentativas | defer | Fora do escopo da S1; registrado em deferred-work. |
| Sessões expiradas só são removidas quando usadas | low | Sem impacto funcional; limpeza periódica fica para depois. |
| `COOKIE_SECURE` padrão false | false | Intencional para `localhost` em HTTP; documentado no `.env.example`. |
| Login sem CSRF | false | Rota sem sessão; cookie SameSite=Lax. |

## Design Notes

- **Versões verificadas na web em 2026-12-09:** FastAPI 0.165.1 (3 dez 2026), Next.js 16.3 (linha 16 é a LTS ativa), PostgreSQL 18.x (a 19 acaba de sair; fica a 18 por ser a corrente consolidada), Celery 5.6 (a 5.7 não foi confirmada em fonte oficial), Redis 8.x. Python 3.13. As versões exatas resolvidas vão para o `pyproject.toml` e o `package-lock.json`.
- **Carga dos usuários:** variável `MODERNIZA_SEED_USERS` no formato `usuario:papel:senha;...`, lida uma vez ao subir a API; só cria o que ainda não existe. O login é por nome de usuário, não por e-mail. Papéis: `tech_lead`, `architect`, `manager`.
- **Sessão:** linha no banco, cookie `HttpOnly` e `SameSite=Lax`, expiração configurável; CSRF por cabeçalho dobrado nas rotas que mudam estado.
- **Aviso de backup:** `backup_notice_ack_at` na linha do usuário; a interface mostra o aviso até o aceite e depois deixa um link fixo no rodapé.
- **Idioma e tema:** guardados no navegador (`localStorage`). O português é o padrão; o tema padrão segue o sistema.

## Verification

**Commands:**
- `cd backend && python -m pytest -q` -- expected: todos os testes passam
- `cd frontend && npm test -- --run` -- expected: todos os testes passam
- `cd frontend && npm run build` -- expected: build sem erro
- `docker compose config -q` -- expected: sem erro de sintaxe

**Manual checks (if no CLI):**
- Com o Docker Desktop ligado: `docker compose up --build`, abrir `http://localhost:3000`, entrar com cada papel, trocar idioma e tema, recarregar e conferir que persistem, e ver o aviso de backup apenas no primeiro login.
