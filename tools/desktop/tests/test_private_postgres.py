"""Portable tests of private-profile configuration; no real database required."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
spec = importlib.util.spec_from_file_location(
    "private_postgres", Path(__file__).resolve().parents[1] / "private_postgres.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PrivateProfileTests(unittest.TestCase):
    def test_generated_credentials_are_distinct(self):
        config = module.new_secrets()
        module.validate_profile(config)
        self.assertNotEqual(config["admin_password"], config["app_password"])
        self.assertNotEqual(config["SECRET_KEY"], config["AGENDA_PUBLIC_SECRET_KEY"])

    def test_rejects_unsafe_password(self):
        config = module.new_secrets()
        config["app_password"] = "not-hex"
        with self.assertRaises(RuntimeError):
            module.validate_profile(config)

    def test_system_environment_drops_database_and_cloud_credentials(self):
        env = module.system_env({"Path": "system", "DATABASE_URL": "old",
                                 "PGHOST": "remote", "OPENAI_API_KEY": "secret",
                                 "SECRET_KEY": "old", "SystemRoot": "windows"})
        self.assertEqual(env, {"Path": "system", "SystemRoot": "windows"})

    def test_backend_profile_isolated(self):
        config = module.new_secrets()
        with patch.dict(module.os.environ, {"DATABASE_URL": "old",
                                           "SECRET_KEY": "old",
                                           "OPENAI_API_KEY": "old"}, clear=True):
            env = module.backend_environment(Path("private"), config, Path("pg-bin"))
        self.assertIn("@127.0.0.1:55432/dental_desk_private", env["DATABASE_URL"])
        self.assertEqual(env["SECRET_KEY"], config["SECRET_KEY"])
        self.assertEqual(env["DENTAL_DESK_PRIVATE_PROFILE"], "1")
        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertNotIn(config["admin_password"], str(env))
        self.assertEqual(env["EMAIL_ENABLED"], "false")

    def test_binary_version_parse(self):
        self.assertEqual(module.major_version("postgres (PostgreSQL) 19.0"), "19")
        self.assertEqual(module.major_version("postgres (PostgreSQL) 15.10"), "15")
        with self.assertRaises(RuntimeError):
            module.major_version("unrecognized")
