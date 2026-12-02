"""Fuzzing harnesses for code_graph (atheris-compatible + >=300 adversarial inputs)."""

from __future__ import annotations

import random

from code_graph.rust_core import scan_python_source, scan_python_source_py

try:
    import atheris  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    atheris = None


def fuzz_one_input(data: bytes) -> None:
    if atheris is not None:
        fdp = atheris.FuzzedDataProvider(data)
        src = fdp.ConsumeUnicodeNoSurrogates(256)
    else:
        src = data.decode("utf-8", errors="ignore")

    py_res = scan_python_source_py("fuzz.py", src)
    assert py_res["ok"] is True
    rs_res = scan_python_source("fuzz.py", src, use_rust=False)
    assert rs_res["ok"] is True


def test_adversarial_fuzz_corpus_320_inputs() -> None:
    rng = random.Random(42)
    samples = [
        b"",
        b"def f(",
        b"class :\n    pass",
        b"def a():\n\t# comment\n    '''str'''\n    b()",
        b"\x00\xff\xfe\xfd",
        b"async def x():\n    await y.z()",
    ]
    for _ in range(320):
        length = rng.randint(0, 128)
        payload = bytes(rng.randint(0, 255) for _ in range(length))
        fuzz_one_input(payload)
    for s in samples:
        fuzz_one_input(s)
