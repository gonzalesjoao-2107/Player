# Moderniza.AI

Plataforma de modernização assistida por IA (monólito modular: FastAPI + worker Celery + PostgreSQL + Redis + Next.js).

## Subir localmente

```bash
cp .env.example .env     # ajuste senhas e usuários
docker compose up --build
```

Abra http://localhost:3000 e entre com um dos usuários de `MODERNIZA_SEED_USERS`
(`usuario:papel:senha;...`). Papéis: `tech_lead`, `architect`, `manager`.

No primeiro login aparece o aviso de que **o backup não é automático**.

## Configuração inicial

1. Como Tech Lead, abra **Conexão AWS**. Informe a conta de homologação e a região. Use um perfil acessível pelo processo da API ou deixe o campo vazio para usar a identidade do ambiente. Para assumir um papel, informe o ARN da conta configurada. A API guarda referências e confere a identidade final por STS antes de acessar o Bedrock. Nunca cole chaves ou tokens nos campos.
2. Selecione **Descoberta**, **Codificação**, **Testes** ou **Infraestrutura**. Ajuste instruções, ferramentas e limites. A região em branco herda a da conexão AWS. **Listar modelos** consulta o catálogo sem inferência. É possível preencher o ID ou ARN manualmente. Verifique os destinos de processamento antes de selecionar um perfil de inferência.
3. Salve e use **Testar conexão** apenas quando desejar uma inferência potencialmente paga. Após confirmação, o servidor envia só “Responda apenas OK”, com até 16 tokens de saída, sem repetição automática. O teste verifica a conexão ao modelo salvo e o guardrail opcional. Não executa ferramentas, base de conhecimento, prompt do agente ou o fluxo de modernização.
4. Em **Metas e limites**, Tech Lead e Gestor podem alterar as faixas de cobertura, o número de aplicações por banco, o limiar para anexar o relatório de custo e os preços por mil tokens em USD com câmbio para reais. Confira o histórico na própria tela. A versão inicial não assume preços nem câmbio. O controle de gasto por execução pertence ao orquestrador do E02.

O SDK precisa de acesso a `sts:GetCallerIdentity`, `bedrock:ListFoundationModels` e `bedrock:ListInferenceProfiles` para as consultas. Para o teste, conceda `bedrock:InvokeModel` somente para o modelo ou perfil escolhido e, quando aplicável, `bedrock:ApplyGuardrail`. O uso de papel exige `sts:AssumeRole`. Não é necessário provisionar um Harness para testar o Converse.

### Testar com um perfil local sem Docker

O Compose não monta as credenciais do computador. Se a identidade estiver disponível apenas na máquina local, execute a API nesse ambiente com Python 3.13, a partir de `backend`. O exemplo usa uma base SQLite local no diretório temporário do usuário. Defina `MODERNIZA_SEED_USERS` no processo antes de iniciar. Não salve senhas no repositório.

```powershell
uv pip install --python .venv/Scripts/python.exe -r pyproject.toml
$env:MODERNIZA_DATABASE_URL = "sqlite+pysqlite:///" + (Join-Path $env:TEMP "moderniza-local.db").Replace("\", "/")
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Em outro terminal, na pasta `frontend`, execute `npm ci` e `npm run dev`. Esse modo atende às telas de configuração. A fila e o worker fazem parte do ambiente Compose.

## Testes

```bash
(cd backend && python -m pytest -q)
(cd frontend && npm test -- --run && npm run build)
```

Os testes de backend usam SQLite em memória com o SDK simulado. Não realizam inferências pagas.
