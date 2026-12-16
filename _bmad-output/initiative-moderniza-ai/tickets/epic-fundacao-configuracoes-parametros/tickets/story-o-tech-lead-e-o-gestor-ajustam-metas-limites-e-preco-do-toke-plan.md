---
title: 'História 1.3 — Tech Lead e Gestor ajustam metas, limites e preço do token'
type: feature
ticket: '3'
created: '2026-12-15'
status: built
baseline_revision: '745fbdcb2c48cb68f112b021cbc1cf8823ff50ee'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [inline]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
  - docs/diagnostico-aws-e01.md
  - prototipo/index.html
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-15, E01-REQ-16, E01-REQ-17, E01-REQ-18, E01-REQ-19, OKR-1, OKR-2, OKR-3, INV-16

**Problem:** O código de metas, limites, preço do token e histórico (rotas `/api/settings/parameters`, `Parameters`, `ParametersForm`) existe desde o commit 9614d90, fora do fluxo BMAD. A história 1.3 pede que cada linha dos requisitos seja validada contra ele. Um teste de API cobre parte do caminho, mas a tabela de Verification tem casos sem prova: valor vigente intacto após 422 e 409, aplicações por banco menor que 2, salvamento idêntico, modelo repetido, 403 do Arquiteto no histórico e a tela.

**Decisions (2026-12-15):** nível de ajuda HIGH. Trabalho na branch `feat/e01-s3-validacao`. Aplicar limites e preços numa execução é do E02 (história fora do E01); aqui só se guarda e expõe o valor vigente.

**Approach:** Validar o código existente contra os 5 requisitos sem reescrevê-lo. Fechar as lacunas com testes de API e de componente e corrigir só o que divergir do requisito.

**Never:** alterar os agentes e a AWS da 1.2 nem o login da 1.1; aplicar limites ou preços numa execução (E02).

</frozen-after-approval>

## Code Map

- `backend/app/configuration/schemas.py` -- `Target.order` (`threshold_order`), `Parameters` (`shared_db_apps` ge=2, `missing_exchange`, `duplicate_model`, `Money`, valores iniciais 95/98/100, 90/93/95, 90/95/100, R$ 200)
- `backend/app/configuration/router.py` -- `PUT /parameters` (papéis Tech Lead e Gestor), `GET /parameters/history` (20 por página, `previous`), `save()` com 409 e sem registro se igual
- `backend/tests/test_configuration.py` -- `test_parameter_history_and_validation` cobre 95→96, câmbio ausente e ordem; faltam os demais casos da tabela
- `frontend/components/ParametersForm.tsx` -- formulário, preços, histórico (`diff`), "Ver anteriores"
- `frontend/components/Settings.test.tsx` -- padrão de teste de componente (jsdom) a reaproveitar

## Tasks & Acceptance

**Execution:**
- [x] `backend/tests/test_configuration.py` -- testes de API: 422 por ordem das faixas e por aplicações por banco 1 mantêm o valor vigente; mesmo valor mantém a versão sem registro novo; 409 e 422 deixam o vigente; modelo repetido 422 e preço com câmbio salvo; Arquiteto recebe 403 no histórico e ao editar -- E01-REQ-15..19, INV-16
- [x] `frontend/components/ParametersForm.test.tsx` -- teste de componente: histórico mostra autor, anterior e novo; envio dos valores do formulário -- E01-REQ-17
- [x] Validar linha a linha os 5 requisitos contra o código e registrar divergências em Implementation Notes -- Assumption da história

**Acceptance Criteria:**
- E01-REQ-15: IF mínimo, bom e excelente não crescem, THEN a API shall responder 422 e manter o valor vigente.
- E01-REQ-16: IF aplicações por banco é menor que 2, THEN a API shall responder 422 e manter o valor vigente.
- E01-REQ-17: IF o valor é igual ao vigente, THEN a API shall manter a versão sem novo registro.
- E01-REQ-18: IF a versão é antiga, THEN a API shall responder 409 e manter o valor vigente.
- E01-REQ-19: IF há preço e não há câmbio, ou o modelo se repete, THEN a API shall responder 422.
- INV-16: IF o usuário é o Arquiteto, THEN a API shall responder 403 em leitura, histórico e escrita.

## Implementation Notes

Oneshot: só testes novos, nenhuma linha de código de produção mudou.

Validação linha a linha, sem divergência no código:
- REQ-15: `Target.order` recusa faixas que não crescem (`threshold_order`); `Percent` limita a 0..100; o valor salvo vira vigente.
- REQ-16: `shared_db_apps` tem `ge=2`; `report_brl` exige valor maior que zero.
- REQ-17: `save()` não cria revisão se o valor é igual; o histórico traz autor, data, `previous` (padrão na primeira mudança) e valor novo, da mais recente à mais antiga, em páginas de 20.
- REQ-18: 422 (valor inválido) e 409 (versão antiga) não gravam; o vigente continua.
- REQ-19: `missing_exchange`, `duplicate_model` e preço maior que zero. O preço é por mil tokens apenas no rótulo da tela; o servidor guarda `input_usd` e `output_usd`.
- INV-16: Arquiteto recebe 403 na leitura, no histórico e na escrita.

Acrescentado: 5 testes de API e 4 de componente (`ParametersForm.test.tsx`). Resultado: 50 testes de backend e 19 de frontend passando; `tsc --noEmit` limpo.

Observação (não é divergência): a tela envia números como texto e o servidor converte. Provado em teste e já verificado na tela real na 1.2.

Verificação pela tela (2026-12-15, API local com SQLite temporário, navegador via DevTools):
- Gestor vê só "Metas e limites" (sem AWS nem agentes). Piso das regras 95 para 96: "Alterações salvas", versão 1.
- Histórico: "v1 · gestor · 15/12/2026 18:43 · Regras de negócio / Piso · 95 → 96".
- Piso 99 com bom 98: "Os níveis precisam crescer: piso, bom, excelente. (rules)"; nada foi salvo.
- Arquiteto (por API): 403 na leitura, no histórico e na escrita.
- Servidores parados e banco temporário apagado ao final.

## Review Triage Log

- Revisão quick feita em linha, sem subagente (a mudança é só de testes). Nenhum achado: cada linha da tabela de Verification tem teste; um teste novo falhou por erro do próprio teste (autor da 2ª mudança) e foi corrigido.

## Verification

**Commands:**
- `cd backend && uv run --no-project --python 3.13 --with-requirements <dependências> python -m pytest -q` -- expected: todos passam
- `cd frontend && npm test -- --run && npx tsc --noEmit` -- expected: todos passam

**Manual checks (if no CLI):**
- Na tela Metas e limites como Gestor: mudar o mínimo das regras de 95 para 96, abrir o histórico e ver autor, data, 95 e 96; informar um valor inválido e ver a recusa; entrar como Arquiteto e confirmar que não edita.
