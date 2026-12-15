# Moderniza.AI | Diagnóstico AWS e validação do E01

15 de dezembro de 2026 · Região US East (Ohio), `us-east-2` · Instalação de teste local.

## Resultado

A configuração do agente de Descoberta passou no teste de conexão pelo navegador. O teste usou a API Converse, sem execução de ferramentas do agente. As configurações e os usuários do ensaio ficaram em SQLite temporário. Não foram aplicados ao PostgreSQL do projeto.

| Consulta | Resultado observado |
|---|---|
| STS GetCallerIdentity | Identidade confirmada pela CLI e pelo SDK. Conta conferida antes das chamadas ao Bedrock. |
| ListFoundationModels | 75 modelos ativos com saída de texto. O catálogo inclui modelos sem invocação direta. |
| ListInferenceProfiles | 104 perfis listados pela API do Moderniza.AI. |
| AgentCore ListHarnesses e ListGateways | 0 Harnesses e 0 Gateways na região consultada. |
| Step Functions ListStateMachines | 0 máquinas de estado nessa região. |
| AWS Budgets DescribeBudgets | Nenhum orçamento retornado para a conta. Não permite concluir que o gasto da conta é zero ou que não existem outros limites. |
| Service Quotas | Consulta do Bedrock disponível. Para Nova Lite, a cota diária retornada foi 564.480.001 tokens. O filtro de cotas com “arness” em AgentCore não retornou itens. Não foi confirmado um limite específico do Harness. |

As consultas comprovam acesso de leitura às operações listadas. A capacidade de criar ou invocar um Harness e executar uma máquina de estados não foi testada. Nenhum recurso AWS foi provisionado.

## Única inferência real

| Campo | Resultado |
|---|---|
| Modelo | `amazon.nova-lite-v1:0`, sob demanda |
| Entrada enviada | Responda apenas OK |
| Transporte | HTTP 200 |
| Tempo da chamada medido no backend | 1.610 ms |
| Uso informado | 4 tokens de entrada, 16 de saída |
| Comportamento | A resposta começou com “OK” e continuou até o limite da saída. A tarefa avaliou conectividade, sem medir a qualidade da Descoberta. |

Como referência ilustrativa, com os valores do [exemplo de Ohio publicado pela AWS](https://aws.amazon.com/blogs/machine-learning/effective-cost-optimization-strategies-for-amazon-bedrock/), a inferência equivaleria a (4 × US$ 0,00006 + 16 × US$ 0,00024) / 1.000 = **US$ 0,00000408**. O valor faturado não foi consultado. Os preços e limites do ensaio não foram definidos como configuração corporativa.

## Verificações locais

- Alembic aplicou as revisões até 0002 e a verificação do esquema não encontrou operações pendentes em SQLite.
- 23 testes Python e 9 testes do frontend passaram. TypeScript e build de produção do Next.js concluídos.
- No navegador, o Tech Lead salvou os quatro agentes, restaurou prompts, carregou o catálogo, testou o agente salvo e revisou a alteração do piso de cobertura de 95% para 96%. O Gestor acessou a seção de metas e recebeu o novo valor. A suíte automatizada verificou as restrições do Arquiteto.
- [Tela com resposta do Bedrock](evidencias/bedrock-descoberta.png) e [metas e histórico em tela de celular](evidencias/metas-celular.png). Os dados de preço e o limite do exemplo são fictícios.
- Docker Desktop estava parado. O ensaio executou a API local e o servidor de produção standalone do Next.js. Não foram testados PostgreSQL, Redis ou Celery nesse ensaio.

## Preparação da comparação com o Harness

A próxima comparação precisa de um legado de referência. Não foi localizado um projeto C# com arquivo `.csproj` nesta pasta. Selecionar uma API .NET Framework com consumidor conhecido de SQL Server e um consumidor adicional identificado somente por evidência de uso. Congelar a revisão, os resumos mascarados dos logs, o gabarito humano, os limites, as ferramentas de leitura e o modelo comum aos dois caminhos.

Comparar a Descoberta com ciclo próprio via Converse e a execução pelo Harness. Registrar cobertura das dependências conhecidas, afirmações sem evidência, custo total por mapa aceito, tempo de revisão e esforço de integração. Exigir os mesmos controles e aprovações em ambas as alternativas. O teste de conexão não basta para selecionar o modelo da prova de conceito.

Antes de provisionar o piloto, definir o teto de gasto e confirmar o acesso ao modelo e às operações de Harness. A decisão de usar Step Functions é independente dessa comparação.
