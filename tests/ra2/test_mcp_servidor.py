"""Prueba el servidor MCP de inventario de IL2.2 por su transporte real (stdio).

Se usa el cliente oficial del SDK ``mcp``: se lanza el servidor como subproceso, se hace
el handshake ``initialize`` y se llaman sus herramientas y su recurso. No hay LLM ni red.
Sin pytest-asyncio: cada prueba corre su corrutina con ``asyncio.run``.
"""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parents[2]
SERVIDOR = RAIZ / "RA2" / "IL2.2" / "mcp_servidor_inventario.py"
LIMITE_S = 20  # el arranque real tarda ~1 s; el margen es para máquinas de CI lentas


def _con_sesion(trabajo):
    """Arranca el servidor por stdio, inicializa la sesión y ejecuta ``trabajo(sesion)``."""

    async def principal():
        parametros = StdioServerParameters(command=sys.executable, args=[str(SERVIDOR)])
        async with stdio_client(parametros) as (lectura, escritura):
            async with ClientSession(lectura, escritura) as sesion:
                await sesion.initialize()
                return await trabajo(sesion)

    return asyncio.run(asyncio.wait_for(principal(), LIMITE_S))


def _datos(resultado) -> dict:
    """Devuelve el contenido estructurado de un CallToolResult (o el JSON del texto)."""
    if resultado.structuredContent is not None:
        return resultado.structuredContent
    return json.loads(resultado.content[0].text)


def test_lista_las_dos_herramientas_y_el_recurso():
    async def trabajo(sesion):
        herramientas = await sesion.list_tools()
        recursos = await sesion.list_resources()
        return herramientas, recursos

    herramientas, recursos = _con_sesion(trabajo)
    nombres = {h.name for h in herramientas.tools}
    assert nombres == {"consultar_stock", "registrar_pedido"}
    assert all(h.description for h in herramientas.tools)
    assert "inventario://catalogo" in {str(r.uri) for r in recursos.resources}


def test_consultar_stock_responde():
    async def trabajo(sesion):
        return await sesion.call_tool("consultar_stock", {"sku": "tal-001"})

    resultado = _con_sesion(trabajo)
    assert not resultado.isError
    datos = _datos(resultado)
    assert datos["sku"] == "TAL-001"
    assert datos["stock"] == 12


def test_registrar_pedido_descuenta_stock():
    async def trabajo(sesion):
        pedido = await sesion.call_tool("registrar_pedido", {"sku": "CAS-002", "cantidad": 5})
        despues = await sesion.call_tool("consultar_stock", {"sku": "CAS-002"})
        catalogo = await sesion.read_resource("inventario://catalogo")
        return pedido, despues, catalogo

    pedido, despues, catalogo = _con_sesion(trabajo)
    assert not pedido.isError
    assert _datos(pedido)["stock_restante"] == 35
    assert _datos(pedido)["total_clp"] == 5 * 8990
    assert _datos(despues)["stock"] == 35
    filas = json.loads(catalogo.contents[0].text)
    assert next(f for f in filas if f["sku"] == "CAS-002")["stock"] == 35


def test_cantidades_invalidas_devuelven_error_sin_tocar_stock():
    async def trabajo(sesion):
        negativa = await sesion.call_tool("registrar_pedido", {"sku": "GUA-003", "cantidad": -2})
        excesiva = await sesion.call_tool("registrar_pedido", {"sku": "ESC-004", "cantidad": 99})
        desconocido = await sesion.call_tool("consultar_stock", {"sku": "NO-EXISTE"})
        stock = await sesion.call_tool("consultar_stock", {"sku": "ESC-004"})
        return negativa, excesiva, desconocido, stock

    negativa, excesiva, desconocido, stock = _con_sesion(trabajo)
    assert negativa.isError and "positivo" in negativa.content[0].text
    assert excesiva.isError and "insuficiente" in excesiva.content[0].text
    assert desconocido.isError and "desconocido" in desconocido.content[0].text
    assert _datos(stock)["stock"] == 3
