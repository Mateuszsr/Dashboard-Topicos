from streamlit.testing.v1 import AppTest


def test_dashboard():
    app = AppTest.from_file("app.py", default_timeout=40).run()
    assert not app.exception
    assert app.metric[0].value == "R$ 241.033.857"
    assert app.metric[1].value == "16.134"
    assert len(app.tabs) == 5
    assert app.dataframe[-1].value.Clientes.sum() == 2997
    assert app.dataframe[-1].value.Receita.sum() == 241033857
    print(app.metric[-1].value)
    app.multiselect[0].select("Hardware").run()
    assert not app.exception
    assert app.metric[0].value == "R$ 54.533.545"
    app.multiselect[1].select("Cadeira Gamer Ergonômica").run()
    assert not app.exception and not app.metric
    app.button[0].click().run()
    assert not app.exception and app.metric[1].value == "16.134"


if __name__ == "__main__":
    test_dashboard()
    print("OK")
