#!/usr/bin/env python3
"""
Day 25: Packaging & Distribution - The Real Workflow

Focus: A single file that does what you'd actually do to ship a Python package.
Scaffold -> test -> build -> check -> install -> smoke test -> version bump.

Usage:
  python Day25.py init mypkg # scaffold new package
  python Day25.py build # build wheel + sdist in dist/
  python Day25.py check # twine check dist/*
  python Day25.py install # install to temp venv and run smoke test
  python Day25.py bump patch # bump version: major|minor|patch
  python Day25.py all mypkg # do init->build->check->install in one go

Requires: Python 3.9+, pip. Installs 'build' and 'twine' into temp venvs as needed.
No external deps for the script itself.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import textwrap
import venv
from pathlib import Path

HERE = Path.cwd()
SRC = HERE / "src"
DIST = HERE / "dist"
PYPROJECT = HERE / "pyproject.toml"

def run(cmd, cwd=None, quiet=False):
    if not quiet:
        print(f"$ {' '.join(map(str, cmd))}")
    res = subprocess.run(cmd, cwd=cwd, capture_output=quiet, text=True)
    if res.returncode!= 0:
        if quiet: print(res.stderr)
        sys.exit(res.returncode)
    return res

def venv_python(venv_path: Path) -> Path:
    return venv_path / "bin" / "python" if os.name!= "nt" else venv_path / "Scripts" / "python.exe"

def cmd_init(name: str):
    if PYPROJECT.exists():
        print("pyproject.toml already exists. Aborting init.")
        sys.exit(1)

    pkg_dir = SRC / name
    tests_dir = HERE / "tests"
    pkg_dir.mkdir(parents=True)
    tests_dir.mkdir(parents=True)

    PYPROJECT.write_text(textwrap.dedent(f"""\
        [build-system]
        requires = ["setuptools>=61.0", "wheel"]
        build-backend = "setuptools.build_meta"

        [project]
        name = "{name}"
        version = "0.1.0"
        description = "Package created by Day25.py"
        authors = [{{name = "You", email = "you@example.com"}}]
        readme = "README.md"
        license = {{text = "MIT"}}
        requires-python = ">=3.9"
        classifiers = [
            "Programming Language :: Python :: 3",
            "License :: OSI Approved :: MIT License",
        ]

        [project.scripts]
        {name} = "{name}.cli:main"

        [project.urls]
        Homepage = "https://github.com/you/{name}"

        [tool.setuptools]
        package-dir = {{"": "src"}}

        [tool.setuptools.packages.find]
        where = ["src"]

        [tool.pytest.ini_options]
        testpaths = ["tests"]
    """))

    (HERE / "README.md").write_text(f"# {name}\n\nInstall: `pip install {name}`\n\nRun: `{name} world`\n")
    (HERE / ".gitignore").write_text("__pycache__/\n*.pyc\ndist/\nbuild/\n*.egg-info/\n.venv/\n")
    (pkg_dir / "__init__.py").write_text(f'__version__ = "0.1.0"\n\ndef hello(n="world"):\n return f"Hello {{n}}"\n')
    (pkg_dir / "cli.py").write_text(textwrap.dedent("""\
        import argparse
        from. import hello, __version__

        def main():
            p = argparse.ArgumentParser(prog=__package__)
            p.add_argument("name", nargs="?", default="world")
            p.add_argument("-v", "--version", action="version", version=__version__)
            args = p.parse_args()
            print(hello(args.name))

        if __name__ == "__main__":
            main()
    """))
    (tests_dir / "test_basic.py").write_text(textwrap.dedent(f"""\
        from {name} import hello, __version__

        def test_hello():
            assert hello("test") == "Hello test"

        def test_version():
            assert __version__ == "0.1.0"
    """))
    print(f"Initialized {name}. Run: python Day25.py build")

def cmd_build():
    if not PYPROJECT.exists():
        print("No pyproject.toml. Run `python Day25.py init <name>` first.")
        sys.exit(1)

    with_venv(lambda py: run([str(py), "-m", "pip", "install", "build"]) or
                        run([str(py), "-m", "build"]), "build")
    print(f"Artifacts in {DIST}/")

def cmd_check():
    if not DIST.exists() or not any(DIST.iterdir()):
        print("No dist/. Run `python Day25.py build` first.")
        sys.exit(1)
    with_venv(lambda py: run([str(py), "-m", "pip", "install", "twine"]) or
                        run([str(py), "-m", "twine", "check", "dist/*"]), "twine-check")

def cmd_install():
    wheels = list(DIST.glob("*.whl"))
    if not wheels:
        print("No wheel in dist/. Run `python Day25.py build` first.")
        sys.exit(1)
    wheel = max(wheels, key=lambda p: p.stat().st_mtime) # latest

    with_venv(lambda py: run([str(py), "-m", "pip", "install", str(wheel)]) or
                        smoke_test(py), "install-test")

def smoke_test(py: Path):
    name = get_pkg_name()
    script = "Scripts" if os.name == "nt" else "bin"
    exe = py.parent / script / name
    print("Running smoke test...")
    run([str(exe), "from-wheel"])

    # verify metadata
    code = textwrap.dedent(f"""
    import importlib.metadata as md
    d = md.distribution('{name}')
    print('Installed:', d.metadata['Name'], d.version)
    eps = [ep for ep in md.entry_points().select(group='console_scripts') if ep.name=='{name}']
    print('Entry point OK:', bool(eps))
    """)
    run([str(py), "-c", code])

def cmd_bump(level: str):
    if level not in {"major", "minor", "patch"}:
        print("level must be major|minor|patch")
        sys.exit(1)

    text = PYPROJECT.read_text()
    m = re.search(r'version = "(\d+)\.(\d+)\.(\d+)"', text)
    if not m:
        print("Could not find version in pyproject.toml")
        sys.exit(1)

    major, minor, patch = map(int, m.groups())
    if level == "major": major, minor, patch = major + 1, 0, 0
    elif level == "minor": minor, patch = minor + 1, 0
    else: patch += 1

    new = f'{major}.{minor}.{patch}'
    new_text = re.sub(r'version = "\d+\.\d+\.\d+"', f'version = "{new}"', text, 1)
    PYPROJECT.write_text(new_text)

    # also bump __init__.py
    for init in SRC.glob("*/__init__.py"):
        t = init.read_text()
        init.write_text(re.sub(r'__version__ = "\d+\.\d+\.\d+"', f'__version__ = "{new}"', t))

    print(f"Bumped to {new}")

def cmd_all(name: str):
    cmd_init(name)
    cmd_build()
    cmd_check()
    cmd_install()

def with_venv(fn, label: str):
    vdir = HERE / f".venv-{label}"
    if vdir.exists(): shutil.rmtree(vdir)
    print(f"Creating temp venv for {label}...")
    venv.create(vdir, with_pip=True)
    py = venv_python(vdir)
    run([str(py), "-m", "pip", "install", "--upgrade", "pip"], quiet=True)
    try:
        fn(py)
    finally:
        shutil.rmtree(vdir, ignore_errors=True)

def get_pkg_name() -> str:
    m = re.search(r'name = "([^"]+)"', PYPROJECT.read_text())
    if not m: sys.exit("Can't find package name in pyproject.toml")
    return m.group(1)

def main():
    p = argparse.ArgumentParser(description="Day 25 packaging workflow")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="scaffold package")
    s.add_argument("name")

    sub.add_parser("build", help="build sdist and wheel")
    sub.add_parser("check", help="twine check dist/*")
    sub.add_parser("install", help="install wheel to temp venv + smoke test")

    s = sub.add_parser("bump", help="bump version")
    s.add_argument("level", choices=["major", "minor", "patch"])

    s = sub.add_parser("all", help="init+build+check+install")
    s.add_argument("name")

    args = p.parse_args()

    if args.cmd == "init": cmd_init(args.name)
    elif args.cmd == "build": cmd_build()
    elif args.cmd == "check": cmd_check()
    elif args.cmd == "install": cmd_install()
    elif args.cmd == "bump": cmd_bump(args.level)
    elif args.cmd == "all": cmd_all(args.name)

if __name__ == "__main__":
    main()