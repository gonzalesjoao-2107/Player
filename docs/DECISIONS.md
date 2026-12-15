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
