---
title: "Arquitetura — Moderniza.AI"
template: arch-spine
version: 1.0.0
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - "../prd-moderniza-ai/prd-moderniza-ai.md"
  - "../../../Instruções"
  - "../../../prototipo/index.html"
---

# Arquitetura — Moderniza.AI

## Table of Contents

- [Context and inherited invariants](#context-and-inherited-invariants)
- [Coupling radar](#coupling-radar)
- [Design paradigm and boundaries](#design-paradigm-and-boundaries)
- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries)
- [Invariants and decisions](#invariants-and-decisions)
- [Consistency conventions](#consistency-conventions)
- [Stack](#stack)
- [Structural seed and operations](#structural-seed-and-operations)
- [Contract index](#contract-index)
- [Capability map](#capability-map)
- [Explicitly deferred decisions](#explicitly-deferred-decisions)
- [Open questions](#open-questions)
- [Orientação de exportação do SQL Profiler](#orientação-de-exportação-do-sql-profiler)

## Context and inherited invariants
Base: [PRD](../prd-moderniza-ai/prd-moderniza-ai.md) (final) e [iniciativa](../initiative-moderniza-ai.md). Não há `arch-enterprise` pai. Projeto novo, sem código a ratificar. O [protótipo](../../../prototipo/index.html) é só referência de UX.

**Metas que a arquitetura precisa respeitar** (piso Passável; todas são parâmetros, INV-16)

| OKR | Piso | O que a arquitetura precisa garantir |
|---|---|---|
| OKR-1 Regras de negócio com teste | acima de 95% | Rastro RN-xxx → teste, calculado pelo relatório do Agente de Testes |
| OKR-2 Cobertura unitária | acima de 90% | Relatório de cobertura lido pelo orquestrador a cada execução |
| OKR-3 Jornadas E2E | acima de 90% | Relatório de jornadas lido pelo orquestrador |
| OKR-4 Dependências mapeadas | 100% das conhecidas | Cada dependência com marca confirmada ou suposição |

**Invariantes do PRD que viram decisão aqui:** INV-1 a INV-12, INV-15, INV-16, INV-18, INV-19, INV-24 a INV-27, INV-29 a INV-31 (decisões AD-2 a AD-13). As demais (INV-13, 14, 17, 20 a 23) são de conteúdo dos agentes e ficam nos épicos E04 e E05.

## Coupling radar
Cruzamentos que vários épicos compartilham. Nenhum vira tabela ou endpoint aqui.

| Sinal | Épicos | Decisão |
|---|---|---|
| Máquina de estados e histórico de transições | E02, E03, E04, E05, E06 | AD-2 |
| Aprovação como dado, com guarda no orquestrador | E03, E04, E05, E06 | AD-4 |
| Identidade e papéis | E01, E03 | AD-11 |
| Parâmetros lidos em tempo de execução (metas, limites, custo) | E01, E02, E05 | AD-9 |
| Alerta de falha e histórico entre agentes | E05, E06 | AD-5 |
| Contagem de tokens e custo | E02, E04, E05, E06 | AD-9 |
| Execução isolada (sandbox, Terraform) | E05, E06 | AD-6, AD-7 |
| Artefatos e segredos | todos | AD-10, AD-8 |

## Design paradigm and boundaries
**Paradigma:** monólito modular com um trabalhador assíncrono. Um backend FastAPI com módulos de fronteira clara, um worker que executa os passos e uma interface Next.js. Um único time e um único banco; microsserviços não se pagam no MVP. A orquestração fica isolada num módulo para trocar por AWS Step Functions depois (AD-2).

| Módulo | Dono dos dados | Observação |
|---|---|---|
| `identity` | Usuários, papéis, sessões | Interface `IdentityProvider` (AD-11) |
| `projects` | Projeto, volumetria, configuração de agentes e AWS | Segredos cifrados (AD-8) |
| `orchestration` | Execução, estados, histórico de transições, fila | Único módulo que muda estado (AD-2) |
| `approvals` | Aprovações e aceites | Só acrescenta registros (AD-4) |
| `agents` | Execução de agente, histórico, tokens, custo, alertas de falha | Fala com `ModelProvider` (AD-3) |
| `evidence` | Exportações de logs e consolidado de uso | AD-12 |
| `sandbox` | Containers de execução | Processo separado (AD-6) |
| `deploy` | Plano, apply e destruição em homologação | Processo separado (AD-7) |
| `artifacts` | ARQUITETURA.md, HISTORIAS.md, código, IaC, relatórios | Interface de armazenamento (AD-10) |
| `parameters` | Metas, limites, faixas, custo | AD-9 |

Auth, auditoria e telemetria: toda ação humana carrega o usuário autenticado. Toda transição de estado, aprovação e chamada de modelo grava um evento com data e hora. Os eventos provam os OKRs: relatórios de teste (OKR-1 a OKR-3) e mapa de dependências (OKR-4) ficam como artefatos ligados à execução.

```mermaid
flowchart TD
  UI[Interface Next.js] --> API[API FastAPI]
  API --> ID[identity]
  API --> PR[projects]
  API --> AP[approvals]
  API --> OR[orchestration]
  OR --> Q[Fila Redis e Celery]
  Q --> W[Worker]
  W --> AG[agents]
  AG --> MP[ModelProvider - Bedrock]
  W --> EV[evidence]
  W --> SB[sandbox]
  W --> DP[deploy]
  OR --> PA[parameters]
  AG --> AR[artifacts]
  OR --> DB[(PostgreSQL)]
  AP --> DB
  AG --> DB
  AR --> FS[(Sistema de arquivos ou S3)]
  SB --> DK[Docker: container por agente]
  DP --> TF[Container Terraform]
  TF --> AWS[Conta AWS de homologação]
```

## AI and probabilistic boundaries
**O código determinístico manda em:** aprovação, transição de estado, limites de ciclo e de custo, contagem de cobertura, cálculo de custo e execução de comandos. O modelo só propõe: arquitetura, histórias, código, testes e IaC.

| Passo probabilístico | Verificação determinística | Se falhar |
|---|---|---|
| Descoberta gera ARQUITETURA.md e HISTORIAS.md | Esquema do documento, cada dependência com marca, De → Para completo | Alerta de falha e nova tentativa (AD-5) |
| Codificação gera código | Compila e roda no sandbox | Alerta de falha ao agente |
| Testes gera testes | Cobertura medida pelas ferramentas, não pelo modelo | Pausa ao atingir o limite de ciclos |
| Infra gera Terraform | `terraform validate` e `plan` | Alerta de falha ao agente |

- **Saída malformada ou ferramenta com erro:** a camada de provedor valida o formato (esquema de tool use) e devolve o erro ao agente como alerta. Sem confiança baixa nem resposta vazia aceita como sucesso.
- **Queda do Bedrock:** retry com espera crescente; esgotado, a execução pausa (INV-12). Não há alternativa sem IA: a plataforma não modernizaria nada sem o modelo. [ASSUMPTION: aceitável no MVP.]
- **Menor privilégio dos agentes:** só o Agente de Codificação e o de Testes executam comandos (AD-6). O de Infra só gera Terraform. Nenhum agente chama `apply` (AD-7). Nenhum agente aprova ou muda estado.
- **Injeção de prompt:** o conteúdo do legado e dos logs é dado hostil. Ele nunca decide aprovação, deploy ou comando fora da lista permitida. A guarda está no código (AD-4, AD-6, AD-7), não no texto do prompt.
- **Isolamento:** o agente de um projeto não lê dados de outro. A busca de artefatos é sempre filtrada por execução.
- **Gates de regressão:** as coberturas e o limite de ciclos vêm de `parameters` (padrões: 95%, 90%, 90%, 3). Um conjunto de legados de referência para regressão dos agentes é decisão do E04 (ver Explicitly deferred decisions).
- **Disjuntores:** máximo de ciclos por etapa, tokens e custo por execução e por agente, tempo máximo por comando no sandbox, máximo de chamadas de ferramenta por turno. Todos são parâmetros. Ao estourar, o orquestrador interrompe (INV-6, INV-11). O log de rastreio mascara segredos antes de gravar (AD-8).

## Invariants and decisions

### AD-1 — Monólito modular com worker
- **Binds:** all
- **Prevents:** microsserviços prematuros e módulos que gravam no banco uns dos outros.
- **Rule:** Um backend com módulos de fronteira clara, um worker e uma interface. Um módulo só lê o dado de outro pela interface pública dele. [ADOPTED] (stack sugerida na especificação, confirmada pelo dono do produto).
- **Why:** MVP de um time, com risco no conteúdo gerado pela IA, não na escala.

### AD-2 — Orquestrador determinístico, estado persistido, fila substituível
- **Binds:** E02, E03, E04, E05, E06
- **Prevents:** estado só em memória, passo que muda de estado fora do orquestrador, acoplamento ao Celery.
- **Rule:** O estado da execução vive no PostgreSQL. Só `orchestration` muda estado, e cada transição grava um evento (INV-12). Após reinício, o worker retoma do último estado. A fila (Celery) fica atrás de uma interface de despacho de passos; trocar por Step Functions não altera os agentes. Cada etapa pode ser reexecutada individualmente. Passos são idempotentes por `execucao_id` e número do passo.
- **Why:** INV-12 exige retomada. A especificação pede o módulo isolado para a troca futura.

### AD-3 — Camada de provedor de modelos
- **Binds:** E01, E04, E05, E06
- **Prevents:** chamadas diretas ao Bedrock espalhadas pelos agentes; model ID fixo no código.
- **Rule:** Os agentes só falam com a interface `ModelProvider`. A única implementação do MVP é a do Bedrock (Converse e ConverseStream, com tool use). O ID do modelo, a região e os parâmetros vêm da configuração do agente. Adaptar Claude ou ChatGPT depois é uma nova implementação, sem mudar os agentes. [ADOPTED] (decisão do dono do produto: só Bedrock no início).
- **Why:** O dono do produto quer a autenticação com Claude e ChatGPT depois.

### AD-4 — Aprovação é dado, a guarda fica no orquestrador
- **Binds:** E03, E04, E05, E06
- **Prevents:** aprovação só na interface; registro editável; aprovação duplicada sem rastro.
- **Rule:** Cada aprovação é uma linha que só se acrescenta: execução, ponto de passagem, versão do artefato, decisão (aprovada ou rejeitada), comentário, usuário, papel e data e hora (INV-2). O orquestrador só avança quando as linhas exigidas existem para a versão atual do artefato: Tech Lead e Arquiteto na Descoberta (INV-1), com a mesma pessoa aceita em linhas separadas (INV-3) e o Gestor valendo por qualquer um dos dois (INV-28); Tech Lead no fim da Construção e Testes (INV-19), na confirmação de deploy (INV-7) e no aceite (INV-4). Rejeição: a Descoberta volta a rodar com o comentário e o histórico anterior; a nova versão pede aprovação de novo; as linhas da versão rejeitada permanecem; isso não conta nos ciclos de autocorreção (INV-31). [ADOPTED] (OQ-8 decidido pelo dono do produto em 2026-12-09). O aceite final guarda o resultado das verificações automáticas (coberturas, contratos, resposta em homologação, custo) e cada item do checklist do Tech Lead. O botão de aceite só habilita com tudo passando e todos os itens marcados; se uma verificação automática falhou, o Tech Lead aceita com justificativa, que também é registrada (INV-29, INV-30). [ADOPTED] (OQ-7 decidido pelo dono do produto em 2026-12-09).
- **Why:** INV-1 a INV-4, INV-7 e INV-19 precisam passar ou falhar sem depender de quem usa a tela.

### AD-5 — Autocorreção com histórico do agente que falhou
- **Binds:** E05, E06
- **Prevents:** reiniciar do zero a cada falha; ciclo infinito; perda do contexto da falha.
- **Rule:** Uma falha vira um alerta estruturado (origem, causa, saída da ferramenta) ligado à execução do agente que a produziu. O agente que corrige recebe esse alerta e o histórico da execução que falhou (INV-5). O orquestrador conta os ciclos por etapa. Ao chegar ao limite do parâmetro (padrão 3), pausa e pede intervenção humana (INV-6). Pausar mantém todo o histórico.
- **Why:** OKR-1 a OKR-3 não podem subir à custa de correções sem fim.

### AD-6 — Sandbox: um container por execução de agente, em processo separado
- **Binds:** E05
- **Prevents:** código gerado rodando no host ou na API; acesso do container à rede interna; acesso ao socket do Docker pela API.
- **Rule:** O módulo `sandbox` roda como processo separado e é o único com acesso ao Docker. A API não monta o socket. Cada execução de agente usa um container novo, sem privilégio, com limite de CPU, memória e tempo, sistema de arquivos de trabalho descartável e rede restrita (só o necessário para baixar dependências, por lista). Só comandos de uma lista permitida são executados (INV-10). O container não recebe credenciais da plataforma nem da AWS.
- **Why:** INV-10 e a regra "Nunca executar código gerado fora do sandbox".

### AD-7 — `terraform apply` isolado, de plano salvo, só em homologação
- **Binds:** E06
- **Prevents:** apply sem confirmação; apply em conta errada; credenciais de longa duração no worker; deploy em produção.
- **Rule:** O módulo `deploy` roda o Terraform em um container dedicado. As credenciais são temporárias, por assume-role em um papel que existe só na conta de homologação (INV-8). Antes de qualquer comando, o código confere o ID da conta e a região contra o parâmetro de homologação. O fluxo é `init`, `validate`, `plan -out`, mostrar plano e custo, aguardar a confirmação do Tech Lead (INV-7), e `apply` somente do arquivo de plano salvo e confirmado. Se o plano mudou depois da confirmação, a confirmação é invalidada. O estado do Terraform fica em um bucket da conta de homologação, por projeto. O botão destruir exige confirmação. O agente de Infra gera o código; ele nunca chama `apply`. O custo estimado da AWS é informativo e não bloqueia (INV-20).
- **Why:** INV-7, INV-8, INV-20 e o risco "Deploy acidental".

### AD-8 — Segredos cifrados e fora de logs e prompts
- **Binds:** all
- **Prevents:** credencial em texto puro; token em log, prompt ou artefato.
- **Rule:** Tokens de repositório e credenciais AWS ficam cifrados em repouso com chave fora do banco (variável de ambiente no MVP, KMS depois) (INV-9). O servidor nunca devolve o segredo à interface depois de salvar. O mascaramento de padrões de segredo acontece antes de gravar log ou enviar texto ao modelo. O repositório legado é lido com credencial somente leitura.
- **Why:** INV-9.

### AD-9 — Parâmetros versionados e disjuntores de custo
- **Binds:** E01, E02, E05
- **Prevents:** limite fixo no código; meta alterada sem rastro; gasto sem teto.
- **Rule:** Metas, coberturas, limite de aplicações por banco, ciclos, custo e faixas dos OKRs ficam na tabela `parameters`, lida em tempo de execução. Só Tech Lead e Gestor editam (INV-16), e cada alteração grava quem, quando, valor anterior e novo. A execução registra os valores vigentes quando começa. Cada chamada de modelo grava tokens e custo, por agente e por projeto. O orquestrador interrompe ao atingir o limite de tokens ou custo (INV-11), impede o pedido de aprovação se alguma cobertura medida está abaixo do limite (INV-18) e anexa o relatório de custo de IA ao pedido quando passa de R$ 200,00 (INV-15). O custo é calculado a partir dos tokens por um conversor parametrizável: preço por 1.000 tokens de entrada e de saída, por modelo, mais a taxa de câmbio para reais. O Tech Lead ou o Gestor ajusta o conversor quando o preço do token mudar, e cada chamada guarda o preço vigente na hora do cálculo. [ADOPTED] (decisão do dono do produto em 2026-12-09).
- **Why:** O dono do produto quer ajustar as metas conforme os desafios.

### AD-10 — Artefatos atrás de uma interface de armazenamento
- **Binds:** E04, E05, E06, E07
- **Prevents:** caminhos de arquivo espalhados; troca para S3 que exija reescrita.
- **Rule:** Artefatos são gravados pela interface `ArtifactStore`, com versão e hash por artefato. O MVP usa o sistema de arquivos local. S3 é uma segunda implementação. Cada versão pertence a uma execução, e a aprovação aponta para a versão (AD-4). [ADOPTED] (especificação, seção 8).
- **Why:** A aprovação precisa apontar para o conteúdo exato que foi aprovado.

### AD-11 — Identidade local com papéis, atrás de `IdentityProvider`
- **Binds:** E01, E03
- **Prevents:** papel decidido na interface; senha em texto puro; reescrita das aprovações quando entrar SSO.
- **Rule:** O MVP usa usuário e senha locais, senha com hash (argon2id), sessão por cookie seguro com expiração e proteção contra CSRF. Os papéis são Tech Lead, Arquiteto e Gestor, e a API confere o papel em cada rota. A interface `IdentityProvider` devolve usuário e papel; trocar por SSO (OIDC) não muda o registro de aprovações. [ADOPTED] (OQ-6 decidido pelo dono do produto em 2026-12-09).
- **Why:** A dupla aprovação precisa de identidade real, e o SSO pode entrar sem refazer o modelo.

### AD-12 — Evidências de uso: exportação enviada, resumida em código
- **Binds:** E04
- **Prevents:** arquivo bruto enviado ao modelo; leitura de arquivo grande em memória; dado pessoal em prompt.
- **Rule:** O Tech Lead envia a exportação (log de acesso, arquivo do SQL Profiler ou dados do Datadog), e a plataforma não se conecta ao Datadog (INV-27). O módulo `evidence` lê o arquivo em fluxo e agrega por consumidor (aplicação, host, login e objeto de banco acessado), com contagem e período. Só o resumo agregado vai ao Agente de Descoberta, e valores pessoais são mascarados antes. Cada consumidor achado entra no mapa como confirmado (se também aparece no código ou no Tech Lead) ou suposição. Tamanho máximo e formatos aceitos são parâmetros. Formato do SQL Profiler no MVP: CSV gerado por `fn_trace_gettable` com as colunas `ApplicationName`, `HostName`, `LoginName`, `DatabaseName`, `ComandoResumido` (primeiros 500 caracteres do `TextData`) e `QtdExecucoes`. A tela de envio mostra a orientação de captura e de exportação (ver [Orientação de exportação do SQL Profiler](#orientação-de-exportação-do-sql-profiler)). [ADOPTED] (orientação do dono do produto em 2026-12-09).
- **Why:** Responde ao risco "O repositório não mostra quem usa o banco" sem estourar o contexto do modelo.

### AD-13 — Ambientes e feature toggle por ambiente
- **Binds:** E05, E06
- **Prevents:** string de conexão de produção em homologação; toggle que muda por código em vez de configuração.
- **Rule:** A aplicação modernizada lê a string de conexão de uma configuração por ambiente (desenvolvimento, homologação, produção), e a toggle escolhe entre banco legado e banco novo. A plataforma só escreve a configuração de homologação, e confere que o banco indicado pertence ao ambiente de homologação (INV-25). A aplicação sai em um novo repositório, e o legado nunca recebe escrita (INV-26). Registro das aplicações e do banco mantido fica no banco da plataforma (INV-23). A remoção da toggle é do descomissionamento (fase 2).
- **Why:** INV-24, INV-25, INV-26 e a estratégia em fases do PRD.

## Consistency conventions
| Concern | Convenção |
|---|---|
| Nomes de código | Inglês no código, tabelas e API; português na interface e nos documentos gerados |
| Tabelas e colunas | `snake_case`, singular para entidade (`execution`, `approval`) |
| IDs | UUID para entidades da plataforma; IDs humanos de projeto (`slug`) só para exibição |
| Datas e horas | UTC, ISO 8601, com fuso; a interface converte para exibir |
| Dinheiro | Inteiro em centavos mais a moeda; nunca ponto flutuante |
| Erros da API | Envelope `{code, message, details, correlation_id}` |
| Eventos de estado | `<substantivo>.<verbo no passado>` (`execution.paused`), com `execution_id` |
| Mutação | Só pelo módulo dono do dado (AD-1); aprovações e eventos só acrescentam |
| Logs | Estruturados (JSON), com `correlation_id` e `execution_id`; segredos mascarados (AD-8) |
| Configuração | Variáveis de ambiente para infraestrutura; `parameters` para regras de negócio (AD-9) |
| Autorização | Papel conferido em cada rota da API, nunca só na interface |
| Idioma da interface | Dicionário PT-BR e EN com chaves estáveis |

## Stack
Versões abaixo vêm de memória e **não foram verificadas na web**. [ASSUMPTION: fixar a versão estável corrente de cada item no início do E01.]

| Nome | Versão |
|---|---|
| Python | 3.12 ou mais recente |
| FastAPI | 0.1xx (linha estável corrente) |
| Pydantic | 2.x |
| SQLAlchemy e Alembic | 2.x e 1.x |
| Celery | 5.x |
| Redis | 7.x |
| PostgreSQL | 16 ou mais recente |
| Next.js e React | linha estável corrente |
| TypeScript, Tailwind, shadcn/ui | linha estável corrente |
| Mermaid, Monaco Editor | linha estável corrente |
| boto3 | linha estável corrente |
| Docker e Docker Compose | linha estável corrente |
| Terraform | linha estável corrente |

**Plataforma alvo das aplicações modernizadas.** Legado .NET Framework, de qualquer versão, vai para o .NET 10 (INV-32; cerca de 80% dos casos). Outras linguagens usam a stack alvo escolhida no projeto. Essa regra vale para o que os agentes geram, não para a stack da plataforma acima.

A escolha da stack tem decisão: AD-1 (monólito modular com worker, stack da especificação), AD-2 (Celery atrás de interface) e AD-3 (Bedrock atrás de interface).

## Structural seed and operations
**Ambientes e implantação da plataforma.** A plataforma toda sobe com `docker compose up` (API, worker, Redis, PostgreSQL e interface), como a especificação pede. No MVP ela roda local, na máquina ou no servidor do time. [ADOPTED] (decisão do dono do produto em 2026-12-09). Hospedar na AWS fica para depois. A plataforma entrega só em homologação (INV-8).

**Provedores.** Modelos: Bedrock, em uma região configurável. Nuvem de destino: uma conta AWS de homologação, acessada por assume-role (AD-7).

**Envelope operacional**

| Item | Padrão do MVP |
|---|---|
| Cópia de segurança | Quem opera a plataforma alinha a rotina (banco e artefatos). A plataforma exibe um aviso no início do processo (primeiro acesso e criação de projeto) lembrando que o backup não é automático. [ADOPTED] (decisão do dono do produto em 2026-12-09). |
| Retomada | Reiniciar o worker retoma do último estado (INV-12) |
| Escala | Um worker por vez no começo; mais workers sem mudar os módulos (passos idempotentes, AD-2) |
| Teto de gasto de IA | Por execução, por agente e por projeto, todos parâmetros (AD-9) |
| Execuções paralelas | Limite configurável para proteger o sandbox e o custo |
| Telemetria | Logs estruturados, eventos de estado, tokens e custo por execução |
| Verificação antes de entregar | Cobertura medida e testes de contrato (INV-17, INV-18), plano do Terraform confirmado (AD-7) |

**Estrutura de diretórios**

```
moderniza-ai/
  docker-compose.yml
  backend/
    app/
      identity/  projects/  orchestration/  approvals/
      agents/    evidence/  sandbox/        deploy/
      artifacts/ parameters/
      providers/  (ModelProvider, Bedrock)
    migrations/
    tests/
  frontend/
  infra/        (Dockerfiles do sandbox e do Terraform)
```

**Entidades centrais (só nomes e relações)**

```mermaid
erDiagram
  USER ||--o{ APPROVAL : "decide"
  PROJECT ||--o{ EXECUTION : "tem"
  EXECUTION ||--o{ STATE_EVENT : "registra"
  EXECUTION ||--o{ AGENT_RUN : "contém"
  EXECUTION ||--o{ ARTIFACT_VERSION : "produz"
  EXECUTION ||--o{ APPROVAL : "recebe"
  AGENT_RUN ||--o{ FAILURE_ALERT : "gera"
  PROJECT }o--o{ SHARED_DATABASE : "usa"
  SHARED_DATABASE ||--o{ DEPENDENCY : "tem"
  PROJECT ||--o{ ENVIRONMENT_CONFIG : "configura"
  PARAMETER ||--o{ PARAMETER_CHANGE : "muda"
  APPROVAL }o--|| ARTIFACT_VERSION : "aprova"
```

## Contract index
Os contratos concretos ficam nos épicos (`arch-epic`) e ainda não existem.

| Contrato | Status | Épico dono | Caminho canônico |
|---|---|---|---|
| `ModelProvider` (Converse, ConverseStream, tool use) | Stubbed | E01 | a definir em `arch-epic` do E01 |
| API da plataforma (projetos, execuções, aprovações) | Stubbed | E02, E03 | a definir |
| Registro de aprovações (AD-4) | Stubbed | E03 | a definir |
| Evento de estado da execução | Stubbed | E02 | a definir |
| `ArtifactStore` | Stubbed | E04 | a definir |
| Formato do mapa de dependências em ARQUITETURA.md | Stubbed | E04 | a definir |
| Interface do sandbox (executar comando, ler resultado) | Stubbed | E05 | a definir |
| Fluxo plano, confirmação e apply do Terraform | Stubbed | E06 | a definir |

## Capability map
| Épico | Módulo ou serviço | Decisões que governam |
|---|---|---|
| E01 Fundação, configurações e parâmetros | `projects`, `parameters`, `providers`, `identity` (base) | AD-1, AD-3, AD-8, AD-9, AD-11 |
| E02 Orquestrador, painel e custos | `orchestration`, `agents` (custos) | AD-2, AD-9 |
| E03 Identidade e aprovações | `identity`, `approvals` | AD-4, AD-11 |
| E04 Descoberta | `agents`, `evidence`, `artifacts` | AD-3, AD-10, AD-12, AD-13 |
| E05 Construção e testes | `agents`, `sandbox` | AD-5, AD-6, AD-13 |
| E06 Infraestrutura e deploy | `agents`, `deploy` | AD-5, AD-7 |
| E07 Entrega do resultado | `artifacts`, `projects` | AD-8, AD-10, AD-13 |

## Explicitly deferred decisions
| Decisão adiada | Épico dono | Gatilho para decidir |
|---|---|---|
| Versões exatas da stack | E01 | Início do E01, com verificação na web |
| Esquema de tabelas, endpoints e payloads | E01, E02, E03 | Quando cada `arch-epic` for escrito |
| Conjunto de legados de referência para regressão dos agentes | E04 | Antes de medir o primeiro legado real |
| Formato da exportação do Datadog e dos logs de acesso na ingestão (o do SQL Profiler está definido em AD-12) | E04 | Antes de implementar a ingestão |
| Hospedagem da plataforma na AWS e rotina de backup automática | E01 | Quando o uso sair do time de desenvolvimento |
| Lista de comandos permitidos e rede do sandbox | E05 | Ao desenhar o sandbox |
| Tamanho de plano do Terraform e política de IAM do papel de homologação | E06 | Ao desenhar o deploy |
| Estratégia de armazenamento no S3 | E07 | Quando o armazenamento local não bastar |
| Troca para Step Functions | E02 | Quando a fila local limitar a escala |
| SSO (OIDC) | E03 | Quando o dono do produto escolher o provedor |
| Provedores Claude e ChatGPT | E01 | Quando o Bedrock estiver validado |
| Mainframe (fase 2) | Produto | Quando a fase 2 começar |

## Open questions
Nenhuma pergunta aberta na arquitetura. Fica aberta no PRD apenas OQ-5 (alinhar o protótipo).

## Orientação de exportação do SQL Profiler
Texto que a tela de envio de evidências mostra ao Tech Lead (E04).

1. **Capture só o necessário.** Na captura do Profiler, traga apenas `ApplicationName`, `HostName`, `LoginName`, `DatabaseName` e `TextData`. Filtre `ApplicationName` para excluir ruído, como o SQL Server Management Studio e o SQLAgent.
2. **Converta o `.trc` em CSV pelo próprio SQL Server.** Leia o arquivo com `fn_trace_gettable` e agrupe as chamadas repetidas, o que reduz muito o tamanho:

```sql
SELECT
    ApplicationName,
    HostName,
    LoginName,
    DatabaseName,
    LEFT(CAST(TextData AS NVARCHAR(MAX)), 500) AS ComandoResumido,
    COUNT(*) AS QtdExecucoes
FROM fn_trace_gettable('C:\Caminho\SeuArquivo.trc', DEFAULT)
WHERE TextData IS NOT NULL
GROUP BY
    ApplicationName, HostName, LoginName, DatabaseName,
    LEFT(CAST(TextData AS NVARCHAR(MAX)), 500)
ORDER BY QtdExecucoes DESC;
```

3. **Salve a grade como CSV.** Botão direito na grade de resultados, depois "Save Results As...", e envie o arquivo na plataforma.
