#!/bin/sh
# Executado somente no contêiner do piloto, com banco recém-inicializado.
set -eu
export LANG=C.UTF-8
ulimit -f 256
run_case() {
    printf '%b\n' "$1" | timeout 15 dotnet Locadora.dll > /tmp/result.txt
    grep -Fq 'Sistema Finalizando' /tmp/result.txt
}
expect_text() {
    if ! grep -Fq "$1" /tmp/result.txt; then
        echo "Falhou. Saída esperada: $1" >&2
        exit 1
    fi
}
run_case '4\n6'
expect_text 'O Poderoso Chef'
echo '01 OK - listagem do registro inicial'

run_case '1\nFilme Piloto\nDiretor Piloto\nDrama\n1894\n1896\nLivre\n0\n90\n6'
expect_text 'ano de lançamento do filme digitado'
expect_text 'maior que 0'
expect_text 'Filme inserido com sucesso'
echo '02 OK - cadastro corrige ano e duração inválidos'

run_case '5\n2\nFilme Piloto\n6'
expect_text 'Diretor Piloto'
run_case '5\n2\nPiloto\n6'
expect_text 'Nenhum filme encontrado com esse filtro'
echo '03 OK - pesquisa exata e parcial'

run_case '2\n2\n1\nCancelado\n2\n6'
expect_text 'Operação negada'
run_case '5\n1\n2\n6'
expect_text 'Filme Piloto'
echo '04 OK - edição cancelada preserva o título'

run_case '2\n2\n1\nNovo Titulo\n1\n6'
expect_text 'Campo atualizado com sucesso'
run_case '5\n2\nNovo Titulo\n6'
expect_text 'Diretor Piloto'
echo '05 OK - edição confirmada persiste'

run_case '2\n2\n6\n0\n1\n6'
expect_text 'Campo atualizado com sucesso'
run_case '5\n7\n0\n6'
expect_text 'Novo Titulo'
echo '06 OK - divergência reproduzida, a edição aceita duração zero'

run_case '3\n2\n2\n6'
expect_text 'Operação negada'
run_case '5\n1\n2\n6'
expect_text 'Novo Titulo'
echo '07 OK - exclusão cancelada preserva o registro'

run_case '3\n2\n1\n6'
expect_text 'Filme deletado com sucesso'
run_case '5\n1\n2\n6'
expect_text 'Nenhum filme encontrado com esse filtro'
echo '08 OK - exclusão confirmada remove o registro'

run_case '1\nAno Limite\nDiretor\nDrama\n1895\nLivre\n90\n6'
expect_text 'chk_ano_lancamento'
echo '09 OK - divergência reproduzida, C# aceita 1895 e o MySQL recusa'
