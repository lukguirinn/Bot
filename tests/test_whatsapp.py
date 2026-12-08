
import unittest
from unittest.mock import patch, Mock

import requests

from src import whatsapp


class TestWhatsApp(unittest.TestCase):

    @patch("src.whatsapp.requests.post")
    def test_enviar_plantilla(self, mock_post):

        mock_respuesta = Mock()
        mock_respuesta.status_code = 200
        mock_respuesta.json.return_value = {
            "messages": [{"id": "123"}]
        }
        mock_respuesta.raise_for_status.return_value = None
        mock_post.return_value = mock_respuesta

        with patch.object(whatsapp, "TOKEN", "token_prueba"), \
             patch.object(whatsapp, "PHONE_NUMBER_ID", "123456"):

            resultado = whatsapp.enviar_plantilla(
                "5491100000000",
                "bienvenida"
            )

        self.assertIn("respuesta", resultado)
        self.assertIn("messages", resultado["respuesta"])
        mock_post.assert_called_once()

    @patch("src.whatsapp.requests.post")
    def test_enviar_plantilla_con_parametros(self, mock_post):

        mock_respuesta = Mock()
        mock_respuesta.status_code = 200
        mock_respuesta.json.return_value = {
            "messages": [{"id": "123"}]
        }
        mock_respuesta.raise_for_status.return_value = None
        mock_post.return_value = mock_respuesta

        with patch.object(whatsapp, "TOKEN", "token_prueba"), \
             patch.object(whatsapp, "PHONE_NUMBER_ID", "123456"):

            resultado = whatsapp.enviar_plantilla(
                "5491100000000",
                "recordatorio",
                "es_AR",
                ["Lucas", "10:00"]
            )

        self.assertIn("respuesta", resultado)
        self.assertIn("messages", resultado["respuesta"])

        datos = mock_post.call_args.kwargs["json"]

        self.assertEqual(
            datos["template"]["components"][0]["parameters"][0]["text"],
            "Lucas"
        )

    @patch("src.whatsapp.requests.post")
    def test_error_de_api(self, mock_post):

        mock_post.side_effect = requests.RequestException(
            "Error de conexión"
        )

        with patch.object(whatsapp, "TOKEN", "token_prueba"), \
             patch.object(whatsapp, "PHONE_NUMBER_ID", "123456"):

            resultado = whatsapp.enviar_plantilla(
                "5491100000000",
                "bienvenida"
            )

        self.assertIn("error", resultado)

    def test_falta_de_credenciales(self):

        with patch.object(whatsapp, "TOKEN", None), \
             patch.object(whatsapp, "PHONE_NUMBER_ID", None):

            resultado = whatsapp.enviar_plantilla(
                "5491100000000",
                "bienvenida"
            )

        self.assertIn("error", resultado)

    def test_mensaje_vacio(self):

        with patch.object(whatsapp, "TOKEN", "token_prueba"), \
             patch.object(whatsapp, "PHONE_NUMBER_ID", "123456"):

            resultado = whatsapp.enviar_texto(
                "5491100000000",
                "   "
            )

        self.assertIn("error", resultado)

    @patch("src.whatsapp.enviar_texto")
    def test_respuesta_con_ventana_abierta(self, mock_texto):

        mock_texto.return_value = {"ok": True}

        resultado = whatsapp.enviar_respuesta(
            "5491100000000",
            "Hola",
            True
        )

        self.assertEqual(resultado, {"ok": True})
        mock_texto.assert_called_once()

    @patch("src.whatsapp.enviar_plantilla")
    def test_respuesta_con_ventana_cerrada(self, mock_plantilla):

        mock_plantilla.return_value = {"ok": True}

        resultado = whatsapp.enviar_respuesta(
            "5491100000000",
            "Hola",
            False,
            "bienvenida"
        )

        self.assertEqual(resultado, {"ok": True})
        mock_plantilla.assert_called_once()


if __name__ == "__main__":
    unittest.main()
