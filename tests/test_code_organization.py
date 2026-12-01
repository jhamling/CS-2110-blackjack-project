import ast
import subprocess
import sys
import unittest
from pathlib import Path

# BJ-35: code organization rules, checked on every test run so they stay true:
#   - the game logic and bots don't import pygame (they can be tested and explained on their own)
#   - every class and function has a docstring or a comment
#   - colors live in constants, not inside functions; no debug prints

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "blackjack"
NO_PYGAME = ("cards", "counting", "game", "players")        # everything but blackjack/ui
SCRIPTS = (ROOT / "main.py", ROOT / "simulate.py")
PRINT_ALLOWED = {
    PACKAGE / "ui" / "terminal.py",                         # the terminal game talks through print()
    PACKAGE / "ui" / "draw.py",                             # one warning to stderr when card images are missing
    ROOT / "simulate.py",                                   # prints the simulation results
}


def source_files():
    # Every Python file in the package, plus the two scripts in the repo root
    return sorted(PACKAGE.rglob("*.py")) + list(SCRIPTS)


def definitions(tree):
    # Every class and function in a module, nested ones too
    return [node for node in ast.walk(tree) if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]


def has_comment(node, lines):
    # A docstring, a comment on the line above (or above its decorators), or a comment before the body starts
    if ast.get_docstring(node):
        return True
    start = node.lineno - 1 - len(node.decorator_list)
    if start > 0 and lines[start - 1].strip().startswith("#"):
        return True
    return any(line.strip().startswith("#") for line in lines[node.lineno:node.body[0].lineno - 1])


class TestCodeOrganization(unittest.TestCase):

    def test_game_logic_and_bots_dont_import_pygame(self):
        for folder in NO_PYGAME:
            for path in (PACKAGE / folder).rglob("*.py"):
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    names = []
                    if isinstance(node, ast.Import):
                        names = [alias.name for alias in node.names]
                    elif isinstance(node, ast.ImportFrom):
                        names = [node.module or ""]
                    bad = [name for name in names if name.split(".")[0] == "pygame" or name.startswith("blackjack.ui")]
                    self.assertEqual(bad, [], f"{path.relative_to(ROOT)} imports {bad}")

    def test_game_runs_without_pygame_loaded(self):
        # Importing everything outside the UI and playing bot-only rounds never loads pygame
        code = ("import sys\n"
                "from blackjack.game.simulation import simulate\n"
                "from blackjack.players.roster import BOTS\n"
                "simulate(BOTS['hilo'], 20, seed=1)\n"
                "print('pygame' in sys.modules)")
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), "False")

    def test_every_class_and_function_is_commented(self):
        missing = []
        for path in source_files():
            lines = path.read_text(encoding="utf-8").splitlines()
            for node in definitions(ast.parse("\n".join(lines))):
                if not has_comment(node, lines):
                    missing.append(f"{path.relative_to(ROOT)}:{node.lineno} {node.name}")
        self.assertEqual(missing, [])

    def test_no_debug_prints(self):
        found = []
        for path in source_files():
            if path in PRINT_ALLOWED:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
                    found.append(f"{path.relative_to(ROOT)}:{node.lineno}")
        self.assertEqual(found, [])

    def test_ui_colors_are_constants(self):
        # An (R, G, B) tuple inside a function is a color that belongs in settings.py (or a named constant)
        found = []
        for path in sorted((PACKAGE / "ui").rglob("*.py")):
            for function in definitions(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(function, ast.ClassDef):
                    continue
                for node in ast.walk(function):
                    if (isinstance(node, ast.Tuple) and len(node.elts) == 3 and
                            all(isinstance(e, ast.Constant) and isinstance(e.value, int) for e in node.elts)):
                        found.append(f"{path.relative_to(ROOT)}:{node.lineno}")
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
