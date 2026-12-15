---
title: 'História 1.2 — Tech Lead configura os agentes e a AWS e testa o Bedrock'
type: feature
ticket: '2'
created: '2026-12-15'
status: in-progress
baseline_revision: 'd95456021a0e13c6b2ff7ae56d07bd6b3c613122'
route: oneshot
route_source: auto
risk: medium
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
  - docs/diagnostico-aws-e01.md
  - prototipo/index.html
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-08, E01-REQ-09, E01-REQ-10, E01-REQ-11, E01-REQ-12, E01-REQ-13, E01-REQ-14, INV-9

**Problem:** O código das configurações de AWS e agentes (commit 9614d90) foi escrito fora do fluxo BMAD. A história 1.2 pede que cada linha dos requisitos seja validada contra ele. A suíte atual (23 testes de backend, 9 de frontend) passa, mas não prova alguns casos da tabela de Verification.

**Decisions (2026-12-15):** nível de ajuda HIGH. Trabalho na branch `feat/e01-s2-validacao`. O teste real no Bedrock roda no fim, só com confirmação, na conta 505934456254, região us-east-2.

**Approach:** Validar o código existente contra os 14 requisitos, sem reescrevê-lo. Fechar as lacunas de prova com testes de API e corrigir só o que divergir do requisito.

</frozen-after-approval>

## Code Map

- `backend/app/configuration/router.py` -- rotas `/api/settings` (AWS, agentes, modelos, teste), versão 409, papel Tech Lead
- `backend/app/configuration/schemas.py` -- `AwsConfig` (`extra=forbid`, `role_account_mismatch`), `AgentConfig`, `AGENTS` (ferramentas do servidor)
- `backend/app/configuration/bedrock.py` -- `BedrockProvider`: confere conta via STS, `probe` com 16 tokens e uma tentativa, `translate_errors`
- `backend/tests/test_configuration.py` -- testes existentes; faltam: escrita pelo Arquiteto, papel de outra conta (422), conta efetiva diferente via API em catálogo e teste
- `frontend/lib/settings.ts` -- mapa `errors`; o 422 de ferramenta devolve `detail: "tools"`, sem texto próprio
- `frontend/components/Settings.tsx` -- formulários AWS e agente, restaurar padrão, lista de modelos, digitação manual, teste com confirmação (não alterar sem divergência)

## Tasks & Acceptance

**Execution:**
- [x] `backend/tests/test_configuration.py` -- testes de API: Arquiteto recebe 403 em AWS e agente; papel de outra conta recebe 422; conta efetiva diferente recusa catálogo e teste sem chamar `converse` -- E01-REQ-08, REQ-13
- [x] `frontend/lib/settings.ts` -- texto PT/EN para o código `tools`, com teste -- E01-REQ-08
- [x] Validar linha a linha os 14 requisitos contra o código e registrar divergências em Implementation Notes -- Assumption da história

**Acceptance Criteria:**
- E01-REQ-08: IF a ferramenta está fora da lista do servidor, THEN a API shall responder 422 e manter o valor salvo.
- E01-REQ-13: IF a conta efetiva do STS difere da salva, THEN a API shall recusar o catálogo e o teste.
- E01-REQ-14 (INV-9): IF o corpo traz chave de acesso, THEN a API shall responder 422 sem repetir o valor e sem gravar no banco.
- E01-REQ-11: WHEN o teste é confirmado, a plataforma shall enviar uma mensagem fixa com no máximo 16 tokens de saída e uma tentativa.

## Implementation Notes

Oneshot: a mudança prevista tem menos de 100 linhas e não reescreve código.

Validação linha a linha, sem divergência no código:
- REQ-08: salvar os 4 agentes, 422 para ferramenta fora da lista, 409 para versão antiga e 403 para Gestor e Arquiteto estão no código e provados em teste.
- REQ-11, REQ-12, REQ-13, REQ-14: provados em teste com o SDK simulado. Os testes novos fecham a conta efetiva diferente via API e o papel de outra conta.
- Acrescentado: texto PT/EN do erro `tools` em `frontend/lib/settings.ts`.
- Pendentes, não automatizados: REQ-09 e REQ-10 (conferir na tela) e REQ-11 no Bedrock real, com confirmação.
- Resultado: 26 testes de backend e 10 de frontend passando; `tsc --noEmit` sem erros.

## Verification

**Commands:**
- `cd backend && uv run --no-project --python 3.13 --with-requirements <dependências> python -m pytest -q` -- expected: todos passam
- `cd frontend && npm test -- --run` -- expected: todos passam

**Manual checks (if no CLI):**
- Na tela de um agente: editar o prompt e clicar em Restaurar padrão (REQ-09); abrir Listar modelos e digitar um modelo fora da lista (REQ-10).

Teste real no Bedrock (2026-12-15, confirmado pelo usuário): conta 505934456254, perfil `joaogonzales`, us-east-2, `us.amazon.nova-micro-v1:0`, uma chamada `converse` com "Responda apenas OK", `maxTokens` 16, `AWS_MAX_ATTEMPTS=1`. Resposta "OK…", stopReason `end_turn`, 4 tokens de entrada e 12 de saída, latência do Bedrock 577 ms (2,5 s no CLI). Feito pelo AWS CLI, não pela tela da plataforma.

Verificação pela tela (2026-12-15, API local com SQLite e perfil `joaogonzales`, navegador via DevTools):
- REQ-13: AWS salva como Tech Lead (versão 1).
- REQ-10: "Listar modelos" trouxe 75 modelos ativos e 104 perfis da conta real; ID digitado à mão (`us.amazon.nova-micro-v1:0`) aceito e salvo.
- REQ-09: prompt editado e "Restaurar padrão" devolveu o texto padrão do agente.
- REQ-11: "Testar conexão" pela plataforma: resposta "OK", 1453 ms, 4 tokens de entrada e 2 de saída.
- REQ-12: região `xx-north-1` → "Região indisponível para o Bedrock."; modelo inexistente → "Verifique o modelo…"; perfil inexistente → "Verifique o perfil e renove o login AWS…". Nenhum gerou inferência.
- REQ-14 / INV-9: resposta da API e banco só com perfil, papel, conta e região; sem campo de credencial.
- Achado corrigido: região só com espaço em branco era enviada e recusada com 422; `Settings.tsx` agora apara o texto antes de enviar.
- Configuração restaurada ao final (AWS v3, agente v3). Banco de teste: `%TEMP%\moderniza-local.db`, fora do repositório.
