# Passagem de trabalho para o Codex

Atualizado em 2026-12-15. Leia antes de agir e atualize ao terminar.

## Estado

- Branch de trabalho: `feat/e01-s2-validacao` (a partir da `main`, que já contém a S1 e a S2/S3 em WIP). Último commit de código: `5465377`, mais a correção da região em `Settings.tsx`. A `main` foi publicada no origin. A branch ainda não.
- História em andamento: **1.2** (E01-REQ-08 a 14). Plano: `_bmad-output/initiative-moderniza-ai/tickets/epic-fundacao-configuracoes-parametros/tickets/story-o-tech-lead-configura-os-agentes-e-a-aws-e-testa-o-bedrock-plan.md` (status `in-progress`).
- Suíte: 26 testes de backend e 10 de frontend passando.
- Decisão de arquitetura: ver `docs/DECISIONS.md`, seção "Direção de arquitetura".

## Regras

- Nunca guardar nem imprimir chaves de acesso. A plataforma guarda só perfil e papel (INV-9).
- Todo recurso AWS fica em `us-east-2`.
- Chamada de modelo é paga e exige confirmação do usuário. Um teste = uma chamada `converse`, "Responda apenas OK", `maxTokens` 16, uma tentativa (`AWS_MAX_ATTEMPTS=1`).
- Não alterar `<frozen-after-approval>` do plano nem os tickets sem pedido do usuário.
- Não fazer push nem merge sem pedido do usuário.

## Pendente na 1.2

Os itens de tela (REQ-09 a REQ-14) foram verificados em 2026-12-15; o detalhe está no plano. Falta:

1. Revisão da história com `bmad-code-review` sobre a diferença da branch contra a `main`.
2. Decidir se REQ-09 e REQ-10 ganham teste automatizado de componente. Hoje só há teste manual: o frontend não tem jsdom nem Testing Library.
3. Com a revisão aprovada, abrir o PR de `feat/e01-s2-validacao` para a `main` (só com pedido do usuário).

## Já provado

- Pela tela da plataforma: AWS, agente, catálogo, modelo digitado, restaurar prompt, teste de conexão ("OK", 1453 ms) e os três erros do REQ-12.
- Chamada real ao Bedrock pelo AWS CLI: modelo `us.amazon.nova-micro-v1:0`, resposta "OK", 4 tokens de entrada e 12 de saída, 577 ms.

## Comandos

```bash
cd backend && uv run --no-project --python 3.13 --with-requirements <lista de dependências do pyproject> python -m pytest -q
cd frontend && npm test -- --run && npx tsc --noEmit
```

O AWS CLI está em `C:\Program Files\Amazon\AWSCLIV2\aws.exe` (fora do PATH do bash).

## Fora do escopo agora

Backlog 2.0 (12 agentes, Step Functions, Cognito, mainframe) e a história 1.3. A história 1.3 só se mexe se o usuário pedir.
