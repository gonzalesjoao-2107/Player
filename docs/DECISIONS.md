# Decisões de implementação

## E01 · Configurações de AWS, agentes e parâmetros

- **Âmbito.** A configuração vale para a instalação do MVP. O Tech Lead administra AWS e agentes. O Gestor compartilha a edição de metas e limites. O Arquiteto continua com acesso à página de entrada e não edita configurações.
- **Identidade AWS.** O sistema só recebe referências de perfil e papel IAM. A cadeia do SDK fornece as credenciais. A API verifica a conta efetiva com STS antes das operações de catálogo e teste. Não há campos de chaves de acesso nem persistência das credenciais temporárias.
- **Concorrência.** Uma nova versão é acrescentada por chave quando o valor muda. Concorrência sobre uma versão desatualizada gera HTTP 409. O teste exige as versões salvas do agente e da AWS. Os parâmetros de execução deverão ser fixados por versão quando o E02 criar a execução.
- **Conexão.** Listar modelos usa o catálogo de texto ativo e os perfis de inferência disponíveis. O teste de conectividade usa Converse com uma única tentativa, mensagem fixa e limite de 16 tokens de saída. Cada teste manual exige confirmação. Não inspeciona repositórios, não executa ferramentas e não representa a avaliação do Harness.
- **Revisão.** A opção global controla revisões adicionais. A dupla aprovação da Descoberta, a aprovação da Construção, a confirmação do plano e o aceite final permanecem obrigatórios pelo PRD.
- **Valores iniciais.** Os pisos de cobertura, metas, quantidade de aplicações por banco, ciclos e limiar de relatório seguem o PRD. Na tela dos agentes, 2.048 tokens de saída e 100.000 tokens por execução são sugestões editáveis. Não há valor monetário, modelo ou taxa de câmbio presumidos para uma execução. A estimativa em R$ 200 aciona o relatório quando ultrapassada e não funciona como teto de gasto.
- **Separação de responsabilidades.** O E01 configura valores. O E02 será responsável por aplicar os limites acumulados e registrar consumo por execução. Ferramentas, base de conhecimento e prompt do agente são configurações para as próximas etapas. A implantação em homologação continua fora das ferramentas dos agentes.

## Direção de arquitetura · proposta do ChatGPT (2026-12-15)

Fonte: `ConversaChat.docx`, diagramas `item2.png` (Moderniza.AI 2.0) e `item5.png` (esteira de 8 etapas) e o parecer `docs/parecer-moderniza-agentcore.html`.

- **Decisão.** O MVP mantém o PRD: 3 etapas, 4 papéis de IA, orquestrador determinístico no monólito modular (AD-1, AD-2). A proposta de 12 agentes, Step Functions, Cognito, API Gateway e DynamoDB vira backlog de evolução (2.0), não substitui o desenho aprovado. A S1 já entregue assume o desenho atual.
- **Harness.** Avaliar o AgentCore Harness como experimento na Descoberta, atrás de uma interface `AgentRunner`, comparando com o ciclo de ferramentas próprio (`ModelProvider`, AD-3). A decisão de adotar fica para depois da comparação, no E02.
- **A verificar antes de embasar decisão.** Data de disponibilidade do Harness, limite de 15 minutos da integração Step Functions com `InvokeHarness`, caso CTBC Bank e plugin do Codex com AWS Transform. O chat não os verificou e a consulta à documentação da AWS não foi feita.
- **Aproveitar no MVP.** A matriz de controles (segregação de funções, segredos, egress, auditoria) como checklist do E02 e do E03. A regra "o agente recomenda, um mecanismo externo autoriza" nos requisitos do E03, já coerente com AD-4 e AD-7.
- **Fase 2 (mainframe).** Usar o AWS Transform como motor e o Moderniza.AI como orquestração e governança. Os testes de equivalência (golden master, COMP-3, EBCDIC, arredondamento decimal) entram como critério da fase 2.
- **Impacto na história 1.2.** Nenhum. A configuração dos 4 agentes, da AWS e o teste de conexão valem nos dois caminhos.

## Descoberta · história 4.1 (2026-12-16)

- **Fatia.** Módulo `backend/app/discovery`: ingestão (.zip ou Git raso), Agente de Descoberta pela interface `ModelProvider` (`converse`), artefatos versionados com hash (`ArtifactStore` em disco), rodadas, uso por chamada e teto simples. Tela mínima em `frontend/components/Discovery.tsx`.
- **Ingestão.** O .zip é extraído sem caminho fora da pasta, sem link simbólico e com limites de tamanho. O Git roda com `--depth 1`, https apenas, sem hooks; o token vai por variável de ambiente (`http.extraHeader`), nunca na URL nem nos argumentos. O `.git` é removido depois do clone (no Windows exige chmod nos arquivos).
- **Contexto.** Até 5 MB e 300 arquivos de texto, escolhidos por prioridade; `bin`, `obj`, `packages`, binários e arquivos acima de 200 KB ficam de fora, e a lista de cortes fica na rodada. O orçamento de texto também respeita o limite de tokens do agente (`token_limit − 2 × max_tokens`, 3 bytes por token). Sem nenhum arquivo dentro do contexto a rodada falha (`no_source_files`) em vez de inventar.
- **Teto (E04-REQ-22).** O acumulado de tokens e de custo (só com preço e câmbio) é conferido antes de cada chamada e depois da primeira. A segunda chamada pode passar do limite; nesse caso a rodada termina e marca `over_limit`. Limite atingido antes disso interrompe e não grava documentos parciais. Limites vêm do agente `discovery` do E01.
- **Versões por rodada.** Cada rodada guarda a versão do agente e dos parâmetros que usou. O E02 generaliza.
- **Token de repositório (INV-9).** Cifrado com Fernet; a chave é `MODERNIZA_SECRET_KEY` (ambiente, nunca no banco). Sem chave o servidor recusa token (503). A API devolve só `has_token`.
- **Papéis.** Criar, ler o legado e rodar: Tech Lead. Editar documentos e rejeitar: Tech Lead e Arquiteto. Ver: os três.
- **Rejeição (INV-31).** Abre outra rodada com o comentário e as versões anteriores; `correction_cycles` não muda.
- **Plataforma alvo (INV-32).** Se um `.csproj` aponta .NET Framework, o servidor garante a seção do .NET 10 no ARQUITETURA.md, mesmo que o modelo a esqueça.
- **Execução.** Em produção a rodada vai para a fila (Celery, `moderniza.discovery.run`); `MODERNIZA_DISCOVERY_INLINE=true` roda na própria requisição (desenvolvimento e testes). Estado mínimo do projeto: criado, descobrindo, descoberta pronta, interrompido, falhou. A máquina de estados e a retomada são do E02.
- **Verificação real (2026-12-16).** Legado `gonzalesjoao-2107/locadora`, Git raso, Bedrock `amazon.nova-lite-v1:0` em us-east-2, PostgreSQL 16.2 sem Docker: ARQUITETURA.md e HISTORIAS.md gerados, 4 a 5 regras RN ligadas, ~12 mil tokens por rodada, custo de centavos de real. Qualidade do Nova Lite é modesta (mapa de dependências raso, texto às vezes repetido); a escolha do modelo é do Tech Lead na configuração do agente.
- **Amazon Ergo 1.0 (2026-12-16).** Modelo `amazon.ergo-1.0`, que só aceita invocação por perfil de inferência: use `us.amazon.ergo-1.0` (ou `global.`) como `model_id`. Ele raciocina antes de responder e esse raciocínio conta em `outputTokens`: no `locadora`, 16 mil tokens de saída não bastaram e 32 mil (`max_tokens`) sim (duas chamadas, ~43 mil tokens, ~R$ 0,35 com preço provisório). Ele faz cache automático do prompt e informa a entrada em `cacheWriteInputTokens`/`cacheReadInputTokens`; a plataforma soma esses campos na entrada (sem isso o custo e o teto ficavam subcontados). Qualidade bem acima do Nova Lite: regras RN rastreáveis, separação entre confirmado e suposição, divergências do legado apontadas. O preço oficial por 1000 tokens ainda precisa ser conferido e gravado em Parâmetros.

## Descoberta · história 4.2 (2026-12-16)

- **Entradas do mapa.** O Tech Lead informa consumidores (nome e nota) e o período da captura (`PUT /api/projects/{id}/inputs`) e envia o CSV do SQL Profiler (`POST /api/projects/{id}/evidence`). Só o Tech Lead altera; os três papéis veem.
- **Evidência (AD-12).** O módulo `evidence` lê o CSV em fluxo de um arquivo temporário, aceita UTF-8 (com ou sem BOM) e UTF-16 e os separadores `,` `;` e tab, recusa o que não tem as 6 colunas, passa de `MODERNIZA_EVIDENCE_MAX_MB` (20) ou tem contagem inválida, e descarta o arquivo. Só fica o resumo mascarado (`EVIDENCIAS.md`, versão e hash, não editável), com até `MODERNIZA_EVIDENCE_MAX_CONSUMERS` (200) consumidores.
- **Máscara.** Em qualquer coluna: e-mail, CNPJ, CPF e telefone viram marcadores. No comando: textos entre aspas (inclusive o que ficou aberto no corte de 500 caracteres), hexadecimais e números viram `?`. Aplicação, host, login e banco que não casam com padrão pessoal ficam legíveis. Comandos iguais depois da máscara se somam.
- **Marca em código (INV-13).** Confirmado: informado pelo Tech Lead, ou presente na evidência e no código (nome da aplicação, sem diferenciar caixa, em algum arquivo lido). Suposição: os demais. A plataforma entrega a tabela ao modelo, que a copia.
- **Medida do OKR-4.** Por rodada: `consumers_total` (informados) e `consumers_in_map` (quantos o modelo citou, contado antes do complemento). O que o modelo omite entra em "Consumidores acrescentados pela plataforma", como o INV-32 faz com o .NET 10.
- **Quando vale.** A evidência e os consumidores entram na próxima rodada. Depois de "Descoberta pronta", o Tech Lead aplica pela rejeição com comentário; rodar de novo sem rejeitar é do E02.
- **Limite conhecido.** A busca do nome da aplicação no código é por texto; um nome curto e comum (3 letras) pode marcar "no código" por acaso.
