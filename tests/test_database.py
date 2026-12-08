
"""
Pruebas de almacenamiento individual de conexiones de Google Calendar.
"""

import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

from src import database


class TestDatabase(unittest.TestCase):

    def setUp(self):
        """
        Prepara una base de datos temporal para cada prueba.
        """

        self.directorio = tempfile.TemporaryDirectory()

        self.ruta_db = str(
            Path(self.directorio.name) / "test_calendi.db"
        )

        self.parche = patch.object(
            database,
            "DATABASE_PATH",
            self.ruta_db
        )

        self.parche.start()

        self.addCleanup(self.parche.stop)
        self.addCleanup(self.directorio.cleanup)

        database.inicializar_db()

    def test_guardar_y_recuperar_usuarios(self):
        """
        Comprueba que se guarden y recuperen dos usuarios.
        """

        database.guardar_conexion(
            "5491100000001",
            "credencial_usuario_1"
        )

        database.guardar_conexion(
            "5491100000002",
            "credencial_usuario_2"
        )

        self.assertEqual(
            database.obtener_conexion("5491100000001"),
            "credencial_usuario_1"
        )

        self.assertEqual(
            database.obtener_conexion("5491100000002"),
            "credencial_usuario_2"
        )

    def test_actualizar_sin_afectar_otro_usuario(self):
        """
        Comprueba que actualizar un usuario no afecte al otro.
        """

        database.guardar_conexion(
            "5491100000001",
            "credencial_original_1"
        )

        database.guardar_conexion(
            "5491100000002",
            "credencial_original_2"
        )

        database.guardar_conexion(
            "5491100000001",
            "credencial_actualizada_1"
        )

        self.assertEqual(
            database.obtener_conexion("5491100000001"),
            "credencial_actualizada_1"
        )

        self.assertEqual(
            database.obtener_conexion("5491100000002"),
            "credencial_original_2"
        )

    def test_eliminar_sin_afectar_otro_usuario(self):
        """
        Comprueba que eliminar un usuario no afecte al otro.
        """

        database.guardar_conexion(
            "5491100000001",
            "credencial_usuario_1"
        )

        database.guardar_conexion(
            "5491100000002",
            "credencial_usuario_2"
        )

        database.eliminar_conexion("5491100000001")

        self.assertIsNone(
            database.obtener_conexion("5491100000001")
        )

        self.assertEqual(
            database.obtener_conexion("5491100000002"),
            "credencial_usuario_2"
        )

    def test_usuario_inexistente(self):
        """
        Comprueba que un usuario inexistente devuelva None.
        """

        resultado = database.obtener_conexion("5491100000009")

        self.assertIsNone(resultado)


if __name__ == "__main__":
    unittest.main()
