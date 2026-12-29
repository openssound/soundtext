"""La versione nelle Informazioni dell'app: accanto a quella di SoundText c'e' il numero dell'app pubblicata."""
import importlib.util
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(*parts):
    with open(os.path.join(ROOT, "mobile", *parts), encoding="utf-8") as f:
        return f.read()


def test_the_number_of_the_app_comes_from_the_service_worker_and_is_shown():
    spec = importlib.util.spec_from_file_location("mobile_build_version", os.path.join(ROOT, "mobile", "build.py"))
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    assert f'"stmobile-v{build.app_number()}"' in _read("sw.js")
    assert '"app": app_number()' in _read("build.py")
    assert re.search(r"buildInfo.*\(app \$\{build\.app\}\)", _read("app", "main.js"))
