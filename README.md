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

## Testes

```bash
cd backend && python -m pytest -q
cd frontend && npm test -- --run && npm run build
```
