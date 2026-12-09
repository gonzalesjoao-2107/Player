---
type: initiative
title: "Moderniza.AI: modernizar aplicações legadas para a AWS com agentes de IA"
parent: none
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
sources:
  - _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md
companions:
  - _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md
risk: high
---

# Moderniza.AI: modernizar aplicações legadas para a AWS com agentes de IA

## Description

Plataforma web em que o Tech Lead aponta um repositório legado e agentes de IA conduzem um pipeline de 3 etapas (Descoberta, Construção e Testes, Infraestrutura e Deploy), com aprovações humanas registradas. O contrato completo está no [PRD](prd-moderniza-ai/prd-moderniza-ai.md) e na [arquitetura](arch-spine-moderniza-ai/arch-spine-moderniza-ai.md).

## Outcome

O Tech Lead recebe uma aplicação modernizada, testada e publicada em homologação, com a cobertura acima dos pisos do PRD e sem deixar a aplicação órfã nem quebrar quem usa o banco legado.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Children |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Regras RN-xxx com teste aprovado, sobre o total de regras | n/a | acima de 95% | 98% | 100% | Relatório de testes do Agente de Testes; lido a cada execução, antes de aprovar a Construção | E04, E05 |
| OKR-2 | Cobertura de código pelos testes unitários | n/a | acima de 90% | 93% | 95% | Relatório de testes; lido a cada execução | E05 |
| OKR-3 | Jornadas de usuário com teste ponta a ponta aprovado, sobre o total de jornadas (acessibilidade fica para depois) | n/a | acima de 90% | 95% | 100% | Relatório de testes (jornadas E2E); lido a cada execução | E05 |
| OKR-4 | Dependências que o Tech Lead conhece e que aparecem no mapa, cada uma marcada como confirmada ou suposição | n/a | 100% das conhecidas aparecem | 100% + as achadas no código e nos logs do banco | zero falhas de contrato com os consumidores mapeados nos testes | Mapa de dependências aprovado; contratos testados; lido na aprovação da Descoberta e no aceite final | E04, E05 |

## Capabilities

| ID | Capability / Workstream | Owning Children | OKRs Moved |
| --- | --- | --- | --- |
| CAP-1 | Configuração de agentes e da conta AWS | E01 | n/a |
| CAP-2 | Orquestração do pipeline e dos estados | E02 | n/a |
| CAP-3 | Descoberta do legado (arquitetura, histórias, plano de banco, mapa de dependências) | E04 | OKR-1, OKR-4 |
| CAP-4 | Construção e testes com autocorreção e testes de contrato | E05 | OKR-1, OKR-2, OKR-3, OKR-4 |
| CAP-5 | Infraestrutura e deploy em homologação | E06 | n/a |
| CAP-6 | Identidade, aprovações e aceite com registro | E03 | n/a |
| CAP-7 | Painel de acompanhamento, histórico e custos | E02 | n/a |
| CAP-8 | Entrega do resultado | E07 | n/a |
| CAP-10 | Estratégia de banco em fases: registro e feature toggle | E04, E05 | OKR-4 |
| CAP-9 | Parâmetros de metas, cobertura e custo | E01 | OKR-1, OKR-2, OKR-3 |

## Invariants

- **INV-1 — Dupla aprovação:** IF a Descoberta não tem a aprovação do Tech Lead e a do Arquiteto, THEN o orquestrador shall bloquear o início da Construção e Testes.
- **INV-2 — Registro da aprovação:** A plataforma shall registrar, em cada aprovação, quem aprovou, o papel (Tech Lead, Arquiteto ou Gestor), a data e a hora.
- **INV-3 — Mesma pessoa:** A plataforma shall aceitar que uma mesma pessoa dê a aprovação do Tech Lead e a do Arquiteto, registradas separadamente.
- **INV-28 — Aprovação do Gestor:** A plataforma shall aceitar a aprovação do Gestor como a do Tech Lead ou a do Arquiteto na dupla aprovação da Descoberta.
- **INV-4 — Aceite de modernizado:** A plataforma shall marcar uma execução como modernizada somente após o aceite do Tech Lead, mesmo quando ele aprovou a arquitetura.
- **INV-29 — Verificações automáticas do aceite:** IF alguma verificação automática do aceite não passou, THEN a plataforma shall bloquear o aceite, salvo justificativa registrada do Tech Lead.
- **INV-30 — Checklist do Tech Lead:** A plataforma shall exigir que o Tech Lead marque todos os itens do checklist de aceite, com comentário livre opcional, antes de marcar a execução como modernizada.
- **INV-31 — Rejeição da Descoberta:** WHEN um aprovador rejeita a Descoberta, o orquestrador shall rodar a Descoberta de novo com o comentário e o histórico anterior, sem contar nos ciclos de correção.
- **INV-32 — Plataforma alvo do .NET:** WHERE o legado é .NET Framework, de qualquer versão, a Descoberta shall propor o .NET 10 como plataforma alvo.
- **INV-5 — Continuação da falha:** WHEN um agente corrige uma falha, o orquestrador shall entregar a ele o histórico do agente que produziu a falha.
- **INV-6 — Limite de ciclos:** IF os ciclos de correção atingem o limite configurado (padrão 3), THEN o orquestrador shall pausar a execução e pedir intervenção humana.
- **INV-7 — Deploy confirmado:** A plataforma shall iniciar o deploy somente após confirmação explícita do Tech Lead.
- **INV-8 — Só homologação:** A plataforma shall implantar apenas em ambiente de homologação.
- **INV-9 — Segredos:** A plataforma shall não armazenar credenciais em texto puro; tokens de repositório ficam criptografados.
- **INV-10 — Sandbox:** O Agente de Codificação e o Agente de Testes shall executar comandos somente no sandbox isolado, com lista de comandos permitida.
- **INV-11 — Limite de custo:** IF o consumo atinge o limite configurado de tokens ou custo, THEN o orquestrador shall interromper a execução.
- **INV-12 — Histórico completo:** O orquestrador shall persistir cada transição de estado e retomar do último estado após reinício.
- **INV-13 — Mapa de dependências:** O Agente de Descoberta shall listar em ARQUITETURA.md cada integração e cada aplicação que usa o banco legado. Cada item recebe a marca confirmado ou suposição.
- **INV-14 — Consumidores do banco:** IF a estratégia migra o banco e outras aplicações o acessam, THEN a Descoberta shall incluir no plano a adaptação e a prioridade de modernização dessas aplicações.
- **INV-15 — Relatório de custo:** IF o custo estimado de tokens de IA passa de R$ 200,00, THEN a plataforma shall incluir o relatório de custo no pedido de aprovação antes da Construção e Testes.
- **INV-16 — Parâmetros:** A plataforma shall permitir que o Tech Lead e o Gestor editem os limites de cobertura, o limite de aplicações por banco (padrão 2), os valores de custo, as metas e as faixas dos OKRs.
- **INV-17 — Contratos preservados:** O Agente de Testes shall validar, com testes de contrato, que as APIs modernizadas mantêm a chamada e o retorno usados pelos consumidores mapeados.
- **INV-18 — Cobertura mínima:** IF uma cobertura medida fica abaixo do limite configurado, THEN o orquestrador shall impedir o pedido de aprovação da Construção e Testes. Padrão: regras de negócio acima de 95%, unitários e usabilidade acima de 90%.
- **INV-19 — Aprovação da construção:** A plataforma shall exigir a aprovação do Tech Lead para passar da Construção e Testes para a Infraestrutura e Deploy.
- **INV-20 — Custo AWS informativo:** A plataforma shall mostrar ao Tech Lead a estimativa de custo da AWS sem bloquear o avanço.
- **INV-21 — Estratégia de banco:** WHEN 2 ou mais aplicações usam o mesmo banco legado (limite configurável), a Descoberta shall apresentar a escolha entre manter o banco e migrá-lo. Migrar o banco prioriza as aplicações satélites.
- **INV-22 — Decisão humana da estratégia:** A plataforma shall exigir que o Tech Lead e o Arquiteto confirmem a estratégia de banco na dupla aprovação da Descoberta.
- **INV-23 — Registro dos bancos mantidos:** WHERE a estratégia mantém o banco legado, a plataforma shall registrar cada aplicação envolvida e o banco que ela usa.
- **INV-24 — Feature toggle de banco:** WHERE a estratégia mantém o banco legado, o Agente de Codificação shall implementar uma feature toggle que ajusta a string de conexão em cada ambiente.
- **INV-25 — Ambientes separados:** A plataforma shall usar, em homologação, um banco do ambiente de homologação, nunca o banco de produção.
- **INV-26 — Novo repositório:** A plataforma shall publicar a aplicação modernizada em um novo repositório, sem alterar o repositório legado.
- **INV-27 — Evidências de uso:** WHERE o Tech Lead envia a exportação de logs de acesso, do SQL Profiler ou do Datadog, a Descoberta shall usá-la para identificar quem consome a API e o banco.

## Done when

- Um legado real passa pelas 3 etapas e chega a homologação, com as duas aprovações da Descoberta registradas (INV-1, INV-2).
- As coberturas medidas ficam acima dos pisos de OKR-1, OKR-2 e OKR-3 (INV-18).
- O mapa de dependências marca cada item como confirmado ou suposição, e os testes de contrato passam (OKR-4, INV-13, INV-17).
- O Tech Lead atesta "modernizado" com o checklist completo (INV-4, INV-29, INV-30).

## Boundaries

- Non-goal: deploy em produção, descomissionamento do legado, mainframe e acessibilidade nos testes de usabilidade (ver "Depois" no PRD).
- Non-goal: autenticação com Claude e ChatGPT e integração direta com o Datadog.

## References

- prd — _bmad-output/initiative-moderniza-ai/prd-moderniza-ai/prd-moderniza-ai.md, section Epic map
- architecture — _bmad-output/initiative-moderniza-ai/arch-spine-moderniza-ai/arch-spine-moderniza-ai.md, section Capability map

## Notes

- Decision: 2026-12-09, os 7 épicos vêm do Epic map do PRD. A ordem de construção é E01, E04, E02, E03, E05, E06, E07: a Descoberta vem logo depois da fundação, para medir a qualidade da IA num legado real antes de construir orquestrador, login e aprovações.
- Open question: OQ-5, alinhar o protótipo ao PRD (dono: produto).
- Decision: 2026-12-09, a modernização de mainframe é fase 2, planejada mas fora desta entrega; o caminho será definido quando a fase começar.
