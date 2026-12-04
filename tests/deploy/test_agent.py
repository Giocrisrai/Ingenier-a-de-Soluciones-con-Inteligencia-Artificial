import agent


def test_modo_demo_sin_token(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    cliente = agent.AgentClient()
    assert cliente.modo_demo is True
    respuesta = cliente.responder("hola")
    assert "demo" in respuesta.lower()
    assert "hola" in respuesta.lower()


def test_detecta_token(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_falso")
    cliente = agent.AgentClient()
    assert cliente.modo_demo is False


def test_candidatos_respaldo_groq_y_mistral(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_falso")
    monkeypatch.setenv("AGENT_MODEL", "openai/gpt-oss-20b")
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    modelos = [m for _, _, m in agent.AgentClient().candidatos()]
    assert modelos == ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]

    monkeypatch.setenv("MISTRAL_API_KEY", "clave_falsa")
    candidatos = agent.AgentClient().candidatos()
    assert [m for _, _, m in candidatos][2:] == list(agent.RESPALDO_MISTRAL)
    assert all(url == agent.MISTRAL_BASE_URL for url, _, _ in candidatos[2:])


def test_429_pasa_al_siguiente_modelo(monkeypatch):
    import httpx
    from openai import RateLimitError

    monkeypatch.setenv("GROQ_API_KEY", "gsk_falso")
    monkeypatch.setenv("AGENT_MODEL", "openai/gpt-oss-20b")
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    pedidos = []

    class Completions:
        def create(self, **kwargs):
            pedidos.append(kwargs["model"])
            if kwargs["model"] == "openai/gpt-oss-20b":
                respuesta = httpx.Response(429, request=httpx.Request("POST", "https://api.groq.com"))
                raise RateLimitError("cuota agotada", response=respuesta, body=None)
            mensaje = type("M", (), {"content": "hola desde el respaldo"})
            return type("R", (), {"choices": [type("C", (), {"message": mensaje})]})

    class ClienteFalso:
        chat = type("Chat", (), {"completions": Completions()})

    cliente = agent.AgentClient()
    monkeypatch.setattr(cliente, "_get_cliente", lambda base_url, api_key: ClienteFalso())
    assert cliente.responder("hola") == "hola desde el respaldo"
    assert pedidos == ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]
    assert cliente.ultimo_modelo == "openai/gpt-oss-120b"
