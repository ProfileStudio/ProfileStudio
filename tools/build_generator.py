#!/usr/bin/env python3
"""Bundles the profilestudio/ package into the single generate.py that is copied to each profile.

    python tools/build_generator.py            # writes generate.py
    python tools/build_generator.py --check    # writes nothing; fails if generate.py is out of date

The modules are joined as text, so comments survive, starting at main.py and following its relative
imports: each module goes after the ones it needs. All names end up in one file, so the script stops
at whatever would mean something else there: a name defined twice, a module used as an object, a
`global`. The result is the same on every platform. Standard library only.
"""
import argparse
import ast
import builtins
import difflib
import symtable
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKAGE = REPO_ROOT / "profilestudio"
OUTPUT = REPO_ROOT / "plugin" / "skills" / "github-profile" / "scripts" / "generate.py"
ENTRY = "main.py"
HEADER = """\
#!/usr/bin/env python3
# GENERATED FILE: do not edit it by hand, the next update would drop the changes. Colors and texts
# are set in data/profile.json. The source of this file is the folder profilestudio/ of
# https://github.com/ProfileStudio/ProfileStudio: edit it there and run tools/build_generator.py.
"""
MODULE_NAMES = {"__name__", "__file__", "__doc__"}  # defined in the bundle too


class BuildError(Exception):
    """The source cannot be bundled. The message names the file and says what to change."""


class Module:
    """A source file split into docstring, imports and body."""

    def __init__(self, package, path):
        self.package, self.path = package, path
        self.name = path.relative_to(package).as_posix()
        source = path.read_text(encoding="utf-8")  # CRLF becomes LF here
        try:
            statements = ast.parse(source, self.name).body
        except SyntaxError as error:  # an unresolved merge conflict, for example
            raise BuildError(f"{self.name}:{error.lineno}: {error.msg}: {(error.text or '').strip()}") from None
        self.doc, self.doc_source, end = "", "", 0
        if statements and isinstance(statements[0], ast.Expr) and isinstance(statements[0].value, ast.Constant):
            first = statements.pop(0)
            self.doc, end = first.value.value, first.end_lineno
            self.doc_source = ast.get_source_segment(source, first)
        self.needs = []   # paths of the modules it imports, in order
        self.stdlib = {}  # name -> what it is bound to: (module, None) or (module, name)
        self.plain = set()  # modules of its `import module` lines
        while statements and isinstance(statements[0], (ast.Import, ast.ImportFrom)):
            node = statements.pop(0)
            end = node.end_lineno
            if isinstance(node, ast.ImportFrom) and node.level:
                self.needs.append(self._relative(node))
            else:
                self._standard(node)
        if statements and statements[0].lineno <= end:
            self.fail(statements[0], "write one statement per line.")
        self.body = "\n".join(source.split("\n")[end:]).strip("\n")
        for node in (n for statement in statements for n in ast.walk(statement)):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self.fail(node, "imports go at the top of the module.")
            if isinstance(node, ast.Global):
                self.fail(node, "`global` does not reach other modules; keep shared values in ctx (state.py).")
        self._names(symtable.symtable(source, self.name, "exec"))

    def fail(self, node, message):
        raise BuildError(f"{self.name}:{node.lineno}: {message}")

    def _relative(self, node):
        if not node.module or any(a.asname or a.name == "*" for a in node.names):
            self.fail(node, "the bundle is one file: write `from .module import name`, with no module, `as` or `*`.")
        path = self.path.parents[node.level - 1].joinpath(*node.module.split(".")).with_suffix(".py")
        if not path.is_file():
            self.fail(node, f"there is no {path.name} there.")
        return path

    def _standard(self, node):
        source = node.module if isinstance(node, ast.ImportFrom) else None
        for alias in node.names:
            top = (source or alias.name).split(".")[0]
            if top == self.package.name:
                self.fail(node, "use a relative import.")
            if top not in getattr(sys, "stdlib_module_names", (top,)):  # the list exists since Python 3.10
                self.fail(node, f"{top} is not in the standard library.")
            if source:
                self.stdlib[alias.asname or alias.name] = (source, alias.name)
            elif alias.asname:
                self.stdlib[alias.asname] = (alias.name, None)
            else:
                self.stdlib[top] = (top, None)
                self.plain.add(alias.name)

    def _names(self, table):
        """Top-level names it defines. A used name must be defined or imported here, not only elsewhere."""
        symbols = table.get_symbols()
        self.defines = {s.get_name() for s in symbols if s.is_assigned() or s.is_namespace()}
        known = self.defines | {s.get_name() for s in symbols if s.is_imported()} | MODULE_NAMES | set(dir(builtins))

        def used(scope):
            names = {s.get_name() for s in scope.get_symbols() if s.is_referenced() and (scope is table or s.is_global())}
            return names.union(*(used(child) for child in scope.get_children()))

        missing = sorted(used(table) - known)
        if missing:
            raise BuildError(f"{self.name}: {', '.join(missing)} used but not defined or imported in this module.")
        hidden = sorted((self.defines | set(self.stdlib)) & set(dir(builtins)) - MODULE_NAMES)
        if hidden:
            raise BuildError(f"{self.name}: {', '.join(hidden)} would hide a Python builtin from every other module.")


def load(package):
    """Every module, each one after those it imports."""
    modules, open_paths = {}, []

    def visit(path):
        if path in open_paths:
            cycle = open_paths[open_paths.index(path):] + [path]
            raise BuildError("import cycle: " + " -> ".join(p.relative_to(package).as_posix() for p in cycle))
        if path not in modules:
            open_paths.append(path)
            module = Module(package, path)
            for needed in module.needs:
                visit(needed)
            open_paths.pop()
            modules[path] = module

    visit(package / ENTRY)
    for path in sorted(package.rglob("*.py")):
        name = path.relative_to(package).as_posix()
        if path.name == "__init__.py":
            if len(ast.parse(path.read_text(encoding="utf-8")).body) > 1:
                raise BuildError(f"{name}: only a docstring goes here; the bundle leaves this file out.")
        elif path not in modules:
            raise BuildError(f"{name}: no module imports it. If it is a card, add it to registry.py.")
    return list(modules.values())


def check_names(modules):
    """A name means one thing in the whole bundle."""
    owner = {}  # name -> (what it is, module)
    for module in modules:
        meanings = {name: module.name for name in module.defines}
        meanings.update(module.stdlib)
        for name, meaning in sorted(meanings.items()):
            other, where = owner.setdefault(name, (meaning, module.name))
            if other != meaning:
                raise BuildError(f"{name} means one thing in {where} and another in {module.name}; rename one of them.")


def import_lines(modules):
    plain, aliases, names = set(), set(), {}
    for module in modules:
        plain |= module.plain
        for bound, (source, name) in module.stdlib.items():
            if name:
                names.setdefault(source, set()).add(name if name == bound else f"{name} as {bound}")
            elif bound != source:
                aliases.add(f"{source} as {bound}")
    return ([f"import {name}" for name in sorted(plain | aliases)]
            + [f"from {source} import {', '.join(sorted(found))}" for source, found in sorted(names.items())])


def bundle(package=PACKAGE):
    """The text of generate.py."""
    modules = load(package)
    check_names(modules)
    entry = modules[-1]  # nothing imports it, so it comes last; its docstring is the one of the file
    parts = [HEADER + entry.doc_source + "\n" + "\n".join(import_lines(modules))]
    for module in modules:
        lines = [f"# ───────────────────────── {package.name}/{module.name} ─────────────────────────"]
        if module is not entry:
            lines += [f"# {line}".rstrip() for line in module.doc.strip().split("\n")]
        parts.append("\n".join(lines) + "\n\n" + module.body)
    text = "\n\n\n".join(parts) + "\n"
    compile(text, "generate.py", "exec")
    return text


def difference(text, output=OUTPUT):
    """Unified diff from the stored file to text; empty when they match. Ignores CRLF line endings."""
    stored = output.read_text(encoding="utf-8") if output.is_file() else ""
    return list(difflib.unified_diff(stored.splitlines(), text.splitlines(), output.name, "bundle of the source",
                                     n=1, lineterm=""))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if generate.py is out of date; write nothing")
    args = parser.parse_args()
    try:
        text = bundle()
    except BuildError as error:
        sys.exit(f"Cannot build: {error}")
    where = OUTPUT.relative_to(REPO_ROOT).as_posix()
    if not args.check:
        OUTPUT.write_bytes(text.encode("utf-8"))
        print(f"{where}: {text.count(chr(10))} lines")
        return
    diff = difference(text)
    if diff:
        sys.stdout.reconfigure(errors="replace")  # a Windows console may not have every character
        print("\n".join(diff[:40]))
        sys.exit(f"{where} is out of date or was edited by hand. Edit {PACKAGE.name}/ and run "
                 "`python tools/build_generator.py`.")
    print(f"{where} is up to date")


if __name__ == "__main__":
    main()
