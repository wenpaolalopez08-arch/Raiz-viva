from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, quote
from html import escape


PRECIOS_BASE = {
    "shampoo": ("Shampoo de coco y sábila", 25000),
    "acondicionador": ("Acondicionador de mango", 35000),
    "mascarilla": ("Mascarilla de aguacate", 45000),
}

DESCUENTO_CANTIDAD = 0.10


def formatear_pesos(monto):
    return f"${int(round(monto)):,}".replace(",", ".")


def calcular_cotizacion(opcion: str, cantidad: int, codigo_promo: str = "") -> dict:
    if opcion not in PRECIOS_BASE:
        raise ValueError("Selecciona un producto válido.")

    if cantidad < 1:
        raise ValueError("La cantidad debe ser mayor o igual a 1.")

    nombre, precio_unitario = PRECIOS_BASE[opcion]
    subtotal = precio_unitario * cantidad

    descuento_aplicado = 0.0

    if cantidad >= 3:
        descuento_aplicado += subtotal * DESCUENTO_CANTIDAD

    if codigo_promo.strip().upper() == "PROMO10":
        descuento_aplicado += subtotal * 0.10

    total = max(subtotal - descuento_aplicado, 0.0)

    return {
        "producto": nombre,
        "cantidad": cantidad,
        "precio_unitario": precio_unitario,
        "subtotal": round(subtotal, 2),
        "descuento": round(descuento_aplicado, 2),
        "total": round(total, 2),
        "mensaje": f"Cotización para {cantidad} unidad(es) de {nombre}."
    }


def crear_pagina(titulo, contenido):
    return f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{escape(titulo)} | Raíz Viva</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                background: #f4f4f4;
                margin: 0;
                padding: 30px 15px;
            }}

            .contenedor {{
                max-width: 520px;
                margin: 50px auto;
                background: white;
                padding: 30px;
                border-radius: 15px;
                text-align: center;
                box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            }}

            h1 {{
                color: #385b42;
            }}

            .detalle {{
                line-height: 1.9;
                color: #555;
            }}

            .total {{
                font-size: 32px;
                font-weight: bold;
                color: #385b42;
                margin: 20px 0;
            }}

            .descuento {{
                color: #287a45;
                font-weight: bold;
            }}

            a {{
                display: block;
                text-decoration: none;
                padding: 14px;
                border-radius: 8px;
                margin-top: 15px;
                font-weight: bold;
            }}

            .whatsapp {{
                background: #25D366;
                color: white;
            }}

            .volver {{
                background: #385b42;
                color: white;
            }}
        </style>
    </head>
    <body>
        <div class="contenedor">
            {contenido}
        </div>
    </body>
    </html>
    """


class handler(BaseHTTPRequestHandler):

    def enviar_respuesta(self, contenido, estado=200):
        respuesta = contenido.encode("utf-8")

        self.send_response(estado)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(respuesta)))
        self.end_headers()
        self.wfile.write(respuesta)

    def do_GET(self):
        contenido = crear_pagina(
            "Calculadora",
            """
            <h1>Raíz Viva</h1>
            <p>Selecciona tu producto y calcula el valor de tu pedido
            desde nuestra página principal.</p>
            <a class="volver" href="/#calculadora">
                Volver a la calculadora
            </a>
            """
        )

        self.enviar_respuesta(contenido)

    def do_POST(self):
        try:
            longitud = int(self.headers.get("Content-Length", 0))
            cuerpo = self.rfile.read(longitud).decode("utf-8")

            formulario = parse_qs(cuerpo, keep_blank_values=True)

            opcion = formulario.get("opcion", [""])[0].strip().lower()
            cantidad_texto = formulario.get("cantidad", [""])[0]
            codigo_promo = formulario.get("codigo_promo", [""])[0]

            try:
                cantidad = int(cantidad_texto)
            except ValueError:
                raise ValueError("Ingresa una cantidad entera válida.")

            resumen = calcular_cotizacion(
                opcion,
                cantidad,
                codigo_promo
            )

            nombre = escape(resumen["producto"])
            subtotal = formatear_pesos(resumen["subtotal"])
            descuento = formatear_pesos(resumen["descuento"])
            total = formatear_pesos(resumen["total"])
            precio = formatear_pesos(resumen["precio_unitario"])

            mensaje = (
                "Hola, quiero realizar un pedido en Raíz Viva.\n"
                f"Producto: {resumen['producto']}\n"
                f"Cantidad: {cantidad}\n"
                f"Precio unitario: {precio}\n"
                f"Subtotal: {subtotal}\n"
                f"Descuento: {descuento}\n"
                f"Total: {total}"
            )

            enlace_whatsapp = (
                "https://wa.me/573000000000?text=" + quote(mensaje)
            )

            contenido = crear_pagina(
                "Resultado de la cotización",
                f"""
                <h1>¡Tu cotización está lista!</h1>

                <p class="detalle">
                    <strong>Producto:</strong> {nombre}<br>
                    <strong>Cantidad:</strong> {cantidad}<br>
                    <strong>Precio unitario:</strong> {precio}<br>
                    <strong>Subtotal:</strong> {subtotal}<br>
                    <strong>Descuento aplicado:</strong>
                    <span class="descuento">{descuento}</span>
                </p>

                <hr>

                <p>Valor total de tu pedido:</p>
                <div class="total">{total}</div>

                <p class="detalle">
                    Podrás confirmar los detalles de tu pedido
                    directamente por WhatsApp.
                </p>

                <a class="whatsapp"
                   href="{escape(enlace_whatsapp, quote=True)}"
                   target="_blank" rel="noopener noreferrer">
                    Confirmar pedido por WhatsApp
                </a>

                <a class="volver" href="/#calculadora">
                    Volver a la calculadora
                </a>
                """
            )

            self.enviar_respuesta(contenido)

        except ValueError as error:
            contenido = crear_pagina(
                "Error en la cotización",
                f"""
                <h1>No se pudo realizar el cálculo</h1>
                <p class="detalle">{escape(str(error))}</p>
                <a class="volver" href="/#calculadora">
                    Volver e intentarlo nuevamente
                </a>
                """
            )

            self.enviar_respuesta(contenido, 400)

        except Exception:
            contenido = crear_pagina(
                "Error",
                """
                <h1>Ocurrió un problema</h1>
                <p>No fue posible procesar la solicitud.</p>
                <a class="volver" href="/#calculadora">
                    Volver a la calculadora
                </a>
                """
            )

            self.enviar_respuesta(contenido, 500)