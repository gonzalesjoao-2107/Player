---
title: "PRD — Moderniza.AI"
template: prd
version: 1.5.0
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - "../../../Instruções"
  - "../../../regras de modernização"
  - "../../initiative-prototipo-da-moderniza-ai/plan-prototipo-html-interativo.md"
  - "../../../prototipo/index.html"
---

# PRD — Moderniza.AI

## Table of Contents

- [Problem and users](#problem-and-users)
- [OKRs](#okrs)
- [Scope and non-goals](#scope-and-non-goals)
- [Invariants](#invariants)
- [Shared nouns and seams](#shared-nouns-and-seams)
- [Journeys](#journeys)
- [Capabilities Matrix](#capabilities-matrix)
- [Epic map](#epic-map)
- [Deferred decisions and risks](#deferred-decisions-and-risks)
- [Assumptions](#assumptions)

## Problem and users
**Quem lê e de onde vem:** time de produto e engenharia, arquiteto e agentes de código que vão fatiar e construir o MVP. Base: [especificação do MVP](../../../Instruções), [ideia original](../../../regras%20de%20moderniza%C3%A7%C3%A3o) e o [protótipo clicável](../../../prototipo/index.html). Produto novo (não há versão anterior).

**Problema.** Modernizar uma aplicação legada para a AWS exige entender o que ela faz, reescrevê-la, testá-la e provisionar a infraestrutura. Hoje esse trabalho é manual e difícil de auditar. Há dois riscos de integração: a aplicação nova sobe e fica órfã porque ninguém a chama, ou outras aplicações que usam o banco legado (por exemplo SQL Server) quebram. O custo e o prazo atuais desse trabalho não foram informados (ver Assumptions).

**O que é.** A Moderniza.AI é uma plataforma web. O Tech Lead aponta um repositório legado. A plataforma conduz um pipeline de 3 etapas com agentes de IA: Descoberta, Construção e Testes, Infraestrutura e Deploy. Pessoas revisam e aprovam os pontos de passagem.

**Quem usa**

| Papel | O que faz na plataforma |
|---|---|
| Tech Lead | Cria o projeto, informa a volumetria, aprova a Descoberta, atesta o aceite final de "modernizado", aprova o fim da Construção e Testes e o deploy, e ajusta os parâmetros do sistema. |
| Arquiteto | Confere a arquitetura alvo, o mapa de dependências e aprova a Descoberta. |
| Gestor | Ajusta os parâmetros do sistema (metas, coberturas e valores) e pode aprovar. A aprovação dele vale como a do Tech Lead ou a do Arquiteto na dupla aprovação da Descoberta e consta no registro. |

Não usuários: usuários finais da aplicação legada e quem opera produção (o MVP entrega só homologação).

## OKRs
Quem julga: o Tech Lead (ver Assumptions). A faixa **Passável** vem dos seus valores. As faixas **Bom** e **Excelente** foram propostas pelo PM e aceitas pelo dono do produto. Todos os números são parâmetros do sistema (INV-16): ajustamos conforme os desafios.

**Objetivo 1 — A aplicação modernizada tem a qualidade que o Tech Lead aceita.**

| ID | Medida | Hoje | Passável (piso) | Bom | Excelente | Como a produção mede e quando lê | Épicos |
|---|---|---|---|---|---|---|---|
| OKR-1 — Cobertura das regras de negócio | Regras RN-xxx com teste aprovado, sobre o total de regras | n/a | acima de 95% | 98% | 100% | Relatório de testes do Agente de Testes; lido a cada execução, antes de aprovar a Construção | E04, E05 |
| OKR-2 — Cobertura dos testes unitários | Cobertura de código pelos testes unitários | n/a | acima de 90% | 93% | 95% | Relatório de testes; lido a cada execução | E05 |
| OKR-3 — Cobertura de usabilidade | Jornadas de usuário com teste ponta a ponta aprovado, sobre o total de jornadas (acessibilidade fica para depois) | n/a | acima de 90% | 95% | 100% | Relatório de testes (jornadas E2E); lido a cada execução | E05 |

**Objetivo 2 — A aplicação nova não fica órfã e não quebra quem depende do banco legado.**

| ID | Medida | Hoje | Passável (piso) | Bom | Excelente | Como a produção mede e quando lê | Épicos |
|---|---|---|---|---|---|---|---|
| OKR-4 — Dependências mapeadas com honestidade | Dependências que o Tech Lead conhece e que aparecem no mapa, cada uma marcada como confirmada ou suposição | n/a | 100% das conhecidas aparecem | 100% + as achadas no código e nos logs do banco | zero falhas de contrato com os consumidores mapeados nos testes | Mapa de dependências aprovado; contratos testados; lido na aprovação da Descoberta e no aceite final | E04, E05 |

**Contrapartidas (mantêm as metas honestas)**

| Contrapartida | Protege | Valor |
|---|---|---|
| Custo por execução | OKR-1 a OKR-3: subir a cobertura não pode estourar o custo | Acima de R$ 200,00 vai para o relatório de aprovação (INV-15) |
| Ciclos de correção por execução | OKR-1 a OKR-3: cobertura alta não pode vir de correções sem fim | No máximo 3 (INV-6) |

## Scope and non-goals
**Agora (MVP)**
- Pipeline de 3 etapas com 4 agentes e um orquestrador determinístico.
- Interface em português do Brasil e em inglês, com tema claro e escuro.
- Telas de Configurações (Agentes, AWS e **Metas e limites**) com teste de conexão ao Bedrock. A primeira versão usa só o Bedrock como provedor de modelos.
- Legados com banco SQL Server (cerca de 80% dos casos).
- Modernização da plataforma da aplicação: qualquer versão do .NET Framework (C#, cerca de 80% dos casos) vai para o .NET 10. Para outras linguagens, a stack alvo é selecionável.
- Estratégia de banco depois da Descoberta: a partir de 2 aplicações no mesmo banco, a plataforma pergunta se mantém o banco e migra depois, ou se migra o banco e prioriza as aplicações satélites. Com o banco mantido, o MVP registra as aplicações e o banco envolvidos e usa uma feature toggle por ambiente para a migração futura.
- Mapa de dependências honesto na Descoberta, com base em logs de acesso, no arquivo do SQL Profiler ou nas informações de acesso exportadas do Datadog, e com plano de adaptação dos outros consumidores do banco legado.
- Dupla aprovação antes da Construção e Testes, com registro de quem, data e hora, e relatório de custo de IA quando passar de R$ 200,00.
- Aceite final de "modernizado" pelo Tech Lead.
- Autocorreção com continuação a partir do histórico do agente que falhou.
- Deploy em homologação, com plano e estimativa de custo antes da confirmação.
- Registro de tokens e custo por agente e por projeto.
- Entrega do resultado: a aplicação modernizada sobe sempre em um novo repositório Git (o legado não é alterado), com download (.zip) também disponível.

**Depois**

| Item | O que traria para dentro |
|---|---|
| Perfis e permissões além de Tech Lead, Arquiteto e Gestor | Mais equipes usando a plataforma |
| Deploy em produção | MVP validado em homologação |
| Descomissionamento do legado (fase 2) | Migração do banco concluída. Remove a feature toggle, a aplicação do servidor antigo e o banco antigo já migrado |
| Migração do banco em conjunto com as aplicações registradas | O registro mostra as aplicações do mesmo banco prontas para migrar juntas |
| Autenticação com Claude e ChatGPT como provedores de modelos | Primeira versão validada só com o Bedrock |
| Integração direta com o Datadog | O envio manual da exportação de logs mostrar-se limitado |
| Acessibilidade nos testes de usabilidade | Decisão do dono do produto: não entra no início; entra quando o MVP estiver estável |
| Modernização de mainframe (fase 2) | Planejada, fora desta entrega. O caminho (extração de regras, banco e integrações) será definido quando a fase começar. O MVP foca em SQL Server, cerca de 80% dos casos |
| Multi-cloud, faturamento | Decisão comercial futura |

**Nunca**
- Guardar credenciais em texto puro.
- Executar código gerado fora do sandbox.
- Implantar sem confirmação explícita.

## Invariants
Cada regra passa ou falha. Os valores numéricos citados são os padrões; todos são parâmetros (INV-16).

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

## Shared nouns and seams
| Substantivo | O que é | Estados principais | Onde fica o registro |
|---|---|---|---|
| Projeto | Aplicação legada a modernizar, com repositório, stack alvo e volumetria | criado, ativo, concluído | Banco da plataforma |
| Execução | Uma passada do pipeline sobre um projeto | descobrindo, aguardando aprovação, construindo, testando, implantando, pausada, concluída, falhou, cancelada | Banco da plataforma |
| Artefato | ARQUITETURA.md, HISTORIAS.md, código, IaC, relatórios | gerado, editado, aprovado | Armazenamento de artefatos |
| Dependência | Integração ou outra aplicação que usa o legado, o banco legado ou os serviços que a plataforma entrega (API e banco) | confirmada, suposição, adaptada | ARQUITETURA.md e banco da plataforma |
| Aprovação | Decisão de uma pessoa em um ponto do pipeline | pendente, aprovada, rejeitada | Banco da plataforma |
| Execução de agente | Uma chamada de um agente, com histórico, tokens e custo | em andamento, concluída, falhou | Banco da plataforma |
| Alerta de falha | Falha estruturada enviada ao agente responsável | aberto, resolvido | Banco da plataforma |
| Banco compartilhado | Banco legado usado por uma ou mais aplicações, com a estratégia (migrar ou manter) e as aplicações vinculadas | mantido na fase 1, migração planejada, migrado | Banco da plataforma |
| Feature toggle de banco | Chave por ambiente (desenvolvimento, homologação e produção) que ajusta a string de conexão do banco da aplicação modernizada. Exemplo: desenvolvimento no banco novo e produção no banco antigo. | banco legado, banco novo | Código da aplicação e banco da plataforma |
| Parâmetro | Limite, meta ou faixa de OKR editável | vigente, alterado | Banco da plataforma |
| Ambiente de homologação | Stack AWS criada para o projeto | criado, ativo, destruído | AWS |

```mermaid
flowchart LR
  P[Moderniza.AI] -->|Converse API| B[Provedor de modelos: Bedrock]
  P -->|clona repositório| G[GitHub, GitLab, Bitbucket, CodeCommit ou .zip]
  P -->|executa código gerado| S[Sandbox Docker]
  P -->|Terraform plan e apply| A[Conta AWS de homologação]
  P -->|identidade| I[Login de Tech Lead, Arquiteto e Gestor]
  P -.->|lê o banco| D[Banco legado SQL Server]
  P -.->|evidências de uso| L[Exportação de logs: SQL Profiler e Datadog]
```

Dono do outro lado: provedor de modelos (AWS Bedrock), repositórios (o cliente), banco legado (o cliente; SQL Server no MVP), identidade (usuário e senha locais no MVP, ver a arquitetura), logs, SQL Profiler e Datadog (o cliente, por exportação). Rede e latência até o SQL Server de homologação já foram testadas e estão adequadas.

## Journeys
Papéis no lugar de nomes; nomes reais ficam para as histórias.

**UJ-1 — Modernização de ponta a ponta.** O Tech Lead cria o projeto. A Descoberta gera arquitetura, histórias e o mapa de dependências. O Tech Lead e o Arquiteto aprovam, com o relatório de custo quando passar de R$ 200,00. A Construção e Testes gera e valida a aplicação. A Infraestrutura e Deploy publica em homologação e retesta. O Tech Lead atesta "modernizado".

```mermaid
flowchart LR
  A[Tech Lead cria projeto - E02] --> B[Descoberta e mapa de dependências - E04]
  B --> C{Tech Lead e Arquiteto aprovam, com custo se maior que R$ 200 - E03}
  C -->|sim| D[Construção e Testes - E05]
  C -->|rejeita com comentário| B
  D --> E[Infraestrutura e Deploy - E06]
  E --> F{Tech Lead atesta modernizado - E03}
  F -->|sim| G[Entrega: download ou push - E07]
```

**UJ-2 — Falha e continuação.** Um teste falha. O orquestrador entrega o alerta ao agente responsável, com o histórico do agente que produziu a falha. O agente continua de onde parou. O ciclo repete até passar ou até o limite, quando a execução pausa para uma pessoa (E05, E06).

**UJ-3 — Conferência da arquitetura alvo.** O Arquiteto abre os artefatos da Descoberta, confere a arquitetura alvo, a escolha de banco e o mapa de dependências, e aprova ou rejeita com comentário. O Tech Lead faz o mesmo (E03, E04).

**UJ-4 — Decisão do banco com aplicações satélites.** Depois da Descoberta, o mapa mostra 2 ou mais aplicações no mesmo banco. A plataforma pergunta ao Tech Lead e ao Arquiteto se mantêm o banco e migram depois, ou se migram o banco e priorizam as aplicações satélites. O porte das aplicações pesa na escolha. Com o banco mantido, a Construção e Testes moderniza a aplicação (por exemplo, .NET Framework 4.6 para .NET 10) com a feature toggle de cada ambiente, e a plataforma registra a aplicação e o banco para a migração conjunta futura. A aplicação sobe em um novo repositório (E03, E04, E05, E07).

## Capabilities Matrix
| ID | Capability | Owning Epics | OKRs Moved |
|---|---|---|---|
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

## Epic map

Épicos confirmados pelo dono do produto. Ordem de construção: E01, E04, E02, E03, E05, E06, E07. O E04 vem logo depois do E01.

### E01: Fundação, configurações e parâmetros
CAP-1, CAP-9. Entrega a base do projeto, o login local com os papéis Tech Lead, Arquiteto e Gestor, as telas Configurações > Agentes, > AWS e > Metas e limites, o teste de conexão ao provedor de modelos, a troca de idioma (português e inglês) e o tema claro e escuro. Resultado verificável: um agente é testado e um limite de cobertura é alterado pela interface. Move OKR-1 a OKR-3. Precisa de: nada.
Saved for this epic: Tech Lead e Gestor editam os parâmetros. A primeira versão usa só o Bedrock. A autenticação com Claude e ChatGPT fica para depois, e o código deve permitir essa adaptação.

### E02: Orquestrador, painel e custos
CAP-2, CAP-7. Entrega a máquina de estados, a fila, o log em tempo real, o dashboard e o custo por agente e projeto. Resultado verificável: uma execução simulada passa pelos estados e reinicia sem perder o ponto, inclusive a Descoberta do E04. Precisa de: E01.
Saved for this epic: —

### E03: Identidade e aprovações
CAP-6. Entrega a dupla aprovação antes da Construção e Testes com registro de quem, data e hora, o relatório de custo acima de R$ 200,00, a aprovação do Tech Lead no fim da Construção e Testes, a confirmação de deploy e o aceite final do Tech Lead, com o checklist de aceite (verificações automáticas e itens do Tech Lead). Resultado verificável: a Construção e Testes só inicia com as duas aprovações registradas. Precisa de: E02.
Saved for this epic: o checklist de aceite tem duas partes. Verificações automáticas (INV-29): coberturas acima dos pisos, testes de contrato sem falha, aplicação respondendo em homologação com testes pós-deploy passando e custo de IA dentro do limite. Itens do Tech Lead (INV-30), todos obrigatórios: mapa de dependências completo; estratégia de banco aplicada, com a feature toggle de cada ambiente funcionando quando o banco é mantido; a aplicação nova cobre o que o legado fazia; código em repositório novo com o legado intacto; plano de adaptação dos outros consumidores do banco registrado, quando houver; segurança revista (IAM, segredos e dependências); documentação revista (README e ARQUITETURA.md atualizados). O Tech Lead pode dar o aceite final mesmo tendo aprovado a arquitetura. O Gestor também pode aprovar na dupla aprovação, e a aprovação dele consta no registro.

### E04: Descoberta
CAP-3, CAP-10. Entrega a ingestão do repositório e o agente que gera ARQUITETURA.md e HISTORIAS.md, com escolha de banco justificada, tabela De → Para, mapa de dependências honesto, a escolha de estratégia de banco (migrar ou manter), a análise de evidências de uso (exportação de logs, arquivo do SQL Profiler e informações do Datadog, enviadas pelo Tech Lead) e o registro das aplicações e dos bancos mantidos. Resultado verificável: um legado de exemplo gera os documentos com dependências marcadas como confirmadas ou suposição. Move OKR-1 e OKR-4. Precisa de: E01.
Saved for this epic: o mapa depende também de informação do Tech Lead (outros sistemas que usam o banco), porque o repositório sozinho não mostra isso. A partir de 2 aplicações no mesmo banco, a Descoberta pergunta se mantém o banco e migra depois, ou se migra o banco e prioriza as aplicações satélites. O porte das aplicações pesa na escolha, e o Tech Lead e o Arquiteto decidem na aprovação da Descoberta.

### E05: Construção e testes
CAP-4, CAP-10. Entrega o sandbox, o Agente de Codificação, o Agente de Testes, a autocorreção com histórico do agente que falhou os testes de contrato com os consumidores e a feature toggle de banco. Resultado verificável: uma falha proposital é corrigida no ciclo seguinte e as coberturas passam dos limites. Move OKR-1 a OKR-4. Precisa de: E04, E03.
Saved for this epic: a feature toggle troca a string de conexão por ambiente (desenvolvimento, homologação e produção). A plataforma só implanta em homologação (INV-8).

### E06: Infraestrutura e deploy
CAP-5. Entrega o Terraform gerado, o plano com custo (a estimativa de custo da AWS é só informativa), a confirmação do Tech Lead, o deploy em homologação, os testes pós-deploy, o ciclo de correção com novo deploy e o botão de destruir. Resultado verificável: a aplicação responde na URL de homologação. Precisa de: E05.
Saved for this epic: —

### E07: Entrega do resultado
CAP-8. Entrega o download (.zip) e o push para novo repositório. Resultado verificável: o código e o IaC saem da plataforma. Precisa de: E06.
Saved for this epic: a aplicação modernizada sobe sempre em um novo repositório (INV-26).

Decisão de ordem: o **E04** vem logo depois do E01 e antes de E02 e E03, porque o maior risco é a qualidade do que a IA extrai de um legado real. Até o E02 existir, a Descoberta roda com um registro de execução mínimo.

## Deferred decisions and risks
| ID | Decisão ou pergunta | Quem resolve | Quando |
|---|---|---|---|
| OQ-5 | Alinhar o protótipo ao PRD: 4 agentes, sem operador separado, com Gestor, e a etapa 2 chamada "Construção e Testes". | Produto | Antes de validar com usuários |

**Riscos**

| Risco | O que fazemos |
|---|---|
| Qualidade da IA em legados reais | Começar pela Descoberta com um legado real antes de investir nas outras etapas. |
| Aplicação órfã ou consumidores do banco quebrados | Mapa de dependências honesto (INV-13), plano de adaptação (INV-14) e testes de contrato (INV-17). |
| O repositório não mostra quem usa o banco | Analisar a exportação de logs, o arquivo do SQL Profiler e as informações do Datadog que o Tech Lead enviar (INV-27), pedir ao Tech Lead os consumidores conhecidos e marcar o resto como suposição. |
| Dependência de um provedor de modelos ou de autenticação | Primeira versão só com Bedrock, com camada trocável de provedor para a adaptação futura e credenciais fora do código (INV-9). |
| Gasto descontrolado de tokens | Limite por execução e por agente (INV-11), relatório de custo na aprovação (INV-15). |
| Migração de banco esquecida ou feature toggle que nunca é desligada | Registro das aplicações e do banco (INV-23) e o descomissionamento do legado na fase 2. |
| Código ou IAM gerado inseguro | Sandbox, menor privilégio, revisão humana antes do deploy. |
| Deploy acidental | Confirmação explícita (INV-7) e só homologação (INV-8). |

## Assumptions

| Onde | Suposição |
|---|---|
| Problem and users | O custo e o prazo atuais da modernização manual não foram informados. |
| OKRs | O Tech Lead é quem julga as metas. |
| Scope and non-goals | O que traria cada item de "Depois" para dentro do escopo (perfis, produção, multi-cloud) é suposição do PM. |
| Scope and non-goals (plataforma) | Para legados que não são .NET Framework, a plataforma alvo depende da stack escolhida pelo Tech Lead. |
| Invariants (INV-28) | A aprovação do Gestor vale na dupla aprovação da Descoberta. O aceite final, a aprovação da Construção e Testes e a confirmação de deploy continuam só do Tech Lead. |
| Epic map | A Descoberta mínima (E04) roda antes do orquestrador completo (E02). O E02 passa a conduzi-la e a retomá-la depois. |
