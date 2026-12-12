"""NetworkX and API invariants against the real, existing Prolog knowledge."""
from copy import deepcopy

import networkx as nx
import pytest

from app import create_app
from models.diagnosis import InputValidationError
from services.prolog import PrologExecutionError
from services.records import RecordNotFound
from services.semantic_network import NODE_TYPES, RELATIONS


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": tmp_path / "network.sqlite3"})


@pytest.fixture
def service(app):
    return app.extensions['semantic_network_service']


def test_graph_entities_are_exact_prolog_projection(service):
    raw = service.prolog.request('semantic_network')
    graph = service.build_graph()
    assert isinstance(graph, nx.MultiDiGraph)
    assert graph.number_of_nodes() == len(raw['nodes']) == 114
    assert graph.number_of_edges() == len(raw['edges']) == 194
    assert len(set(graph)) == 114
    ids = [e['id'] for e in service.get_edges(graph)]
    assert len(set(ids)) == len(ids)
    assert all(s in graph and t in graph for s, t in graph.edges())
    for row in raw['nodes']:
        value = graph.nodes[row['type']+':'+row['local_id']]
        assert value['label'] == row['label'] and value['attributes'] == row['attributes']
    for row in raw['edges']:
        matching = [e for e in service.get_edges(graph) if e['source'] == row['source_type']+':'+row['source_id']
                    and e['target'] == row['target_type']+':'+row['target_id'] and e['relation'] == row['relation']
                    and e['attributes'] == row['attributes']]
        assert matching
        assert any(e['sources'] == row['sources'] and e['predicate'] == row['predicate'] for e in matching)


def test_ids_and_statistics_are_reproducible(service):
    first, second = service.build_graph(), service.build_graph()
    assert service.get_nodes(first) == service.get_nodes(second)
    assert service.get_edges(first) == service.get_edges(second)
    stats = service.statistics(first)
    assert stats['node_types']['patient'] == 0
    assert set(stats['node_types']) == set(NODE_TYPES)
    assert stats['components'] == nx.number_weakly_connected_components(first)


def test_no_fabricated_treatment_or_contraindication_relations(service):
    graph = service.build_graph()
    assert graph.has_edge('treatment:amoxicillin_reference','contraindication:amoxicillin_mono_warning')
    assert not graph.has_edge('disease:influenza','treatment:amoxicillin_reference')
    assert not graph.has_edge('disease:influenza','contraindication:amoxicillin_mono_warning')
    assert not graph.has_edge('disease:covid19','chronic_condition:asthma')
    for edge in service.get_edges(graph):
        assert edge['relation'] in RELATIONS
        if edge['status'] == 'verified':
            assert edge['assertion_id'] and edge['sources']
        else:
            assert edge['status'] == 'structural' and not edge['sources']


def test_parallel_laboratory_components_not_lost(service):
    graph = service.build_graph()
    edges = list(graph['disease:hepatitis_a']['lab_test:liver_biochemistry_panel'].values())
    assert {e['attributes']['analyte_id'] for e in edges} == {'alt','total_bilirubin'}
    assert len({e['id'] for e in edges}) == 2


def test_neighbors_related_and_node_info(service):
    graph = service.build_graph()
    outgoing = service.neighbors(graph,'disease:influenza','out')
    ids = {n['id'] for n in outgoing['nodes']}
    assert {'symptom:cough','pathogen:influenza_viruses','lab_test:influenza_naat'} <= ids
    assert not service.neighbors(graph,'disease:influenza','in')['nodes']
    assert service.node_info(graph,'disease:influenza')['node']['label'] == 'Сезонный грипп'
    neighborhood = service.related_objects(graph,'disease:influenza',1)
    assert set(neighborhood) == ids | {'disease:influenza'}
    assert len(service.related_objects(graph,'disease:influenza',0)) == 1
    assert 'disease:covid19' in service.related_objects(graph,'disease:influenza',2)


def test_paths_respect_direction_and_disconnected_components(service):
    graph = service.build_graph()
    path = service.find_path(graph,'disease:influenza','pathogen:influenza_viruses','out')
    assert path['found'] and path['length'] == 1
    reverse = service.find_path(graph,'pathogen:influenza_viruses','disease:influenza','out')
    assert not reverse['found']
    assert service.find_path(graph,'pathogen:influenza_viruses','disease:influenza')['found']
    assert not service.find_path(graph,'disease:influenza','treatment:aspirin_reference')['found']
    same = service.find_path(graph,'disease:influenza','disease:influenza')
    assert same['length'] == 0 and not same['edges']
    for step in path['steps']:
        assert all(e['source'] in graph and e['target'] in graph for e in step)


def test_filters_are_induced_and_do_not_mutate_original(service):
    graph = service.build_graph()
    original = service.get_edges(graph)
    filtered = service.filter_graph(graph,types=['disease','symptom'],relations=['has_symptom'])
    assert len(filtered) == 55 and filtered.number_of_edges() == 102
    assert all(d['relation']=='has_symptom' for *_,d in filtered.edges(data=True,keys=True))
    assert len(service.filter_graph(graph,types=[])) == 0
    assert service.filter_graph(graph,relations=[]).number_of_edges() == 0
    assert service.get_edges(graph) == original
    assert service.serialize(service.filter_graph(graph,types=[]))['nodes'] == []


@pytest.mark.parametrize('operation', [
    lambda s,g:s.filter_graph(g,types=['invented']), lambda s,g:s.filter_graph(g,relations=['invented']),
    lambda s,g:s.related_objects(g,'disease:influenza',-1), lambda s,g:s.related_objects(g,'disease:influenza',True),
    lambda s,g:s.neighbors(g,'disease:influenza','invalid'),lambda s,g:s.search(g,'x'*201),
])
def test_service_validation(service, operation):
    with pytest.raises(InputValidationError):
        operation(service,service.build_graph())


def test_missing_nodes_and_literal_search(service):
    graph = service.build_graph()
    with pytest.raises(RecordNotFound):
        service.node_info(graph,'symptom:invented')
    assert service.search(graph,'ГРИПП')[0]['id'] == 'disease:influenza'
    assert not service.search(graph,"'),halt.%")
    assert not service.search(graph,'НетТакогоОбъекта')


def test_dangling_nodes_and_duplicates_are_rejected(service,monkeypatch):
    data = service.prolog.request('semantic_network')
    invalid = deepcopy(data)
    invalid['edges'][0]['target_id'] = 'nonexistent'
    monkeypatch.setattr(service.prolog,'request',lambda *args:invalid)
    with pytest.raises(PrologExecutionError):
        service.build_graph()
    duplicate = deepcopy(data)
    duplicate['nodes'].append(duplicate['nodes'][0])
    monkeypatch.setattr(service.prolog,'request',lambda *args:duplicate)
    with pytest.raises(PrologExecutionError):
        service.build_graph()


def test_patient_overlay_keeps_states_duplicates_and_snapshot(app,service):
    with app.app_context():
        records=app.extensions['record_service']
        patient=records.create_patient({'full_name':'Учебный Пациент Сеть (вымышленный)','is_synthetic':True,
                                       'conditions':[{'condition_id':'asthma','state':'unknown'}]})
        encounter=records.create_encounter(patient['id'],{'observations':[
            {'symptom_id':'cough','state':'present'}, {'symptom_id':'cough','state':'absent'},
            {'symptom_id':'fever','state':'unknown'}],
            'labs':[{'test_id':'sars_cov2_naat','analyte_id':'sars_cov_2','workflow':'pending'}]})
        encounter=records.complete_encounter(encounter['id'],{'revision':encounter['revision']})
        original=deepcopy(encounter)
        graph=service.build_graph(encounter_id=encounter['id'])
        pid='patient:'+patient['id']
        edges=service.neighbors(graph,pid)['edges']
        assert len(edges) == 5
        assert {e['attributes']['state'] for e in edges if e['relation']=='observed_symptom'} == {'present','absent','unknown'}
        assert all(e['attributes']['encounter_id']==encounter['id'] for e in edges)
        assert not any(e['target'].startswith('disease:') for e in edges)
        assert graph.number_of_nodes() == 115
        assert records.get_encounter(encounter['id']) == original
        records.update_patient(patient['id'],{'revision':patient['revision'],'full_name':'Изменённая вымышленная карточка'})
        assert service.build_graph(encounter_id=encounter['id']).nodes[pid]['label']==patient['full_name']
        current=service.build_graph(patient_id=patient['id'])
        assert len(service.neighbors(current,pid)['edges'])==1
        assert not any(n.startswith('patient:') for n in service.build_graph())
        with pytest.raises(InputValidationError):
            service.build_graph(patient_id=patient['id'],encounter_id=encounter['id'])
        records.delete_patient(patient['id'],2)
        assert pid in service.build_graph(encounter_id=encounter['id'])


def test_api_network_and_filters(app):
    client=app.test_client()
    response=client.get('/api/network')
    assert response.status_code==200
    data=response.json
    assert data['statistics']['nodes']==114 and data['statistics']['edges']==194
    assert all('position' in n for n in data['nodes'])
    filtered=client.get('/api/network?types=disease,symptom&relations=has_symptom').json
    assert filtered['statistics']['nodes']==55 and filtered['statistics']['edges']==102
    assert client.get('/api/network?types=').json['statistics']['nodes']==0
    focused=client.get('/api/network?focus=disease:influenza&depth=1').json
    assert focused['statistics']['nodes']==24
    node=client.get('/api/network/nodes/disease:influenza').json
    assert node['node']['id']=='disease:influenza' and node['edges']
    assert client.get('/api/network/search?q=ГРИПП').json['items'][0]['id']=='disease:influenza'
    assert client.get('/api/network/neighbors?node=disease:influenza&direction=out').json['nodes']
    path=client.get('/api/network/path?source=disease:influenza&target=pathogen:influenza_viruses&direction=out').json
    assert path['found'] and path['graph']['statistics']['nodes']==2
    assert client.get('/api/network/nodes/disease:invented').status_code==404
    assert client.post('/api/network',json={}).status_code==405


@pytest.mark.parametrize('query', ['types=invented','relations=unknown','depth=-1','depth=4','depth=1&depth=2',
    'q=one&q=two','extra=1','patient_id=x&encounter_id=y','types=disease,,symptom'])
def test_api_bad_queries(app,query):
    path='/api/network/search?' if query.startswith('q=') else '/api/network?'
    assert app.test_client().get(path+query).status_code==422


def test_network_page_escapes_query_and_has_controls(app):
    client=app.test_client()
    html=client.get('/network?focus=<script>alert(1)</script>').get_data(as_text=True)
    assert '<script>alert(1)</script>' not in html
    assert 'id="network-svg"' in html and 'id="network-types"' in html
    assert 'Не для клинического применения' in html
    assert client.get('/static/js/network.js').status_code==200
    assert client.get('/static/css/network.css').status_code==200
