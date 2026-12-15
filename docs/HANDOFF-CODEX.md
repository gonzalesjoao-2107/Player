# Passagem de trabalho para o Codex

Atualizado em 2026-12-15. Leia antes de agir e atualize ao terminar.

## Estado

- Branch de trabalho: `feat/e01-s2-validacao` (a partir da `main`, que já contém a S1 e a S2/S3 em WIP). Último commit de código: `5465377`. A `main` foi publicada no origin. A branch ainda não.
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

1. Subir o app (`docker compose up` ou backend e frontend locais) com `AWS_PROFILE=joaogonzales`. O perfil usa `aws login`; se expirar, o usuário renova.
2. Na tela, como Tech Lead: salvar a AWS (conta e região `us-east-2`), salvar um agente com `us.amazon.nova-micro-v1:0`, usar **Testar conexão** e conferir latência e resposta. Cobre REQ-11.
3. Conferir **Restaurar padrão** do prompt (REQ-09) e **Listar modelos** com digitação manual de um modelo fora da lista (REQ-10).
4. Provocar falhas e conferir a causa: região inválida, perfil inexistente, modelo sem acesso (REQ-12).
5. Registrar o resultado nas Implementation Notes do plano. Depois, revisão da história (`bmad-code-review`) e, com ela aprovada, abrir o PR de `feat/e01-s2-validacao` para a `main`.

## Já provado

- Chamada real ao Bedrock pelo AWS CLI: modelo `us.amazon.nova-micro-v1:0`, resposta "OK", 4 tokens de entrada e 12 de saída, 577 ms. Não passou pela tela da plataforma.

## Comandos

```bash
cd backend && uv run --no-project --python 3.13 --with-requirements <lista de dependências do pyproject> python -m pytest -q
cd frontend && npm test -- --run && npx tsc --noEmit
```

O AWS CLI está em `C:\Program Files\Amazon\AWSCLIV2\aws.exe` (fora do PATH do bash).

## Fora do escopo agora

Backlog 2.0 (12 agentes, Step Functions, Cognito, mainframe) e a história 1.3. A história 1.3 só se mexe se o usuário pedir.
