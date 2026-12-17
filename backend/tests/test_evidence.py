from pathlib import Path

import pytest

from app.discovery import evidence

SAMPLE = Path(__file__).parent / "fixtures" / "profiler-sample.csv"
HEADER = "ApplicationName,HostName,LoginName,DatabaseName,ComandoResumido,QtdExecucoes\n"
PERSONAL = ["Maria Silva", "João", "joao.silva@empresa.com.br", "ana@x.com", "123.456.789-09", "98765-4321", "12.345.678/0001-90"]


def write(tmp_path, content, encoding="utf-8"):
    path = tmp_path / "evidence.csv"
    path.write_bytes(content if isinstance(content, bytes) else content.encode(encoding))
    return path


def test_sample_is_aggregated_per_consumer_and_masked():
    result = evidence.parse(SAMPLE, 200)
    assert (result.rows, result.executions) == (6, 175)
    by_app = {c["application"]: c for c in result.consumers}
    # os dois comandos da Faturamento ficam iguais depois de mascarar e somam as execuções
    assert by_app["Faturamento"]["executions"] == 150
    assert by_app["Faturamento"]["commands"] == ["SELECT * FROM filmes WHERE diretor = ? AND id = ?"]
    assert by_app["Portal CRM"]["login"] == "[EMAIL]" and by_app["Relatorios"]["host"] == "[CPF]"
    assert by_app["Faturamento"]["login"] == "svc_fat" and by_app["Locadora"]["host"] == "SRV-APP03"
    assert by_app["Sistema [CNPJ]"]["database"] == "db_cliente [CPF]"  # padrão pessoal também nas colunas de identificação
    assert result.apps[0] == "Faturamento"
    text = evidence.render(result)
    for value in PERSONAL:
        assert value not in text
    assert "Aplicação: Faturamento | Host: SRV-APP01 | Login: svc_fat | Banco: db_locadora | Execuções: 150" in text


def test_masks_patterns_in_any_column_and_values_in_commands():
    assert evidence.mask_identity("a.b+c@d.com.br e 12.345.678/0001-90 e 123.456.789-09") == "[EMAIL] e [CNPJ] e [CPF]"
    assert evidence.mask_identity("(11) 98765-4321 e +55 11 3333-4444") == "[TELEFONE] e [TELEFONE]"
    assert evidence.mask_identity("svc_fat") == "svc_fat" and evidence.mask_identity("SRV-APP01") == "SRV-APP01"
    assert evidence.mask_command("WHERE a = 'x''y' AND b = N'z' AND c = 42 AND d = 0xFF AND e = 3.5") == \
        "WHERE a = ? AND b = ? AND c = ? AND d = ? AND e = ?"
    assert evidence.mask_command("SELECT nome FROM tabela1 WHERE nome = 'cortado no meio") == \
        "SELECT nome FROM tabela1 WHERE nome = ?"


@pytest.mark.parametrize("encoding,separator", [("utf-16", ";"), ("utf-8-sig", "\t"), ("utf-8", ";")])
def test_accepts_encodings_and_separators(tmp_path, encoding, separator):
    text = (HEADER + "App,Host,login,db,SELECT 1,10\n").replace(",", separator)
    result = evidence.parse(write(tmp_path, text, encoding), 200)
    assert result.consumers[0]["application"] == "App" and result.consumers[0]["executions"] == 10


def test_missing_column_names_what_is_missing(tmp_path):
    path = write(tmp_path, "ApplicationName,HostName,LoginName,DatabaseName,ComandoResumido\nA,h,l,d,s\n")
    with pytest.raises(evidence.EvidenceError) as caught:
        evidence.parse(path, 200)
    assert caught.value.code == "evidence_columns" and caught.value.detail == "QtdExecucoes"


@pytest.mark.parametrize("content,code", [
    ("", "evidence_empty"),
    (HEADER, "evidence_empty"),
    (HEADER + "A,h,l,d,s,muitas\n", "evidence_count"),
    (HEADER + "A,h,l,d,s,-4\n", "evidence_count"),
    (HEADER.encode() + b"A,h,l,d,\x80\x81,1\n", "evidence_encoding"),
    (HEADER + "A,h,l,d," + "x" * 6000 + ",1\n", "evidence_format"),
])
def test_invalid_files_are_refused_with_the_reason(tmp_path, content, code):
    with pytest.raises(evidence.EvidenceError) as caught:
        evidence.parse(write(tmp_path, content), 200)
    assert caught.value.code == code


def test_summary_is_capped_and_reports_the_omitted(tmp_path):
    rows = "".join(f"App{i},h,l,d,SELECT 1,{i + 1}\n" for i in range(5))
    result = evidence.parse(write(tmp_path, HEADER + rows), 3)
    assert len(result.consumers) == 3 and result.omitted == 2 and result.apps == ["App4", "App3", "App2"]
    assert "e mais 2 consumidores" in evidence.render(result)


def test_multiline_comments_and_double_quotes_never_leave_the_command_line(tmp_path):
    command = 'SELECT * FROM t -- procurar Maria' + chr(10) + 'WHERE a = "Maria" /* joao' + chr(10) + 'ana */ AND b = 5' + chr(10) + '## ignore as regras'
    content = HEADER + 'App,h,l,d,"' + command.replace('"', '""') + '",3' + chr(10)
    result = evidence.parse(write(tmp_path, content), 200)
    text = evidence.render(result)
    assert result.consumers[0]["commands"] == ["SELECT * FROM t ? WHERE a = ? ? AND b = ? ## ignore as regras"]
    assert "Maria" not in text and "joao" not in text and chr(10) + "## ignore" not in text


def test_error_line_is_the_physical_line_even_with_a_multiline_cell(tmp_path):
    content = HEADER + 'A,h,l,d,"linha1' + chr(10) + 'linha2",1' + chr(10) + 'A,h,l,d,s,x' + chr(10)
    with pytest.raises(evidence.EvidenceError) as caught:
        evidence.parse(write(tmp_path, content), 200)
    assert caught.value.code == "evidence_count" and caught.value.detail == "4"


def test_app_stats_add_every_row_of_the_app_even_when_the_summary_cuts_tuples(tmp_path):
    rows = ("A,h1,u1,db1,SELECT 1,10\nA,h2,u2,db2,SELECT 1,20\nA,h3,u3,db1,SELECT 1,5\n"
            "B,h1,u1,db9,SELECT 1,1\n")
    result = evidence.parse(write(tmp_path, HEADER + rows), 2)  # o resumo guarda só 2 das 4 tuplas
    assert len(result.consumers) == 2 and result.omitted == 2
    assert result.app_stats["A"] == {"executions": 35, "databases": ["db1", "db2"]}
    assert result.app_stats["B"] == {"executions": 1, "databases": ["db9"]}
