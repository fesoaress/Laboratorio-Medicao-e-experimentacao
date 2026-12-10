"""Teste de interface, executado em ambientes que têm o Streamlit instalado."""
from pathlib import Path
import pytest
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

def test_dashboard_carrega_sem_excecoes():
    root=Path(__file__).resolve().parents[1]
    app=AppTest.from_file(str(root/'dashboard'/'app.py'), default_timeout=45).run(timeout=45)
    assert len(app.exception)==0, [str(x.message) for x in app.exception]
    assert len(app.tabs)==6
