"""Servidor MCP de inventario de "Andes Retail" (empresa ficticia del curso).

Expone, con el SDK oficial de MCP (``mcp.server.fastmcp.FastMCP``):

- Herramienta de consulta ``consultar_stock(sku)`` (solo lectura).
- Herramienta de escritura ``registrar_pedido(sku, cantidad)``: valida y descuenta stock.
- Recurso ``inventario://catalogo`` con el catálogo completo en JSON.

Transporte: **stdio**. El cliente (un notebook, un agente o un IDE) lanza este archivo
como subproceso y conversa con él por la entrada/salida estándar usando JSON-RPC.
Por eso este programa NUNCA debe escribir con ``print`` en stdout: corrompería el
protocolo. Los mensajes de diagnóstico van a stderr.

Los datos viven en memoria: cada vez que un cliente arranca el servidor, el inventario
vuelve a su estado inicial. En una empresa real estas funciones consultarían el ERP.

Uso manual (queda esperando mensajes MCP por stdin; se corta con Ctrl+C)::

    python mcp_servidor_inventario.py
"""

from __future__ import annotations

import json
import sys

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

mcp = FastMCP(
    "inventario-andes-retail",
    instructions=(
        "Inventario de la tienda ficticia Andes Retail. Consulta el stock antes de "
        "registrar un pedido. registrar_pedido modifica el inventario."
    ),
    log_level="WARNING",  # sin el registro INFO de cada petición en stderr
)

# Inventario inicial en memoria: SKU -> datos del producto.
INVENTARIO: dict[str, dict] = {
    "TAL-001": {"nombre": "Taladro percutor 650 W", "precio_clp": 54990, "stock": 12},
    "CAS-002": {"nombre": "Casco de seguridad blanco", "precio_clp": 8990, "stock": 40},
    "GUA-003": {"nombre": "Guantes de nitrilo (par)", "precio_clp": 2490, "stock": 150},
    "ESC-004": {"nombre": "Escalera de aluminio 5 peldaños", "precio_clp": 39990, "stock": 3},
    "LIN-005": {"nombre": "Linterna LED recargable", "precio_clp": 12990, "stock": 0},
}

# Pedidos registrados durante la vida del proceso.
PEDIDOS: list[dict] = []


def _normalizar_sku(sku: str) -> str:
    """Acepta 'tal-001' o ' TAL-001 ' y devuelve 'TAL-001'."""
    return sku.strip().upper()


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, idempotentHint=True))
def consultar_stock(sku: str) -> dict:
    """Consulta el stock disponible y el precio de un producto por su SKU.

    Úsala antes de registrar un pedido o cuando el usuario pregunte si hay unidades.
    No modifica nada.

    Args:
        sku: código del producto, por ejemplo "TAL-001". Si no lo conoces, lee el
            recurso inventario://catalogo.

    Returns:
        Un objeto con sku, nombre, precio_clp y stock (unidades disponibles).
    """
    codigo = _normalizar_sku(sku)
    if codigo not in INVENTARIO:
        raise ToolError(f"SKU desconocido: {codigo}. Revisa el catálogo (inventario://catalogo).")
    producto = INVENTARIO[codigo]
    return {"sku": codigo, **producto}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False))
def registrar_pedido(sku: str, cantidad: int) -> dict:
    """Registra un pedido de venta y DESCUENTA las unidades del inventario.

    Es una operación de escritura: cada llamada crea un pedido nuevo (no es idempotente).
    Llámala solo cuando el usuario haya pedido comprar o reservar explícitamente.

    Args:
        sku: código del producto, por ejemplo "CAS-002".
        cantidad: número entero de unidades, mayor que 0 y no mayor que el stock.

    Returns:
        El pedido creado (id, sku, cantidad, total_clp) y el stock restante.
    """
    codigo = _normalizar_sku(sku)
    if codigo not in INVENTARIO:
        raise ToolError(f"SKU desconocido: {codigo}.")
    if cantidad <= 0:
        raise ToolError(f"La cantidad debe ser un entero positivo (recibido: {cantidad}).")
    producto = INVENTARIO[codigo]
    if cantidad > producto["stock"]:
        raise ToolError(
            f"Stock insuficiente para {codigo}: se piden {cantidad} y hay {producto['stock']}."
        )

    producto["stock"] -= cantidad
    pedido = {
        "id_pedido": f"PED-{len(PEDIDOS) + 1:04d}",
        "sku": codigo,
        "cantidad": cantidad,
        "total_clp": cantidad * producto["precio_clp"],
        "stock_restante": producto["stock"],
    }
    PEDIDOS.append(pedido)
    print(f"[inventario] pedido {pedido['id_pedido']} registrado", file=sys.stderr)
    return pedido


@mcp.resource(
    "inventario://catalogo",
    name="catalogo",
    description="Catálogo completo de Andes Retail: SKU, nombre, precio y stock actual.",
    mime_type="application/json",
)
def catalogo() -> str:
    """Devuelve el catálogo como JSON (lo lee el cliente, no lo ejecuta el modelo)."""
    return json.dumps(
        [{"sku": sku, **datos} for sku, datos in INVENTARIO.items()],
        ensure_ascii=False,
        indent=2,
    )


if __name__ == "__main__":
    mcp.run()  # transporte stdio por defecto
