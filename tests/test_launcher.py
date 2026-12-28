import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from app.launcher import (
    APP_VERSION,
    REQUIRED_MODULES,
    build_parser,
    main,
    run_doctor,
)


class LauncherTests(unittest.TestCase):

    def test_default_command_opens_cli(self):
        args = build_parser().parse_args([])
        self.assertIsNone(args.command)

    def test_web_command_uses_local_defaults(self):
        args = build_parser().parse_args(["web"])
        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 8000)
        self.assertFalse(args.no_browser)

    def test_web_command_can_disable_browser(self):
        args = build_parser().parse_args(["web", "--no-browser"])
        self.assertTrue(args.no_browser)

    def test_web_port_must_be_in_valid_range(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["web", "--port", "70000"])

    def test_version_command(self):
        output = StringIO()
        with redirect_stdout(output):
            result = main(["version"])

        self.assertEqual(result, 0)
        self.assertIn(APP_VERSION, output.getvalue())

    def test_help_command(self):
        output = StringIO()
        with redirect_stdout(output):
            result = main(["help"])

        self.assertEqual(result, 0)
        self.assertIn("doctor", output.getvalue())
        self.assertIn("web", output.getvalue())

    def test_jinja2_import_name_is_correct(self):
        self.assertEqual(REQUIRED_MODULES["jinja2"], "jinja2")

    def test_doctor_requires_virtual_environment(self):
        output = StringIO()

        with (
            patch("app.launcher.sys.prefix", "/usr"),
            patch("app.launcher.sys.base_prefix", "/usr"),
            patch(
                "app.launcher.importlib.util.find_spec",
                return_value=object(),
            ),
            patch("app.launcher.shutil.which", return_value=None),
            patch(
                "app.launcher.urllib.request.urlopen",
                side_effect=URLError("Test connection unavailable"),
            ),
        ):
            with redirect_stdout(output):
                result = run_doctor()

        self.assertEqual(result, 1)
        self.assertIn("Virtual environment", output.getvalue())

    def test_installer_preserves_virtual_environment_path(self):
        installer = Path(__file__).resolve().parents[1] / "install.sh"
        source = installer.read_text()

        self.assertIn(
            'python = str(Path(root) / "venv" / "bin" / "python")',
            source,
        )
        self.assertNotIn(
            'python = str(Path(sys.argv[2]).resolve())',
            source,
        )


if __name__ == "__main__":
    unittest.main()
