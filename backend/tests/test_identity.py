import pytest

from app.identity.seed import seed_users


def login(client, user, pw):
    return client.post("/api/auth/login", json={"username": user, "password": pw})


@pytest.mark.parametrize("user,pw,role", [("ana", "s1", "tech_lead"), ("beto", "s2", "architect"), ("caio", "s3", "manager")])
def test_login_valido_mostra_papel(client, user, pw, role):  # E01-REQ-01
    r = login(client, user, pw)
    assert r.status_code == 200
    assert r.json()["role"] == role
    assert client.get("/api/auth/me").json()["role"] == role
    assert "httponly" in r.headers["set-cookie"].lower()


def test_credencial_invalida_resposta_igual(client):  # E01-REQ-02
    a = login(client, "ana", "errada")
    b = login(client, "ninguem", "s1")
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()
    assert client.get("/api/auth/me").status_code == 401


def test_papel_insuficiente_403(client):  # E01-REQ-03
    login(client, "beto", "s2")
    assert client.get("/api/admin/ping").status_code == 403


@pytest.mark.parametrize("user,pw", [("ana", "s1"), ("caio", "s3")])
def test_tech_lead_e_gestor_acessam(client, user, pw):
    login(client, user, pw)
    assert client.get("/api/admin/ping").status_code == 200


def test_sem_sessao_401(client):  # INV-16
    assert client.get("/api/admin/ping").status_code == 401


def test_sessao_expirada_401(client):  # INV-16
    from sqlalchemy import update
    from datetime import timedelta
    from app.db import engine
    from app.identity.models import SessionRow, utcnow
    from sqlalchemy.orm import Session

    login(client, "ana", "s1")
    with Session(engine) as db:
        db.execute(update(SessionRow).values(expires_at=utcnow() - timedelta(minutes=1)))
        db.commit()
    assert client.get("/api/admin/ping").status_code == 401


def test_aviso_backup_so_no_primeiro_login(client):  # E01-REQ-07
    r = login(client, "ana", "s1")
    assert r.json()["backup_notice_pending"] is True
    csrf = r.json()["csrf_token"]
    assert client.post("/api/auth/backup-notice/ack", headers={"x-csrf-token": csrf}).status_code == 204
    client.post("/api/auth/logout", headers={"x-csrf-token": csrf})
    assert login(client, "ana", "s1").json()["backup_notice_pending"] is False


def test_aviso_reaparece_se_aceite_nao_gravado(client):  # E01-REQ-07 (erro)
    login(client, "ana", "s1")
    client.cookies.clear()
    assert login(client, "ana", "s1").json()["backup_notice_pending"] is True


def test_csrf_exigido_em_rota_que_muda_estado(client):
    login(client, "ana", "s1")
    assert client.post("/api/auth/backup-notice/ack").status_code == 403


def test_logout_encerra_sessao(client):
    csrf = login(client, "ana", "s1").json()["csrf_token"]
    assert client.post("/api/auth/logout", headers={"x-csrf-token": csrf}).status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_seed_idempotente_e_valida(client):
    from sqlalchemy.orm import Session
    from app.db import engine
    with Session(engine) as db:
        assert seed_users(db, "ana:tech_lead:outra") == 0
        with pytest.raises(ValueError):
            seed_users(db, "x:inexistente:y")
    assert login(client, "ana", "s1").status_code == 200


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
