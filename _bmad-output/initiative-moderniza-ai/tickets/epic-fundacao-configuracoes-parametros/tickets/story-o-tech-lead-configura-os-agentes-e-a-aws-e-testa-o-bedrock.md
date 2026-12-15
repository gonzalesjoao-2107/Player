---
id: 2
type: story
title: "O Tech Lead configura os agentes e a AWS e testa o Bedrock"
parent: epic-fundacao-configuracoes-parametros
covers: [E01-REQ-08, E01-REQ-09, E01-REQ-10, E01-REQ-11, E01-REQ-12, E01-REQ-13, E01-REQ-14]
invariants: [INV-9]
context:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
  - docs/DECISIONS.md
  - docs/diagnostico-aws-e01.md
  - prototipo/index.html
after: [1]
refined: true
hitl: true
risk: medium
---

# O Tech Lead configura os agentes e a AWS e testa o Bedrock

## Description

O Tech Lead edita os 4 agentes e a configuração da AWS e testa a conexão ao Bedrock, vendo a latência e a resposta. A plataforma guarda só referências de perfil e papel, nunca chaves de acesso. Uma pessoa fornece o acesso à conta AWS e ao Bedrock e confirma cada teste real.

## Requirements

- **E01-REQ-08 — Configuração do agente:** WHEN o Tech Lead salva um dos 4 agentes, a plataforma shall guardar nome, modelo, região, prompt, parâmetros do modelo, limite de tokens e ferramentas.
- **E01-REQ-08 — Ferramentas permitidas:** IF o agente traz uma ferramenta fora da lista do servidor, THEN a plataforma shall recusar o salvamento.
- **E01-REQ-08 — Versão desatualizada:** IF a versão enviada não é a vigente, THEN a plataforma shall responder 409 e manter o valor salvo.
- **E01-REQ-08 — Papel exigido:** IF o Gestor ou o Arquiteto altera um agente ou a AWS, THEN a plataforma shall negar o acesso.
- **E01-REQ-09 — Prompt padrão:** WHEN o Tech Lead restaura o prompt de sistema, a interface shall voltar ao texto padrão do agente.
- **E01-REQ-10 — Lista de modelos:** WHEN o Tech Lead abre a escolha de modelo, a plataforma shall listar os modelos e perfis do Bedrock.
- **E01-REQ-10 — Digitação manual:** WHEN o Tech Lead digita um modelo fora da lista, a interface shall aceitar o texto digitado.
- **E01-REQ-11 — Teste de conexão:** WHEN o Tech Lead confirma o teste de um agente salvo, a plataforma shall enviar uma mensagem fixa e mostrar latência e resposta.
- **E01-REQ-11 — Limite do teste:** WHEN a plataforma testa um agente, ela shall pedir no máximo 16 tokens de saída, com uma única tentativa.
- **E01-REQ-12 — Falha na conexão:** IF o teste falha, THEN a plataforma shall mostrar a causa: credencial, região ou acesso ao modelo.
- **E01-REQ-13 — Configuração da AWS:** WHEN o Tech Lead salva a AWS, a plataforma shall guardar perfil ou papel, conta, região, máximo de ciclos e aprovação entre etapas.
- **E01-REQ-13 — Conta conferida:** IF a conta efetiva do STS difere da conta salva, THEN a plataforma shall recusar o catálogo e o teste.
- **E01-REQ-14 — Credencial não guardada:** IF a configuração traz chave de acesso, THEN a plataforma shall recusá-la sem devolver o valor enviado.
- **E01-REQ-14 — Nada devolvido:** WHEN a plataforma devolve a configuração da AWS, ela shall incluir só referências de perfil e papel.

## Invariants & Boundaries

- Binding invariants: `INV-9` (segredos; para a AWS, só referência de perfil e papel)
- Must not change: login e papéis da 1.1; as regras de metas e limites da 1.3.
- Fora do escopo: executar ferramentas dos agentes, prompts e base de conhecimento das próximas etapas, e a avaliação do Harness. O teste só mede conectividade.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-08 | Tech Lead salva os 4 agentes; ferramenta inventada; versão antiga | Valores salvos; recusa 422; recusa 409 sem mudar o salvo | Teste automatizado da API |
| E01-REQ-08 | Gestor e Arquiteto chamam a escrita de agente e da AWS | 403 e nada muda | Teste automatizado da API |
| E01-REQ-09 | Editar o prompt e restaurar | Texto padrão do agente volta | Teste do frontend / tela |
| E01-REQ-10 | Abrir a escolha de modelo; digitar um modelo fora da lista | Catálogo listado; texto digitado aceito | Teste do frontend e Bedrock real |
| E01-REQ-11 | Testar um agente salvo | Latência e resposta na tela; 16 tokens de saída no máximo | Bedrock real, com confirmação |
| E01-REQ-12 | Região inválida; perfil inexistente; modelo sem acesso | Causa nomeada: região, credencial ou acesso ao modelo | Teste automatizado com SDK simulado |
| E01-REQ-13 | Salvar AWS; papel de outra conta; conta efetiva diferente | Salvo; recusado; catálogo e teste recusados | Teste automatizado da API |
| E01-REQ-14 | Corpo com `aws_secret_access_key` | 422 sem eco do valor; banco sem credencial | Teste automatizado da API |

Verify: Com a conta AWS fornecida, o Tech Lead salva a AWS e um agente, confirma o teste e vê latência e resposta do Bedrock; com uma região errada vê a causa; o banco não tem credencial nenhuma.

## References

- parent — _bmad-output/initiative-moderniza-ai/tickets/epic-fundacao-configuracoes-parametros/epic-fundacao-configuracoes-parametros.md, section Requirements
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md (AD-3, AD-11)
- decisions — docs/DECISIONS.md, seções Identidade AWS, Concorrência e Conexão
- evidence — docs/diagnostico-aws-e01.md, teste real no Bedrock em us-east-2

## Notes

- Decision: 2026-12-15, o REQ-14 passou a pedir só referência de perfil e papel; chaves cifradas ficam como história futura, se o piloto precisar.
- Decision: 2026-12-15, guardrail, base de conhecimento e limite de gasto por agente existem no código, mas estão fora do escopo do E01.
- Open question: o código exige `cost_limit_brl` em cada agente, sem requisito que o peça. Dono: E02, decide se adota ou remove.
- Source conflict: o texto do épico e a regra de segredos falam em "credencial cifrada"; resolvido pela Decision acima.
- Assumption: o código já implementado vale como ponto de partida; a revisão do build valida cada linha acima contra ele.
