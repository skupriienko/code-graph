# code-graph — Architecture

`code-graph` builds a deterministic lexical-scope AST dependency graph for Python (`.py`) repositories with symlink boundary protection and an optional pure-safe Rust CSR scanner.

## System Topology

```text
root_dir (*.py)
  -> Symlink & Inode Guard (relative_to(root_dir) + st_ino cycle tracking)
  -> Dual Scanner Backend:
       - Python: recursive ast.NodeVisitor with explicit func_stack
       - Rust (code-graph-rs): #![forbid(unsafe_code)], zero external crates, CsrGraph index
  -> ImpactResult / blast_radius() / file_summary()
  -> CLI (`code-graph impact` / `code-graph summary`)
```

## Key Design Decisions

1. **Explicit `func_stack` over `ast.walk()`:** Ensures calls inside nested or sequential functions map to their true enclosing lexical scope instead of BFS visitation order.
2. **Symlink & Inode Defense:** Verifies `relative_to(root_dir)` on resolved paths and tracks `st_ino` to prevent escaping or cyclic symlink traversal.
3. **Pure-Safe Rust Acceleration with 1:1 Fallback:** `code-graph-rs` compiles with `#![forbid(unsafe_code)]` and zero external crates using a Compressed Sparse Row (`CsrGraph`) index, falling back identically to pure Python when the binary is absent.

## Failure Modes & Mitigations (FMEA)

| Failure Mode | Impact | Mitigation |
| :--- | :--- | :--- |
| Escaping or cyclic symlinks | Infinite loop or out-of-root read | `relative_to(root_dir)` check + `st_ino` visited set |
| Nested/sequential function misattribution | Wrong caller reported in blast radius | Recursive `ast.NodeVisitor` with explicit `func_stack` |
| Rust worker unavailable | Runtime error | Automatic 1:1 pure-Python fallback |
| Dynamic `eval`/`getattr` dispatch | Unresolved runtime edges | Documented in `When NOT to Use` |

See also: [spec.md](spec.md), [ARCHITECTURE_AND_RATIONALE.md](ARCHITECTURE_AND_RATIONALE.md), and [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md).

# Architecture: code-graph

This document defines the dual-plane architecture, data flow, parity contract, operational invariants, and AIAG-VDA Failure Mode and Effects Analysis (FMEA) for `code-graph`.

## 1. System Overview

`code-graph` separates deterministic control-plane orchestration (zero-runtime-dependency Python `>=3.10`) from optional hot-path data-plane execution (Pure Safe Rust `#![forbid(unsafe_code)]` with exact pure-Python fallback).

## 2. End-to-End Pipeline

```text
  Caller (CLI / Python API / Stdio MCP)
                 |
                 v
  [Stage 1] Input Validation & Canonical Normalization
                 |     - Strict type/schema validation
                 |     - Control-byte & path-traversal guards
                 v
  [Stage 2] Deterministic Core Engine
                 |---> Optional Pure Safe Rust Worker (#![forbid(unsafe_code)])
                 |---> Pure-Python Reference Fallback (1:1 parity)
                 v
  [Stage 3] Structured Output & Verification Receipt
                 |     - Deterministic JSON ordering
                 |     - Reproducible exit codes (0 pass / non-zero fail)
                 v
  Downstream CI/CD Gate, Agent Harness, or Operator
```

## 3. Dual-Plane Parity Contract

1. **Zero mandatory runtime dependencies:** `pyproject.toml` keeps `dependencies = []` on the Python control plane.
2. **Bit-for-bit fallback parity:** Whenever a Rust worker binary is absent or disabled, the pure-Python fallback returns semantically identical results for shared golden fixtures.
3. **Fail-closed safety:** Invalid inputs, malformed payloads, or out-of-range parameters raise explicit typed errors or return non-zero exit codes rather than silently degrading.

## 4. Verification Pyramid

| Tier | Scope | Guarantee |
| :--- | :--- | :--- |
| Unit | Core functions, parsers, validators | Deterministic edge-case correctness |
| Integration | CLI, API, MCP, and fallback paths | End-to-end contract parity |
| Property | Randomized valid/invalid inputs | Idempotence & invariant preservation |
| Security / Fuzz | Malformed / hostile inputs | Zero unhandled crashes or injections |
| Documentation | `README.md` + `docs/*.md` | Reader-first accuracy & zero drift |

## 5. AIAG-VDA Failure Mode & Effects Analysis (FMEA)

| Failure Mode | Potential Effect | Root Cause | Severity | Mitigation | Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Malformed input payload | Incorrect verdict or crash | Missing boundary check | High | Strict schema & type validation | Unit + fuzz tests |
| Rust/Python plane drift | Divergent outputs | Unsynced edit in one plane | High | Shared golden-fixture parity tests | CI parity gate |
| Worker binary missing | Slightly higher latency | Release crate not built | Low | Automatic pure-Python fallback | Fallback test |
| Unbounded input size | Memory/CPU exhaustion | No ceiling on input | High | Explicit size limits & timeouts | Stress/edge test |
| Non-deterministic ordering | Flaky CI receipts | Unsorted dicts/sets | Medium | Canonical sorted-key serialization | Property test |
| Doc/API drift | Operator misuse | Undocumented flag change | Medium | Automated doc quality audit | `audit_doc_quality.py` |

## 6. Operational Constraints

- Local-first, offline-safe execution with no mandatory external SaaS calls.
- Explicit exit codes and JSON output modes for CI/CD integration.
- No `unsafe` Rust blocks and no hidden global mutable state.

## 7. Related Documentation

- [README](../README.md)
- [Competitive Research](COMPETITIVE_RESEARCH.md)
