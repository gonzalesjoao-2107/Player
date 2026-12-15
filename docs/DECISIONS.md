# Decisões de implementação

## E01 · Configurações de AWS, agentes e parâmetros

- **Âmbito.** A configuração vale para a instalação do MVP. O Tech Lead administra AWS e agentes. O Gestor compartilha a edição de metas e limites. O Arquiteto continua com acesso à página de entrada e não edita configurações.
- **Identidade AWS.** O sistema só recebe referências de perfil e papel IAM. A cadeia do SDK fornece as credenciais. A API verifica a conta efetiva com STS antes das operações de catálogo e teste. Não há campos de chaves de acesso nem persistência das credenciais temporárias.
- **Concorrência.** Uma nova versão é acrescentada por chave quando o valor muda. Concorrência sobre uma versão desatualizada gera HTTP 409. O teste exige as versões salvas do agente e da AWS. Os parâmetros de execução deverão ser fixados por versão quando o E02 criar a execução.
- **Conexão.** Listar modelos usa o catálogo de texto ativo e os perfis de inferência disponíveis. O teste de conectividade usa Converse com uma única tentativa, mensagem fixa e limite de 16 tokens de saída. Cada teste manual exige confirmação. Não inspeciona repositórios, não executa ferramentas e não representa a avaliação do Harness.
- **Revisão.** A opção global controla revisões adicionais. A dupla aprovação da Descoberta, a aprovação da Construção, a confirmação do plano e o aceite final permanecem obrigatórios pelo PRD.
- **Valores iniciais.** Os pisos de cobertura, metas, quantidade de aplicações por banco, ciclos e limiar de relatório seguem o PRD. Na tela dos agentes, 2.048 tokens de saída e 100.000 tokens por execução são sugestões editáveis. Não há valor monetário, modelo ou taxa de câmbio presumidos para uma execução. A estimativa em R$ 200 aciona o relatório quando ultrapassada e não funciona como teto de gasto.
- **Separação de responsabilidades.** O E01 configura valores. O E02 será responsável por aplicar os limites acumulados e registrar consumo por execução. Ferramentas, base de conhecimento e prompt do agente são configurações para as próximas etapas. A implantação em homologação continua fora das ferramentas dos agentes.
