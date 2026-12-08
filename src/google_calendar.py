
"""
Gestiona el acceso a Google Calendar de cada usuario.
"""

import json
import os
import logging

from datetime import datetime, timezone

from cryptography.fernet import Fernet
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build

from src.database import obtener_conexion, guardar_conexion


logger = logging.getLogger(__name__)


SCOPES = [
    "https://www.googleapis.com/auth/calendar.events"
]


def obtener_cifrador():
    """
    Crea el cifrador de credenciales.

    Retorna:
        Fernet: Objeto de cifrado.
    """

    clave = os.getenv("GOOGLE_TOKEN_ENCRYPTION_KEY")

    if not clave:
        raise ValueError("Falta GOOGLE_TOKEN_ENCRYPTION_KEY")

    return Fernet(clave.encode())


def obtener_credenciales(telefono: str):
    """
    Recupera, descifra y renueva las credenciales de un usuario.

    Parámetros:
        telefono (str): Número de WhatsApp.

    Retorno:
        Credentials | None: Credenciales de Google.
    """

    credenciales_cifradas = obtener_conexion(telefono)

    if not credenciales_cifradas:
        return None

    try:
        cifrador = obtener_cifrador()

        credenciales_json = cifrador.decrypt(
            credenciales_cifradas.encode()
        ).decode()

        datos = json.loads(credenciales_json)

        credenciales = Credentials.from_authorized_user_info(
            datos,
            SCOPES
        )

        if credenciales.expired and credenciales.refresh_token:

            try:
                credenciales.refresh(Request())

                nuevas_credenciales = cifrador.encrypt(
                    credenciales.to_json().encode()
                ).decode()

                guardar_conexion(
                    telefono,
                    nuevas_credenciales
                )

            except RefreshError:
                logger.exception(
                    "No se pudieron renovar las credenciales de Google"
                )
                return None

        return credenciales

    except Exception:
        logger.exception(
            "Error recuperando las credenciales de Google"
        )
        return None


def obtener_servicio_calendario(telefono: str):
    """
    Construye el servicio de Google Calendar de un usuario.

    Parámetros:
        telefono (str): Número de WhatsApp.

    Retorno:
        Resource | None: Servicio de Google Calendar.
    """

    credenciales = obtener_credenciales(telefono)

    if not credenciales or not credenciales.valid:
        return None

    try:
        servicio = build(
            "calendar",
            "v3",
            credentials=credenciales
        )

        return servicio

    except Exception:
        logger.exception(
            "Error creando el servicio de Google Calendar"
        )
        return None


def validar_calendario(telefono: str):
    """
    Verifica si el usuario tiene acceso a Google Calendar.

    Parámetros:
        telefono (str): Número de WhatsApp del usuario.

    Retorno:
        dict: Estado de conexión y cantidad de eventos consultados.
    """

    servicio = obtener_servicio_calendario(telefono)

    if servicio is None:
        return {
            "conectado": False,
            "cantidad_eventos": 0
        }

    try:
        respuesta = servicio.events().list(
            calendarId="primary",
            maxResults=1
        ).execute()

        eventos = respuesta.get("items", [])

        return {
            "conectado": True,
            "cantidad_eventos": len(eventos)
        }

    except Exception:
        logger.exception(
            "Error al validar Google Calendar"
        )

        return {
            "conectado": False,
            "cantidad_eventos": 0
        }


def validar_fechas(inicio: str, fin: str):
    """
    Comprueba que dos fechas ISO 8601 sean válidas y tengan zona horaria.

    Parámetros:
        inicio (str): Fecha de inicio.
        fin (str): Fecha de finalización.

    Retorno:
        tuple: Fechas convertidas a datetime.

    Excepciones:
        ValueError: Si las fechas no son válidas.
    """

    try:
        fecha_inicio = datetime.fromisoformat(
            inicio.replace("Z", "+00:00")
        )

        fecha_fin = datetime.fromisoformat(
            fin.replace("Z", "+00:00")
        )

    except (ValueError, AttributeError):
        raise ValueError(
            "Las fechas deben tener formato ISO 8601"
        )

    if fecha_inicio.tzinfo is None or fecha_fin.tzinfo is None:
        raise ValueError(
            "Las fechas deben incluir zona horaria"
        )

    if fecha_inicio >= fecha_fin:
        raise ValueError(
            "El inicio debe ser anterior a la finalización"
        )

    return fecha_inicio, fecha_fin


def listar_eventos(telefono: str, limite: int = 10) -> list:
    """
    Obtiene los próximos eventos del calendario de un usuario.

    Parámetros:
        telefono (str): Número de WhatsApp del usuario.
        limite (int): Cantidad máxima de eventos.

    Retorno:
        list: Lista de eventos encontrados.
    """

    if limite < 1:
        raise ValueError("El límite debe ser mayor que cero")

    servicio = obtener_servicio_calendario(telefono)

    if not servicio:
        raise ValueError(
            "El usuario no tiene una conexión válida"
        )

    fecha_actual = datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")

    respuesta = servicio.events().list(
        calendarId="primary",
        timeMin=fecha_actual,
        maxResults=limite,
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    eventos = respuesta.get("items", [])

    resultado = []

    for evento in eventos:
        resultado.append({
            "id": evento.get("id"),
            "titulo": evento.get("summary", "Sin título"),
            "inicio": evento.get("start", {}).get(
                "dateTime",
                evento.get("start", {}).get("date")
            ),
            "fin": evento.get("end", {}).get(
                "dateTime",
                evento.get("end", {}).get("date")
            ),
            "descripcion": evento.get("description", ""),
            "ubicacion": evento.get("location", "")
        })

    return resultado


def crear_evento(
    telefono: str,
    titulo: str,
    inicio: str,
    fin: str,
    descripcion: str = "",
    ubicacion: str = "",
    zona_horaria: str = "America/Argentina/Buenos_Aires"
) -> dict:
    """
    Crea un evento en Google Calendar.

    Parámetros:
        telefono (str): Número de WhatsApp.
        titulo (str): Nombre del evento.
        inicio (str): Fecha de inicio ISO 8601.
        fin (str): Fecha de finalización ISO 8601.
        descripcion (str): Descripción opcional.
        ubicacion (str): Ubicación opcional.
        zona_horaria (str): Zona horaria.

    Retorno:
        dict: Información del evento creado.
    """

    if not titulo or not titulo.strip():
        raise ValueError("El título del evento es obligatorio")

    validar_fechas(inicio, fin)

    servicio = obtener_servicio_calendario(telefono)

    if not servicio:
        raise ValueError(
            "El usuario no tiene una conexión válida"
        )

    evento = {
        "summary": titulo.strip(),
        "description": descripcion,
        "location": ubicacion,
        "start": {
            "dateTime": inicio,
            "timeZone": zona_horaria
        },
        "end": {
            "dateTime": fin,
            "timeZone": zona_horaria
        }
    }

    respuesta = servicio.events().insert(
        calendarId="primary",
        body=evento
    ).execute()

    return {
        "id": respuesta.get("id"),
        "titulo": respuesta.get("summary"),
        "inicio": respuesta.get("start", {}).get("dateTime"),
        "fin": respuesta.get("end", {}).get("dateTime"),
        "enlace": respuesta.get("htmlLink")
    }


def modificar_evento(
    telefono: str,
    evento_id: str,
    titulo: str | None = None,
    inicio: str | None = None,
    fin: str | None = None,
    descripcion: str | None = None,
    ubicacion: str | None = None,
    zona_horaria: str = "America/Argentina/Buenos_Aires"
) -> dict:
    """
    Modifica un evento existente.

    Parámetros:
        telefono (str): Número de WhatsApp.
        evento_id (str): Identificador del evento.
        titulo (str | None): Nuevo título.
        inicio (str | None): Nuevo inicio.
        fin (str | None): Nueva finalización.
        descripcion (str | None): Nueva descripción.
        ubicacion (str | None): Nueva ubicación.
        zona_horaria (str): Zona horaria.

    Retorno:
        dict: Información del evento modificado.
    """

    if not evento_id:
        raise ValueError(
            "El identificador del evento es obligatorio"
        )

    if not any(
        valor is not None
        for valor in (titulo, inicio, fin, descripcion, ubicacion)
    ):
        raise ValueError(
            "Debés indicar al menos un dato para modificar"
        )

    if (inicio is None) != (fin is None):
        raise ValueError(
            "Debés indicar tanto el inicio como la finalización"
        )

    if inicio is not None and fin is not None:
        validar_fechas(inicio, fin)

    servicio = obtener_servicio_calendario(telefono)

    if not servicio:
        raise ValueError(
            "El usuario no tiene una conexión válida"
        )

    cambios = {}

    if titulo is not None:
        if not titulo.strip():
            raise ValueError(
                "El título no puede estar vacío"
            )

        cambios["summary"] = titulo.strip()

    if descripcion is not None:
        cambios["description"] = descripcion

    if ubicacion is not None:
        cambios["location"] = ubicacion

    if inicio is not None and fin is not None:
        cambios["start"] = {
            "dateTime": inicio,
            "timeZone": zona_horaria
        }

        cambios["end"] = {
            "dateTime": fin,
            "timeZone": zona_horaria
        }

    respuesta = servicio.events().patch(
        calendarId="primary",
        eventId=evento_id,
        body=cambios
    ).execute()

    return {
        "id": respuesta.get("id"),
        "titulo": respuesta.get("summary"),
        "inicio": respuesta.get("start", {}).get(
            "dateTime",
            respuesta.get("start", {}).get("date")
        ),
        "fin": respuesta.get("end", {}).get(
            "dateTime",
            respuesta.get("end", {}).get("date")
        ),
        "descripcion": respuesta.get("description", ""),
        "ubicacion": respuesta.get("location", ""),
        "enlace": respuesta.get("htmlLink")
    }


def eliminar_evento(telefono: str, evento_id: str) -> bool:
    """
    Elimina un evento del calendario de un usuario.

    Parámetros:
        telefono (str): Número de WhatsApp.
        evento_id (str): Identificador del evento.

    Retorno:
        bool: True si fue eliminado correctamente.
    """

    if not evento_id:
        raise ValueError(
            "El identificador del evento es obligatorio"
        )

    servicio = obtener_servicio_calendario(telefono)

    if not servicio:
        raise ValueError(
            "El usuario no tiene una conexión válida"
        )

    servicio.events().delete(
        calendarId="primary",
        eventId=evento_id
    ).execute()

    return True


def consultar_disponibilidad(
    telefono: str,
    inicio: str,
    fin: str
) -> dict:
    """
    Consulta los eventos existentes dentro de un período.

    Parámetros:
        telefono (str): Número de WhatsApp.
        inicio (str): Inicio ISO 8601.
        fin (str): Fin ISO 8601.

    Retorno:
        dict: Disponibilidad y eventos encontrados.
    """

    validar_fechas(inicio, fin)

    servicio = obtener_servicio_calendario(telefono)

    if not servicio:
        raise ValueError(
            "El usuario no tiene una conexión válida"
        )

    respuesta = servicio.events().list(
        calendarId="primary",
        timeMin=inicio,
        timeMax=fin,
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    eventos = respuesta.get("items", [])

    resultado = []

    for evento in eventos:
        resultado.append({
            "id": evento.get("id"),
            "titulo": evento.get("summary", "Sin título"),
            "inicio": evento.get("start", {}).get(
                "dateTime",
                evento.get("start", {}).get("date")
            ),
            "fin": evento.get("end", {}).get(
                "dateTime",
                evento.get("end", {}).get("date")
            )
        })

    return {
        "disponible": len(resultado) == 0,
        "cantidad_eventos": len(resultado),
        "eventos": resultado
    }
