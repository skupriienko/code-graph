import time
from pathlib import Path
from code_graph.graph import CodeGraph

def test_stress_blast_radius(tmp_path: Path):
    # Generate 50 files with 20 functions each (1,000 functions)
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    
    for i in range(50):
        code = [f"def worker_{i}_{j}():\n    pass\n" for j in range(20)]
        # Add cross references to a target symbol
        code.append("from module_core import target_critical_func\n")
        code.append(f"def caller_{i}():\n    target_critical_func()\n")
        (src_dir / f"mod_{i}.py").write_text("\n".join(code))
        
    # Core target
    (src_dir / "module_core.py").write_text("def target_critical_func():\n    pass\n")

    t0 = time.perf_counter()
    graph = CodeGraph(src_dir).build()
    t_build = time.perf_counter() - t0

    t1 = time.perf_counter()
    radius = graph.blast_radius("target_critical_func")
    t_query = time.perf_counter() - t1

    assert radius["affected_files_count"] == 50
    assert len(radius["direct_callers"]) == 50
    assert t_build < 2.0, f"Build took {t_build}s (expected <2.0s)"
    assert t_query < 0.05, f"Query took {t_query}s (expected <0.05s)"
