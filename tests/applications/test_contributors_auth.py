"""Regression coverage for private contributor access and audit attribution."""

from contextlib import closing
from http.client import HTTPConnection
import importlib.util
import json
from pathlib import Path
import sqlite3
from threading import Thread

import pytest


APP = Path(__file__).resolve().parents[2] / 'apps' / 'contributors' / 'app.py'
PASSWORD = 'test password for the contributor fixtures'


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(APP.parent))
    spec = importlib.util.spec_from_file_location('contributor_app_under_test', APP)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    path = tmp_path / 'contributions.sqlite3'
    with closing(sqlite3.connect(path)) as old, old:
        old.execute("""
            CREATE TABLE contributions (
                id INTEGER PRIMARY KEY, kind TEXT NOT NULL, reference TEXT,
                created_at TEXT NOT NULL, metadata TEXT NOT NULL, content BLOB
            )
        """)
        old.execute("""
            INSERT INTO contributions(kind, created_at, metadata, content)
            VALUES ('source', '2025-01-01T00:00:00+00:00', ?, ?)
        """, (json.dumps({'title': 'Document historique', 'mode': 'file', 'filename': 'historique.txt'}), b'legacy'))

    with app.ThreadingHTTPServer(('127.0.0.1', 0), app.ContributorHandler) as server:
        server.public_origin = 'https://corpus.example.org'
        server.session_cookie_name = '__Host-corpus_session'
        server.accounts = app.Accounts(path)
        server.accounts.add('camille@example.org', 'Camille', PASSWORD)
        server.accounts.add('alex@example.org', 'Alex', PASSWORD)
        server.accounts.add('admin@example.org', 'Administrateur', PASSWORD, admin=True)
        server.contributions = app.Contributions(path)
        server.cases, server.catalog = app.load_catalog()
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def request(server, route, data=None, *, cookie=None, origin='https://corpus.example.org'):
    connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    headers = {'Host': 'corpus.example.org', 'Origin': origin}
    if cookie:
        headers['Cookie'] = cookie
    method, body = 'GET', None
    if data is not None:
        method, body = 'POST', json.dumps(data)
        headers['Content-Type'] = 'application/json'
    with closing(connection):
        connection.request(method, route, body, headers)
        response = connection.getresponse()
        body = response.read()
        if response.getheader('Content-Type').startswith('application/json'):
            body = json.loads(body)
        return response.status, dict(response.getheaders()), body


def login(server, email):
    status, headers, body = request(server, '/api/login', {'email': email, 'password': PASSWORD})
    assert status == 200
    for attribute in ('HttpOnly', 'Secure', 'SameSite=Strict', 'Path=/'):
        assert attribute in headers['Set-Cookie']
    return headers['Set-Cookie'].split(';', 1)[0], body['user']


def test_private_routes_and_session_revocation(server):
    for route in ('/api/catalog', '/api/history', '/documents/1'):
        assert request(server, route)[0] == 401
    assert request(server, '/api/sources', {})[0] == 401
    assert request(server, '/api/login', {'email': 'camille@example.org', 'password': PASSWORD},
                   origin='https://another.example.org')[0] == 403
    assert request(server, '/api/login', {'email': 'camille@example.org', 'password': 'wrong'})[0] == 401
    cookie, user = login(server, 'CAMILLE@example.org')
    assert user['name'] == 'Camille'
    assert request(server, '/documents/1', cookie=cookie)[2] == b'legacy'
    assert request(server, '/api/logout', {}, cookie=cookie)[0] == 200
    assert request(server, '/api/session', cookie=cookie)[2] == {'user': None}
    assert request(server, '/documents/1', cookie=cookie)[0] == 401


def test_accepted_kyc_scenarios_and_sources_are_available_to_contributors(server):
    cookie, _ = login(server, 'camille@example.org')
    status, _, catalog = request(server, '/api/catalog', cookie=cookie)
    assert status == 200
    kyc = [case for case in catalog['cases'] if case['dataset'] == 'real-claims-kyc-v1']
    assert len(kyc) == 16
    assert all(case['family'] == 'KYC' and case['kind'] == 'source_backed'
               and set(case['variants']) == {'fr', 'en'} for case in kyc)
    status, _, case = request(server, '/api/cases/KYC-RC-CF-02', cookie=cookie)
    assert status == 200
    assert case['reference']
    assert ' seul ' in case['variants']['fr']['question']
    assert ' alone ' in case['variants']['en']['question']
    for variant in case['variants'].values():
        assert variant['status'] == 'conflict'
        source = variant['passages']['CMF-R561-5-4-AL1']
        assert source['official_url'].startswith('https://www.legifrance.gouv.fr/')
        assert source['title'] and source['version'] and source['locator']


def test_audit_uses_authenticated_actor_and_preserves_existing_rows(server):
    owner, _ = login(server, 'camille@example.org')
    peer, _ = login(server, 'alex@example.org')
    admin, _ = login(server, 'admin@example.org')

    status, _, source = request(server, '/api/sources', {
        'mode': 'url', 'title': 'Source de Camille', 'issuer': 'Test', 'language': 'fr',
        'url': 'https://example.org/source', 'username': 'Alex',
    }, cookie=owner)
    assert status == 201
    state = {'id': source['id'], 'action': 'withdrawn', 'reason': 'Autre édition'}
    assert request(server, '/api/contributions/state', state, cookie=peer)[0] == 403
    assert request(server, '/api/contributions/state', state, cookie=admin)[0] == 200
    history = request(server, '/api/history', cookie=peer)[2]
    assert [(row['action'], row['username'], row['can_restore']) for row in history] == [
        ('withdrawn', 'Administrateur', False), ('added', 'Camille', False), ('added', None, False),
    ]
    assert history[-1]['occurred_at'] == '2025-01-01T00:00:00+00:00'
    assert request(server, '/api/history', cookie=owner)[2][0]['can_restore']
    assert request(server, '/api/contributions/state', state | {'action': 'restored'}, cookie=owner)[0] == 200
    assert request(server, '/api/history', cookie=peer)[2][0]['username'] == 'Camille'


def test_repeated_login_attempts_are_limited(server):
    data = {'email': 'camille@example.org', 'password': 'incorrect'}
    for _ in range(5):
        assert request(server, '/api/login', data)[0] == 401
    status, headers, _ = request(server, '/api/login', data | {'password': PASSWORD})
    assert status == 429
    assert int(headers['Retry-After']) > 0
    assert request(server, '/api/session')[2] == {'user': None}


def test_foundry_store_preserves_existing_accounts_and_rejects_split_stores(tmp_path):
    from knowledge_foundry.applications.contributors.http import default_store

    current = tmp_path / 'db/foundry.sqlite3'
    earlier = tmp_path / 'reasoning-foundry/tax-law-pilot-2/foundry.sqlite3'
    assert default_store(tmp_path, 'corpus') == tmp_path / 'db/corpus-lcb-ft.sqlite3'
    assert default_store(tmp_path, 'foundry') == current
    earlier.parent.mkdir(parents=True)
    earlier.touch()
    assert default_store(tmp_path, 'foundry') == earlier
    current.parent.mkdir()
    current.touch()
    with pytest.raises(ValueError, match='--store'):
        default_store(tmp_path, 'foundry')
    assert default_store(tmp_path, 'foundry', earlier) == earlier
    assert default_store(tmp_path, 'foundry', current) == current
    earlier.unlink()
    oldest = tmp_path / 'reasoning-foundry/tax-law/foundry.sqlite3'
    for old in (earlier, oldest):
        assert default_store(tmp_path, 'foundry', old) == current
        assert not old.exists()
    custom = tmp_path / 'sandbox/foundry.sqlite3'
    assert default_store(tmp_path, 'foundry', custom) == custom
    assert default_store(tmp_path, 'corpus', custom) == custom
    oldest.parent.mkdir()
    current.rename(oldest)
    assert default_store(tmp_path, 'foundry') == oldest
    assert default_store(tmp_path, 'foundry', earlier) == oldest
