"""lint.py - what the study may not keep: code that nothing reads (docs/CONVENTIONS.md: one place for each thing, no old code).

`dlmap check` runs it over the Python of the map tool and fails on any of:

    dead function    a function or class that no code names, in any file of the tool
    unused import    an import that its file never uses
    unused constant  a name assigned at the top of a file that no file reads
    unused local     a plain assignment inside a function whose name is never read there, or a tuple assignment none of whose names is read (a name that begins with _ is meant to be unused)
    dead branch      `if False:`, `if True:`, `x if False else y`, `x if True else y`
    twin             the same name defined at the top of two files (a `run` or a `main` is the entry of its file and may repeat)
"""
import ast
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRIES = ("run", "main")          # the entry of a module (carve, checks, sight, plan), called from outside the tool too, and of a script (dlmap, shots)


def _files(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.endswith(".py")]
        else:
            out.append(p)
    return out


def lint(paths=None, users=()):
    """Returns the list of what is wrong, as 'file:line: what'. `users`: folders whose code may name what is defined here and is not looked at itself (the art made by hand)."""
    files = _files(paths or [HERE])
    trees = {f: ast.parse(open(f, encoding="utf-8").read(), f) for f in files}
    read = collections.Counter()
    for t in [*trees.values(), *(ast.parse(open(f, encoding="utf-8").read(), f) for f in _files(users))]:
        for n in ast.walk(t):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                read[n.id] += 1
            elif isinstance(n, ast.Attribute):
                read[n.attr] += 1
    bad, tops = [], collections.defaultdict(list)
    for f, t in trees.items():
        name = os.path.basename(f)
        for n in t.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                tops[n.name].append(name)
        for n in ast.walk(t):
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                if read[n.name] == 0 and not n.name.startswith("__") and n.name not in ENTRIES:
                    bad.append("%s:%d: dead function or class %s" % (name, n.lineno, n.name))
            if isinstance(n, ast.FunctionDef):
                stores, loads, unpacks = {}, set(), []
                declared = {name for m in ast.walk(n) if isinstance(m, ast.Global) for name in m.names}      # `global X` in a function is the name of a module, not a local
                for m in ast.walk(n):
                    if isinstance(m, ast.Assign):
                        for tg in m.targets:
                            if isinstance(tg, ast.Name):
                                stores.setdefault(tg.id, m.lineno)
                            elif isinstance(tg, ast.Tuple) and all(isinstance(e, ast.Name) for e in tg.elts):
                                unpacks.append((m.lineno, [e.id for e in tg.elts]))
                    elif isinstance(m, ast.Name) and isinstance(m.ctx, ast.Load):
                        loads.add(m.id)
                for k, line in stores.items():
                    if k not in loads and not k.startswith("_") and k not in declared:
                        bad.append("%s:%d: unused local %s in %s" % (name, line, k, n.name))
                for line, ks in unpacks:
                    if not any(k in loads or k.startswith("_") for k in ks):
                        bad.append("%s:%d: unused unpack %s in %s" % (name, line, ", ".join(ks), n.name))
            if isinstance(n, ast.If) and isinstance(n.test, ast.Constant) and isinstance(n.test.value, bool):
                bad.append("%s:%d: dead branch (if %s)" % (name, n.lineno, n.test.value))
            if isinstance(n, ast.IfExp) and isinstance(n.test, ast.Constant) and isinstance(n.test.value, bool):
                bad.append("%s:%d: dead branch (x if %s else y)" % (name, n.lineno, n.test.value))
        used = {n.id for n in ast.walk(t) if isinstance(n, ast.Name)} | {n.value.id for n in ast.walk(t) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
        for n in ast.walk(t):
            names = []
            if isinstance(n, ast.Import):
                names = [((a.asname or a.name).split(".")[0], n.lineno) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                names = [(a.asname or a.name, n.lineno) for a in n.names]
            for k, line in names:
                if k not in used:
                    bad.append("%s:%d: unused import %s" % (name, line, k))
        for n in t.body:
            if isinstance(n, ast.Assign):
                for tg in n.targets:
                    if isinstance(tg, ast.Name) and read[tg.id] == 0 and not tg.id.startswith("_"):
                        bad.append("%s:%d: unused constant %s" % (name, n.lineno, tg.id))
    for k, where in tops.items():
        if len(where) > 1 and k not in ENTRIES:
            bad.append("%s: twin %s is defined in %s" % (where[0], k, ", ".join(where)))
    return bad


if __name__ == "__main__":
    out = lint(sys.argv[1:] or None)
    print("\n".join(out) if out else "nothing dead")
    sys.exit(1 if out else 0)