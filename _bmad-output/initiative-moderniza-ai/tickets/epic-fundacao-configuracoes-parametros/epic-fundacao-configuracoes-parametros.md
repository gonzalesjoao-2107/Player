---
type: epic
title: "Fundação, configurações e parâmetros"
parent: initiative-moderniza-ai
covers: ["CAP-1", "CAP-9"]
okrs: ["OKR-1", "OKR-2", "OKR-3"]
invariants: ["INV-9", "INV-16"]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
after: []
refined: true
risk: medium
---

# Fundação, configurações e parâmetros

## Description

Entrega a base executável da plataforma (docker compose, banco, interface, idioma e tema), o login local com os 3 papéis, as telas de Configurações (Agentes, AWS e Metas e limites) e o teste de conexão ao Bedrock. Origem: E01 no Epic map do [PRD](../../prd-moderniza-ai/prd-moderniza-ai.md); decisões técnicas em AD-1, AD-3, AD-8, AD-9 e AD-11 da [arquitetura](../../arch-spine-moderniza-ai/arch-spine-moderniza-ai.md).

## Outcome

O Tech Lead e o Gestor entram na plataforma, testam um agente no Bedrock e alteram os limites de cobertura e de custo pela interface, sem mexer em código.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Regras RN-xxx com teste aprovado, sobre o total de regras | n/a | acima de 95% | 98% | 100% | Relatório de testes do Agente de Testes; lido a cada execução, antes de aprovar a Construção | S3 |
| OKR-2 | Cobertura de código pelos testes unitários | n/a | acima de 90% | 93% | 95% | Relatório de testes; lido a cada execução | S3 |
| OKR-3 | Jornadas de usuário com teste ponta a ponta aprovado, sobre o total de jornadas (acessibilidade fica para depois) | n/a | acima de 90% | 95% | 100% | Relatório de testes (jornadas E2E); lido a cada execução | S3 |

## Invariants

- **INV-9 — Segredos:** A plataforma shall não armazenar credenciais em texto puro; tokens de repositório ficam criptografados.
- **INV-16 — Parâmetros:** A plataforma shall permitir que o Tech Lead e o Gestor editem os limites de cobertura, o limite de aplicações por banco (padrão 2), os valores de custo, as metas e as faixas dos OKRs.

## Requirements

- **E01-REQ-01 — Abertura de sessão:** WHEN um usuário informa credenciais válidas, a plataforma shall abrir a sessão com o papel dele: Tech Lead, Arquiteto ou Gestor.
- **E01-REQ-02 — Credencial inválida:** IF as credenciais são inválidas, THEN a plataforma shall recusar o acesso sem indicar qual campo está errado.
- **E01-REQ-03 — Papel exigido:** IF um usuário sem o papel exigido acessa uma rota restrita, THEN a plataforma shall negar o acesso.
- **E01-REQ-04 — Subida local:** WHEN o time executa `docker compose up`, a plataforma shall subir a API, o worker, o Redis, o PostgreSQL e a interface.
- **E01-REQ-05 — Idioma:** WHEN o usuário troca o idioma entre português e inglês, a interface shall exibir o novo idioma sem recarregar e lembrar a escolha.
- **E01-REQ-06 — Tema:** WHEN o usuário troca o tema entre claro e escuro, a interface shall aplicar o tema e lembrar a escolha.
- **E01-REQ-07 — Aviso de backup:** WHEN um usuário entra pela primeira vez, a plataforma shall avisar que o backup não é automático e que o operador o alinha.
- **E01-REQ-08 — Configuração do agente:** WHEN o Tech Lead edita um dos 4 agentes, a plataforma shall guardar nome, modelo, região, prompt, parâmetros do modelo, limite de tokens e ferramentas.
- **E01-REQ-09 — Prompt padrão:** WHEN o Tech Lead restaura o prompt de sistema, a plataforma shall voltar ao texto padrão do agente.
- **E01-REQ-10 — Lista de modelos:** WHEN o Tech Lead abre a escolha de modelo, a plataforma shall listar os modelos e perfis do Bedrock e aceitar digitação manual.
- **E01-REQ-11 — Teste de conexão:** WHEN o Tech Lead pede o teste de conexão de um agente, a plataforma shall enviar um prompt simples e mostrar latência e resposta.
- **E01-REQ-12 — Falha na conexão:** IF o teste de conexão falha, THEN a plataforma shall mostrar a causa (credencial, região ou acesso ao modelo).
- **E01-REQ-13 — Configuração da AWS:** WHEN o Tech Lead salva a configuração da AWS, a plataforma shall guardar perfil ou papel, conta, região, máximo de ciclos e aprovação entre etapas.
- **E01-REQ-14 — Credencial não guardada:** WHEN o Tech Lead salva a configuração da AWS, a plataforma shall guardar só referência de perfil e papel, nunca chaves de acesso.
- **E01-REQ-15 (OKR-1) (OKR-2) (OKR-3) — Metas e limites:** WHEN o Tech Lead ou o Gestor altera um limite de cobertura ou uma meta, a plataforma shall guardar o novo valor como vigente.
- **E01-REQ-16 — Outros parâmetros:** WHEN o Tech Lead ou o Gestor altera o limite de aplicações por banco, os valores de custo ou as faixas dos OKRs, a plataforma shall guardar o novo valor como vigente.
- **E01-REQ-17 — Histórico de parâmetros:** WHEN um parâmetro muda, a plataforma shall registrar quem mudou, quando, o valor anterior e o novo.
- **E01-REQ-18 — Valor inválido:** IF o valor de um parâmetro é inválido, THEN a plataforma shall recusá-lo e manter o valor vigente.
- **E01-REQ-19 — Custo da IA:** WHEN o Tech Lead ou o Gestor altera o preço por 1.000 tokens de um modelo ou o câmbio, a plataforma shall guardar o novo valor como vigente.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | A equipe sobe a plataforma, entra com o seu papel e usa a interface em PT ou EN, no tema claro ou escuro | E01-REQ-01..07 | INV-16 | n/a |
| **S2** | O Tech Lead configura os 4 agentes e a AWS e testa a conexão ao Bedrock | E01-REQ-08..14 | INV-9 | n/a |
| **S3** | O Tech Lead e o Gestor ajustam metas, limites e preço do token, com histórico | E01-REQ-15..19 | INV-16 | OKR-1, OKR-2, OKR-3 |

## Done when

- Um usuário de cada papel entra e só o Tech Lead e o Gestor alteram as metas (INV-16).
- Um agente é testado no Bedrock real, com latência e resposta na tela (E01-REQ-11).
- O limite de cobertura das regras de negócio é alterado de 95% para outro valor pela interface, e o histórico mostra a mudança (OKR-1, E01-REQ-17).
- Nenhuma credencial aparece em texto puro no banco nem na interface (INV-9).
- A interface troca de idioma e de tema sem recarregar.

## Boundaries

- Non-goal: aprovações, aceite, checklist e relatório de custo (E03).
- Non-goal: máquina de estados, fila, painel e custos por execução (E02). O E01 só guarda o preço do token e o câmbio.
- Non-goal: gestão de usuários pela interface. No MVP os três papéis vêm de usuários cadastrados na instalação (confirmado em 2026-12-09).
- Non-goal: outro provedor de modelos além do Bedrock; a camada de provedor (AD-3) já nasce aqui.
- Touch point: aprovações e papéis — o E03 usa o login e os papéis deste épico; owner: epic-identidade-aprovacoes

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map (E01)
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-1, AD-3, AD-8, AD-9, AD-11)
- spec — Instruções, seções 2.1 e 7 (campos das telas de Configurações)

## Notes

- Decision: 2026-12-09, a base do login com papéis fica no E01 (AD-11) e o E03 fica com as aprovações, o aceite e o checklist. O PRD dizia que o E03 entregava o login; o PRD foi ajustado.
- Decision: 2026-12-09, o E01 é o primeiro épico a ser construído.
- Decision: 2026-12-15, o E01-REQ-14 deixa de pedir cifragem de credencial: o código guarda só referência de perfil e papel IAM e o SDK da AWS resolve as credenciais no servidor. O INV-9 segue valendo para tokens de repositório (E04).
- Parked: 2026-12-15, história futura de chaves de acesso cifradas em repouso, só se o piloto precisar.
- Decision: 2026-12-15, guardrail, base de conhecimento e limite de gasto por agente existem no código mas ficam fora do escopo do E01; o E02 decide se os adota.
- Open question: versões exatas da stack, a fixar no início do E01 (ver a arquitetura, Explicitly deferred decisions; dono: arquitetura).
- Decision: 2026-12-16, o E01 guarda e expõe o valor vigente de metas, limites, preço do token e câmbio (REQ-15, 16 e 19 reescritos de "aplicar" para "guardar"). Aplicar esses valores e fixar a versão por execução é de quem rodar a primeira execução de agente (E04 ou E02); ver o E02.
