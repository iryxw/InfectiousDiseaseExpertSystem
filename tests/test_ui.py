"""Read-only UI projections use the existing knowledge and escaped templates."""
import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    return create_app({"TESTING": True, "DATABASE": tmp_path / "ui.sqlite3"}).test_client()


def test_reference_projection(client):
    response = client.get('/api/reference')
    assert response.status_code == 200
    data = response.json
    assert len(data['diseases']) == data['statistics']['diseases'] == 15
    assert data['statistics']['symptoms'] == len(client.get('/api/symptoms').json['items'])
    flu = next(d for d in data['diseases'] if d['id'] == 'influenza')
    assert 'cough' in flu['characteristics']['symptoms']
    assert 'influenza_naat' in flu['characteristics']['tests']
    assert 'influenza_antivirals' in flu['treatments']
    assert flu['sources']
    restrictions = {r['id'] for r in data['restrictions']}
    assert all(r in restrictions for t in data['treatments'] for r in t['restrictions'])
    sources = {s['id'] for s in data['sources']}
    assert all(s in sources for d in data['diseases'] for s in d['sources'])
    assert all(t['sources'] for t in data['treatments'])


def test_knowledge_fixed_files(client):
    data = client.get('/api/knowledge').json
    assert {f['name'] for f in data['files']} == {'facts.pl','rules.pl','frames.pl','inference.pl','inference_context.pl'}
    assert all(f['content'] for f in data['files'])
    assert client.post('/api/knowledge', json={}).status_code == 405


def test_ui_routes_and_query_are_not_interpolated(client):
    for path in ('patients','diagnosis','history','diseases','knowledge'):
        response = client.get('/'+path+'?id=<script>alert(1)</script>')
        html = response.get_data(as_text=True)
        assert response.status_code == 200
        assert '<script>alert(1)</script>' not in html
        assert 'aria-busy="true"' in html
        assert 'role="alert"' in html
        assert 'Не для клинического применения' in html
