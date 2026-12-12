"""Generates docs/PythonAPI.md, the Markdown version of the docstrings of
the exportable names of loggerx, those of `loggerx.__all__`.

    python tools/gen_api_md.py            # writes docs/PythonAPI.md
    python tools/gen_api_md.py --check    # exits with 1 if it is stale

Run it from src/python/loggerx, with any Python of the package's range: it
reads the sources with `ast`, rather than importing them, so that its output
does not depend on the Python version. tests/test_api_doc.py runs it with
`--check`.

The docstrings are Markdown. The output has the first paragraph of the
package docstring, an Install section, with the `pip install` command of the
release of the SEMVER file, the rest of the package docstring, an index, then
the constants, the variables, the functions and the classes, each with its
signature and a link to its source.
"""

import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # src/python/loggerx
REPO = ROOT.parents[2]
OUTPUT = REPO / "docs" / "PythonAPI.md"
GENERATOR = "src/python/loggerx/tools/gen_api_md.py"
REPO_URL = "https://github.com/bgp59/loggerx"
SOURCE_URL = f"{REPO_URL}/blob/main/"

# Paths in the docstrings, as text, made links from docs/.
LINKS = {
    "specs/user-api.md": "../specs/user-api.md",
    "docs/logger-config-reference.yaml": "logger-config-reference.yaml",
}


@dataclass
class Definition:
    """A top-level statement of an internal module that defines a name of
    `__all__`."""

    path: Path
    source: str
    node: ast.stmt
    doc: str  # the docstring, or the attribute docstring after it, or ""


def module_all(path: Path) -> list[str]:
    """Returns the names that `__all__` of the module at `path` lists."""
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets
        ):
            return list(ast.literal_eval(node.value))
    raise SystemExit(f"{path}: no __all__")


def target_name(node: ast.stmt) -> str | None:
    """Returns the name that `node` defines, if it defines one."""
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return node.name
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
        return target.id if isinstance(target, ast.Name) else None
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return node.target.id
    return None


def attribute_doc(body: list[ast.stmt], i: int) -> str:
    """Returns the attribute docstring of `body[i]`: the string that follows
    it, if any."""
    nxt = body[i + 1] if i + 1 < len(body) else None
    if (
        isinstance(nxt, ast.Expr)
        and isinstance(nxt.value, ast.Constant)
        and isinstance(nxt.value.value, str)
    ):
        return clean(nxt.value.value)
    return ""


def clean(doc: str) -> str:
    """Returns `doc` without the indentation of its lines but the first, as
    `inspect.cleandoc` does."""
    lines = doc.expandtabs().splitlines()
    indents = [len(x) - len(x.lstrip()) for x in lines[1:] if x.strip()]
    margin = min(indents, default=0)
    return "\n".join([lines[0].strip(), *(x[margin:] for x in lines[1:])]).strip()


def definitions(names: list[str]) -> dict[str, Definition]:
    """Returns the definition of each of `names` in the internal modules."""
    defs = {}
    for path in sorted((ROOT / "loggerx" / "_internal").glob("*.py")):
        source = path.read_text()
        body = ast.parse(source).body
        for i, node in enumerate(body):
            name = target_name(node)
            if name in names and path.name != "__init__.py":
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    doc = ast.get_docstring(node) or ""
                else:
                    doc = attribute_doc(body, i)
                defs[name] = Definition(path, source, node, doc)
    missing = sorted(set(names) - set(defs))
    if missing:
        raise SystemExit(f"no definition of {missing}")
    return defs


# ----------------------------------------------------------------------------
# Markdown


def text(doc: str) -> str:
    """Returns `doc`, Markdown, with `<` and `>` escaped outside code, and
    the paths of LINKS made links."""
    out = []
    fenced = False
    for line in doc.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced:
            parts = line.split("`")
            for j in range(0, len(parts), 2):  # outside code spans
                part = parts[j].replace("<", "&lt;").replace(">", "&gt;")
                for path, link in LINKS.items():
                    part = part.replace(path, f"[{path}]({link})")
                parts[j] = part
            line = "`".join(parts)
        out.append(line)
    return "\n".join(out)


def escape(name: str) -> str:
    """Returns `name` for Markdown text: `__init__` would be a bold init."""
    return name.replace("_", "\\_")


def source_link(name: str, d: Definition, node: ast.stmt | None = None) -> str:
    rel = d.path.relative_to(REPO).as_posix()
    return f"[{escape(name)}]({SOURCE_URL}{rel}#L{(node or d.node).lineno})"


def anchor(name: str) -> str:
    return f'<a name="{name}"></a>'


def code(lines: list[str]) -> str:
    return "\n".join(["```python", *lines, "```"])


def signature(node: ast.FunctionDef) -> str:
    """Returns the signature of `node`, with its defaults written as PEP 8
    writes them, unlike `ast.unparse`, e.g. `extra: dict | None = None`."""
    a = node.args
    if a.posonlyargs or a.vararg or a.kwonlyargs or a.kwarg:
        raise SystemExit(f"{node.name}: only plain parameters are supported")
    defaults = [None] * (len(a.args) - len(a.defaults)) + list(a.defaults)
    params = []
    for arg, default in zip(a.args, defaults, strict=True):
        param = arg.arg
        if arg.annotation is not None:
            param += f": {ast.unparse(arg.annotation)}"
        if default is not None:
            eq = " = " if arg.annotation is not None else "="
            param += eq + ast.unparse(default)
        params.append(param)
    sig = f"def {node.name}({', '.join(params)})"
    return f"{sig} -> {ast.unparse(node.returns)}" if node.returns else sig


def segment(d: Definition, node: ast.stmt) -> str:
    return ast.get_source_segment(d.source, node) or ast.unparse(node)


def constants(defs: dict[str, Definition], names: list[str]) -> list[str]:
    """Returns the sections of the constants: each run of consecutive
    constants of a module, described by the comment above it."""
    out = []
    by_path: dict[Path, list[Definition]] = {}
    for name in names:
        by_path.setdefault(defs[name].path, []).append(defs[name])
    for group in by_path.values():
        lines = group[0].source.splitlines()
        group.sort(key=lambda d: d.node.lineno)
        first = group[0].node.lineno - 1  # 0-based
        comment: list[str] = []
        while first > 0 and lines[first - 1].lstrip().startswith("#"):
            first -= 1
            comment.insert(0, lines[first].lstrip("# ").rstrip())
        anchors = "".join(anchor(target_name(d.node) or "") for d in group)
        out.append(f"{anchors}{text(' '.join(comment))}")
        out.append(code([segment(d, d.node) for d in group]))
    return out


def function(name: str, d: Definition) -> list[str]:
    assert isinstance(d.node, ast.FunctionDef)
    return [
        anchor(name),
        f"## {source_link(name, d)}",
        code([signature(d.node)]),
        text(d.doc),
    ]


def documented_methods(node: ast.ClassDef) -> list[ast.FunctionDef]:
    """Returns the methods of a class that the doc shows: the public ones,
    and the special ones that have a docstring."""
    return [
        m
        for m in node.body
        if isinstance(m, ast.FunctionDef)
        and (
            not m.name.startswith("_")
            or (m.name.startswith("__") and ast.get_docstring(m))
        )
    ]


def klass(name: str, d: Definition) -> list[str]:
    node = d.node
    assert isinstance(node, ast.ClassDef)
    header = [f"@{ast.unparse(x)}" for x in node.decorator_list]
    bases = ", ".join(ast.unparse(b) for b in node.bases)
    header.append(f"class {name}({bases}):" if bases else f"class {name}:")
    fields = [
        (i, m)
        for i, m in enumerate(node.body)
        if isinstance(m, (ast.Assign, ast.AnnAssign))
    ]
    body = [f"    {segment(d, m)}" for _, m in fields] or ["    ..."]
    out = [
        anchor(name),
        f"## class {source_link(name, d)}",
        code(header + body),
        text(d.doc),
    ]
    field_docs = [
        f"- `{target_name(m)}`: {' '.join(doc.split())}"
        for i, m in fields
        if (doc := attribute_doc(node.body, i))
    ]
    if field_docs:
        out.append(text("\n".join(field_docs)))
    for m in documented_methods(node):
        decorators = [
            f"@{ast.unparse(x)}"
            for x in m.decorator_list
            if ast.unparse(x) == "property"
        ]
        out += [
            anchor(f"{name}.{m.name}"),
            f"### {source_link(f'{name}.{m.name}', d, m)}",
            code([*decorators, signature(m)]),
            text(ast.get_docstring(m) or ""),
        ]
    return out


def index(
    functions: list[str], classes: list[str], defs: dict[str, Definition]
) -> list[str]:
    out = ["## Index", "", "- [Constants](<#constants>)", "- [Variables](<#variables>)"]
    out += [f"- [{escape(name)}](<#{name}>)" for name in functions]
    for name in classes:
        out.append(f"- [class {escape(name)}](<#{name}>)")
        node = defs[name].node
        assert isinstance(node, ast.ClassDef)
        out += [
            f"  - [{escape(f'{name}.{m.name}')}](<#{name}.{m.name}>)"
            for m in documented_methods(node)
        ]
    return out


def wheel_version(semver: str) -> str:
    """Returns `semver` as the name of the wheel spells it: normalized as
    PEP 440 requires, e.g. `1.2.0rc1` for `1.2.0-rc.1`."""
    m = re.fullmatch(r"(\d+\.\d+\.\d+)(?:-(alpha|beta|a|b|rc)\.?(\d+))?", semver)
    if m is None:
        raise SystemExit(f"SEMVER: no Python version for {semver!r}")
    release, pre, n = m.groups()
    if pre is None:
        return release
    pre = {"alpha": "a", "beta": "b"}.get(pre, pre)
    return f"{release}{pre}{int(n)}"


def install() -> list[str]:
    """Returns the Install section: the command that installs the release of
    the SEMVER file from GitHub, see "Importing From GitHub" in
    specs/project-layout.md, and the import. Its heading is at the level of
    those of the package docstring, which follow it."""
    semver = (REPO / "SEMVER").read_text().strip()
    wheel = f"loggerx-{wheel_version(semver)}-py3-none-any.whl"
    url = f"{REPO_URL}/releases/download/v{semver}/{wheel}"
    return [
        "### Install",
        "\n".join(["```bash", f"pip install {url}", "```"]),
        code(["import loggerx"]),
    ]


def render() -> str:
    init = ROOT / "loggerx" / "__init__.py"
    names = module_all(init)
    defs = definitions(names)
    kinds: dict[str, list[str]] = {"const": [], "var": [], "func": [], "class": []}
    for name in sorted(names, key=str.lower):
        node = defs[name].node
        if isinstance(node, ast.FunctionDef):
            kinds["func"].append(name)
        elif isinstance(node, ast.ClassDef):
            kinds["class"].append(name)
        else:
            kinds["const" if name.isupper() else "var"].append(name)

    doc = ast.get_docstring(ast.parse(init.read_text())) or ""
    brief, _, details = doc.partition("\n\n")
    parts = [
        f"<!-- Code generated by {GENERATOR}. DO NOT EDIT -->",
        "# loggerx",
        text(brief),
        *install(),
        text(details),
        "\n".join(index(kinds["func"], kinds["class"], defs)),
        "## Constants",
        *constants(defs, kinds["const"]),
        "## Variables",
    ]
    for name in kinds["var"]:
        d = defs[name]
        parts += [f"{anchor(name)}{text(d.doc)}", code([segment(d, d.node)])]
    for name in kinds["func"]:
        parts += function(name, defs[name])
    for name in kinds["class"]:
        parts += klass(name, defs[name])
    return "\n\n".join(p for p in parts if p) + "\n"


def main() -> None:
    got = render()
    if sys.argv[1:] == ["--check"]:
        if not OUTPUT.is_file() or OUTPUT.read_text() != got:
            print(f"{OUTPUT} is out of date: run python tools/gen_api_md.py")
            sys.exit(1)
        return
    if sys.argv[1:]:
        raise SystemExit(__doc__)
    OUTPUT.write_text(got)


if __name__ == "__main__":
    main()
