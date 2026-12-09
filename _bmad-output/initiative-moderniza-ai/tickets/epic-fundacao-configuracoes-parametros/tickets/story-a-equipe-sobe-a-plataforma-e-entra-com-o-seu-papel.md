---
id: 1
type: story
title: "A equipe sobe a plataforma e entra com o seu papel"
parent: epic-fundacao-configuracoes-parametros
covers: [E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-06, E01-REQ-07]
invariants: [INV-16]
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - prototipo/index.html
after: []
refined: true
hitl: false
risk: medium
---

# A equipe sobe a plataforma e entra com o seu papel

## Description

A equipe sobe a plataforma com um comando, e cada pessoa entra com seu papel (Tech Lead, Arquiteto ou Gestor), na interface em português ou inglês, no tema claro ou escuro. O primeiro acesso mostra o aviso de backup.

## Requirements

- **E01-REQ-04 — Subida local:** WHEN o time executa `docker compose up`, a plataforma shall subir a API, o worker, o Redis, o PostgreSQL e a interface.
- **E01-REQ-01 — Abertura de sessão:** WHEN um usuário informa credenciais válidas, a plataforma shall abrir a sessão com o papel dele: Tech Lead, Arquiteto ou Gestor.
- **E01-REQ-02 — Credencial inválida:** IF as credenciais são inválidas, THEN a plataforma shall recusar o acesso sem indicar qual campo está errado.
- **E01-REQ-03 — Papel exigido:** IF um usuário sem o papel exigido acessa uma rota restrita, THEN a plataforma shall negar o acesso.
- **E01-REQ-05 — Idioma:** WHEN o usuário troca o idioma entre português e inglês, a interface shall exibir o novo idioma sem recarregar e lembrar a escolha.
- **E01-REQ-06 — Tema:** WHEN o usuário troca o tema entre claro e escuro, a interface shall aplicar o tema e lembrar a escolha.
- **E01-REQ-07 — Aviso de backup:** WHEN um usuário entra pela primeira vez, a plataforma shall avisar que o backup não é automático e que o operador o alinha.

## Invariants & Boundaries

- Binding invariants: `INV-16` (parâmetros editados só por Tech Lead e Gestor; a conferência de papel desta história é o que o garante).
- Must not change: nada existente. Esta é a primeira história do projeto, e o que ela cria é a base das demais.
- Fora desta história: telas de Configurações, aprovações e cadastro de usuários pela interface (S2, S3 e E03).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-04 | `docker compose up` em uma máquina limpa | API, worker, Redis, PostgreSQL e interface ficam saudáveis e a interface abre no navegador | Teste de fumaça sobre o compose |
| E01-REQ-01 | Um usuário de cada papel com a senha correta | A sessão abre e a tela mostra o papel do usuário | Teste de API e de interface |
| E01-REQ-02 | Senha errada e usuário inexistente | As duas respostas são iguais e não dizem qual campo falhou; nenhuma sessão abre | Teste negativo de API |
| E01-REQ-03 | O Arquiteto chama uma rota restrita ao Tech Lead e ao Gestor | A resposta nega o acesso e nada muda no banco | Teste negativo de API |
| E01-REQ-05 | Troca de PT para EN e de volta, depois recarrega a página | Os textos trocam sem recarregar e a escolha continua após recarregar | Teste de interface |
| E01-REQ-06 | Troca de claro para escuro, depois recarrega a página | O tema muda e continua após recarregar | Teste de interface |
| E01-REQ-07 | Primeiro login e segundo login do mesmo usuário | O aviso aparece no primeiro e não reaparece como bloqueio no segundo | Teste de interface |

Verify: Em uma máquina limpa, `docker compose up` abre a interface; os três papéis entram e o Arquiteto é negado numa rota restrita; idioma e tema trocam e permanecem após recarregar; o aviso de backup aparece no primeiro login.

## References

- parent — _bmad-output/initiative-moderniza-ai/tickets/epic-fundacao-configuracoes-parametros/epic-fundacao-configuracoes-parametros.md, section Requirements
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-1, AD-11), section Consistency conventions
- design — prototipo/index.html (seletor de idioma com bandeiras, tema claro e escuro; só referência de UX, não de stack)

## Notes

- Assumption: os três papéis vêm de usuários criados na instalação (por exemplo, por variáveis de ambiente ou um comando de carga inicial). Não há tela de cadastro no MVP. A forma exata da carga é decisão do construtor, dentro do que a arquitetura permite (senha com hash, AD-11).
- Assumption: o aviso de backup aparece uma vez por usuário, no primeiro login, e depois fica acessível em um ponto fixo da interface.
- Assumption: o texto do aviso de backup e os dicionários PT e EN seguem o vocabulário do PRD. O português é o idioma base.
- Open question: as versões exatas da stack da própria plataforma (Python, FastAPI, Next.js, PostgreSQL e demais) são fixadas aqui, no início da construção, com verificação na web (arquitetura, Explicitly deferred decisions; dono: arquitetura). Não confundir com a plataforma alvo das aplicações modernizadas (.NET 10, INV-32).
- Decision: 2026-12-09, as suposições de usuários criados na instalação, aviso de backup no primeiro login e português como idioma base foram aprovadas pelo dono do produto.
