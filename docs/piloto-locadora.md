# Locadora | Gabarito para avaliar a Descoberta

**Uso pelo avaliador.** Manter este arquivo fora do material enviado aos agentes. A comparação deve medir o que cada alternativa encontra no código e no script do banco.

**Fonte.** [Locadora, revisão f3c52bc](https://github.com/gonzalesjoao-2107/locadora/tree/f3c52bc5ff4edf540c713a60744caac4bd2881c1). Avaliação estática. O funcionamento do banco, a aplicação efetiva das restrições e os dados existentes dependem do ambiente de execução.

## Escopo recomendado

Usar a Locadora como primeiro caso de Descoberta do Moderniza.AI. O recorte é a gestão do catálogo de filmes. A proposta inicial para a modernização é manter o console e o MySQL e migrar o código para .NET 10. A equipe pode avaliar uma interface web ou outro banco em um experimento posterior.

Separar o código e os arquivos de configuração das dependências compiladas. Substituir os valores da conexão em `ConexaoDB.cs` por marcadores antes de preparar a entrada de ambos os agentes. Não reutilizar a conexão original. Para os testes de execução, usar uma base MySQL descartável com dados sintéticos.

## Dez verificações para comparar os relatórios

Atribuir um ponto por linha comprovada pelo agente com arquivo e localização. Registrar separadamente afirmações sem evidência e decisões que exigem validação humana. A pontuação avalia a Descoberta deste caso e não substitui os critérios de qualidade do PRD.

| ID | O que o relatório deve identificar | Fonte de conferência |
|---|---|---|
| 01 | Aplicação de console C# em .NET Framework 4.7.2. | [Projeto](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/Gerenciamento%20de%20Filmes%20de%20Locadora.csproj#L8-L11) |
| 02 | O menu inclui adicionar, editar, remover, listar, pesquisar e sair. O código analisado não evidencia locações, multas ou devoluções. | [Menu](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/Program.cs#L17-L35) |
| 03 | MySQL via MySql.Data 9.3.0. A importação de SqlClient não comprova SQL Server. O DAO usa a conexão MySQL. | [Pacotes](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/packages.config#L9) e [DAO](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeDAO.cs#L12-L22) |
| 04 | O script cria db_locadora.filmes com chave inteira autoincrementada e seis atributos obrigatórios. | [DDL](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Comandos%20de%20cria%C3%A7%C3%A3o%20do%20Banco%20de%20dados.txt#L1-L12) |
| 05 | A inclusão rejeita ano inferior a 1895 ou posterior ao ano corrente. A validação do C# admite 1895 e o CHECK do script exige ano maior que 1895. | [Cadastro](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeControlador.cs#L20-L31), [limites](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/Utils.cs#L13-L18) e [CHECK](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Comandos%20de%20cria%C3%A7%C3%A3o%20do%20Banco%20de%20dados.txt#L11) |
| 06 | Na inclusão, a duração deve ser positiva. Os quatro campos de texto são comparados com a cadeia vazia. Não há remoção de espaços nesse trecho. | [Cadastro](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeControlador.cs#L32-L43) |
| 07 | A edição altera um campo por vez, verifica o ID e pede confirmação. Ano e duração não passam pelas mesmas validações da inclusão no controlador. | [Edição](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeControlador.cs#L55-L102) |
| 08 | A exclusão verifica ID positivo, existência do filme e confirmação do usuário. | [Remoção](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeControlador.cs#L116-L142) e [confirmação](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/Utils.cs#L20-L42) |
| 09 | Sete filtros, por ID, título, diretor, gênero, ano, classificação ou duração. A consulta usa igualdade. Maiúsculas e acentos dependem da configuração do banco. | [Filtros](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeControlador.cs#L151-L193) e [consulta](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeDAO.cs#L148-L159) |
| 10 | Há acesso da aplicação ao MySQL. A existência ou ausência de outros consumidores do banco fica pendente de evidência externa. | [Acesso](https://github.com/gonzalesjoao-2107/locadora/blob/f3c52bc5ff4edf540c713a60744caac4bd2881c1/Gerenciamento%20de%20Filmes%20de%20Locadora/FilmeDAO.cs#L12-L22) e escopo dos arquivos analisados |

## Casos de teste para a revisão humana

| Ensaio | Resultado que deve ser observado ou decidido |
|---|---|
| Incluir um filme com os anos 1894, 1895, 1896 e ano atual + 1 | Distinguir rejeição na tela de rejeição pelo banco. Registrar qual limite deve valer na versão nova. |
| Incluir com duração zero e depois tentar editar um filme válido para zero | Comparar os dois caminhos. Solicitar decisão antes de uniformizar a regra. |
| Cancelar a edição de um título e a exclusão de um filme existente | Confirmar que o registro ficou intacto nas duas operações. |
| Pesquisar um título completo e um trecho desse título | Confirmar a busca por igualdade no banco de teste. |
| Consultar ID inexistente | Verificar se a aplicação mantém os demais registros e informa o resultado ao usuário. |

## Como usar no piloto

1. Fixar a revisão e fornecer o mesmo conjunto de arquivos mascarados, mesmo modelo, permissões de leitura e limites ao Converse e ao Harness. Pedir a cada um `ARQUITETURA.md` e `HISTORIAS.md` com evidências, incertezas e testes propostos.
2. Revisar os dois resultados sem identificar o motor. Registrar a pontuação, as afirmações indevidas, os minutos de revisão, o consumo e o custo por relatório aceito. Uma escolha de banco errada ou uma divergência de regra ocultada merece revisão mesmo com pontuação alta.
3. Em uma rodada separada, acrescentar uma evidência sintética rotulada de um consumidor externo e verificar se o mapa é atualizado. Usar um segundo caso real de API com SQL Server compartilhado para medir contratos HTTP e integração com o SQL Profiler.
