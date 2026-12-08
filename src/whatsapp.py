
"""
Contiene las funciones para comunicarse con la API de WhatsApp.
"""

import os
import requests


TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

URL_API = (
    f"https://graph.facebook.com/v23.0/"
    f"{PHONE_NUMBER_ID}/messages"
)


def enviar_mensaje_api(datos: dict) -> dict:
    """
    Envía una solicitud a la API de WhatsApp.

    Parámetros:
        datos (dict): Contenido del mensaje.

    Retorno:
        dict: Resultado de la solicitud.
    """

    if not TOKEN or not PHONE_NUMBER_ID:
        return {"error": "Faltan las credenciales de WhatsApp"}

    encabezados = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }

    try:
        respuesta = requests.post(
            URL_API,
            headers=encabezados,
            json=datos,
            timeout=20
        )

        try:
            contenido = respuesta.json()
        except ValueError:
            contenido = {"respuesta": respuesta.text}

        return {
            "status": respuesta.status_code,
            "respuesta": contenido
        }

    except requests.RequestException as error:
        return {"error": str(error)}


def enviar_texto(destinatario: str, mensaje: str) -> dict:
    """
    Envía un mensaje de texto normal de WhatsApp.

    Parámetros:
        destinatario (str): Número del destinatario.
        mensaje (str): Texto que se desea enviar.

    Retorno:
        dict: Resultado de la solicitud.
    """

    if not mensaje or not mensaje.strip():
        return {"error": "El mensaje no puede estar vacío"}

    datos = {
        "messaging_product": "whatsapp",
        "to": destinatario,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": mensaje
        }
    }

    return enviar_mensaje_api(datos)


def enviar_plantilla(
    destinatario: str,
    plantilla: str,
    idioma: str = "en_US",
    parametros: list | None = None
) -> dict:
    """
    Envía una plantilla aprobada de WhatsApp.

    Parámetros:
        destinatario (str): Número del destinatario.
        plantilla (str): Nombre de la plantilla aprobada.
        idioma (str): Idioma de la plantilla.
        parametros (list | None): Valores de las variables del cuerpo.

    Retorno:
        dict: Resultado de la solicitud.
    """

    contenido_plantilla = {
        "name": plantilla,
        "language": {
            "code": idioma
        }
    }

    if parametros:
        contenido_plantilla["components"] = [
            {
                "type": "body",
                "parameters": [
                    {
                        "type": "text",
                        "text": str(valor)
                    }
                    for valor in parametros
                ]
            }
        ]

    datos = {
        "messaging_product": "whatsapp",
        "to": destinatario,
        "type": "template",
        "template": contenido_plantilla
    }

    return enviar_mensaje_api(datos)


def enviar_respuesta(
    destinatario: str,
    mensaje: str,
    ventana_abierta: bool,
    plantilla: str | None = None,
    parametros: list | None = None,
    idioma: str = "es_AR"
) -> dict:
    """
    Selecciona el tipo de mensaje según la ventana de 24 horas.

    Parámetros:
        destinatario (str): Número del destinatario.
        mensaje (str): Texto de respuesta.
        ventana_abierta (bool): Indica si la ventana está abierta.
        plantilla (str | None): Nombre de una plantilla aprobada.
        parametros (list | None): Variables de la plantilla.
        idioma (str): Idioma de la plantilla.

    Retorno:
        dict: Resultado del envío.
    """

    if ventana_abierta:
        return enviar_texto(destinatario, mensaje)

    if plantilla:
        return enviar_plantilla(
            destinatario,
            plantilla,
            idioma,
            parametros
        )

    return {
        "error": (
            "La ventana de 24 horas está cerrada "
            "y no se indicó una plantilla."
        )
    }
