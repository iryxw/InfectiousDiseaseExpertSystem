"""Smoke checks for the development environment; no medical rules."""

import io


def test_flask():
    from flask import Flask

    app = Flask(__name__)
    with app.app_context():
        assert app.name == __name__


def test_prolog():
    from pyswip import Prolog

    assert list(Prolog().query("X is 2 + 3")) == [{"X": 5}]


def test_ontology():
    from owlready2 import World, Thing

    world = World()
    try:
        ontology = world.get_ontology("http://example.org/environment-check.owl")
        with ontology:
            class Sample(Thing):
                pass

        Sample("sample")
        output = io.BytesIO()
        ontology.save(file=output, format="rdfxml")
        assert b"sample" in output.getvalue()
    finally:
        world.close()


def test_networkx():
    import networkx as nx

    assert nx.shortest_path(nx.path_graph(3), 0, 2) == [0, 1, 2]


def test_sklearn():
    from sklearn.tree import DecisionTreeClassifier

    model = DecisionTreeClassifier(random_state=0).fit([[0], [1]], [0, 1])
    assert model.predict([[1]]).tolist() == [1]


def test_matplotlib():
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    figure = Figure()
    FigureCanvasAgg(figure)
    figure.subplots().plot([0, 1], [0, 1])
    output = io.BytesIO()
    figure.savefig(output, format="png")
    assert output.getvalue().startswith(b"\x89PNG")


def test_sqlite():
    import sqlite3

    with sqlite3.connect(":memory:") as connection:
        assert connection.execute("SELECT 2 + 3").fetchone() == (5,)
