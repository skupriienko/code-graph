#![forbid(unsafe_code)]

use std::collections::{BTreeMap, BTreeSet, HashMap};

pub const VERSION: &str = env!("CARGO_PKG_VERSION");

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SymbolDef {
    pub name: String,
    pub file: String,
    pub line: usize,
    pub kind: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SymbolRef {
    pub name: String,
    pub file: String,
    pub line: usize,
    pub caller: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ScanOutput {
    pub definitions: Vec<SymbolDef>,
    pub references: Vec<SymbolRef>,
    pub imports: Vec<String>,
}

const PY_KEYWORDS: &[&str] = &[
    "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class",
    "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global",
    "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
    "try", "while", "with", "yield",
];

fn is_ident_start(b: u8) -> bool {
    b.is_ascii_alphabetic() || b == b'_'
}

fn is_ident_continue(b: u8) -> bool {
    b.is_ascii_alphanumeric() || b == b'_'
}

fn strip_comments_and_strings(line: &str, in_triple: &mut Option<&'static str>) -> String {
    let bytes = line.as_bytes();
    let mut out = String::with_capacity(line.len());
    let mut i = 0;
    while i < bytes.len() {
        if let Some(delim) = *in_triple {
            let db = delim.as_bytes();
            if i + 3 <= bytes.len() && &bytes[i..i + 3] == db {
                *in_triple = None;
                out.push_str("   ");
                i += 3;
            } else {
                out.push(' ');
                i += 1;
            }
            continue;
        }
        if bytes[i] == b'#' {
            break;
        }
        if i + 3 <= bytes.len() && (&bytes[i..i + 3] == b"\"\"\"" || &bytes[i..i + 3] == b"'''") {
            let delim = if &bytes[i..i + 3] == b"\"\"\"" {
                "\"\"\""
            } else {
                "'''"
            };
            *in_triple = Some(delim);
            out.push_str("   ");
            i += 3;
            continue;
        }
        if bytes[i] == b'"' || bytes[i] == b'\'' {
            let q = bytes[i];
            out.push(' ');
            i += 1;
            while i < bytes.len() {
                if bytes[i] == b'\\' {
                    out.push(' ');
                    i += 2;
                    continue;
                }
                if bytes[i] == q {
                    out.push(' ');
                    i += 1;
                    break;
                }
                out.push(' ');
                i += 1;
            }
            continue;
        }
        out.push(bytes[i] as char);
        i += 1;
    }
    out
}

/// Indentation-stack Python symbol, lexical scope, import, and call scanner.
pub fn scan_python_source(rel_path: &str, source: &str) -> ScanOutput {
    let mut definitions = Vec::new();
    let mut references = Vec::new();
    let mut imports_set = BTreeSet::new();
    // Stack of (indent, is_func, name)
    let mut scope_stack: Vec<(usize, bool, String)> = Vec::new();
    let mut in_triple: Option<&'static str> = None;

    for (idx, raw_line) in source.lines().enumerate() {
        let lineno = idx + 1;
        let cleaned = strip_comments_and_strings(raw_line, &mut in_triple);
        let trimmed = cleaned.trim();
        if trimmed.is_empty() {
            continue;
        }

        let indent = raw_line.bytes().take_while(|b| *b == b' ' || *b == b'\t').count();
        while let Some((top_indent, _, _)) = scope_stack.last() {
            if indent <= *top_indent {
                scope_stack.pop();
            } else {
                break;
            }
        }

        let mut is_def_line = false;
        let mut def_name_opt: Option<String> = None;
        if let Some(rest) = trimmed.strip_prefix("async def ") {
            if let Some(name) = rest.split(|c: char| !c.is_ascii_alphanumeric() && c != '_').next() {
                if !name.is_empty() {
                    definitions.push(SymbolDef {
                        name: name.to_string(),
                        file: rel_path.to_string(),
                        line: lineno,
                        kind: "AsyncFunctionDef".to_string(),
                    });
                    scope_stack.push((indent, true, name.to_string()));
                    is_def_line = true;
                    def_name_opt = Some(name.to_string());
                }
            }
        } else if let Some(rest) = trimmed.strip_prefix("def ") {
            if let Some(name) = rest.split(|c: char| !c.is_ascii_alphanumeric() && c != '_').next() {
                if !name.is_empty() {
                    definitions.push(SymbolDef {
                        name: name.to_string(),
                        file: rel_path.to_string(),
                        line: lineno,
                        kind: "FunctionDef".to_string(),
                    });
                    scope_stack.push((indent, true, name.to_string()));
                    is_def_line = true;
                    def_name_opt = Some(name.to_string());
                }
            }
        } else if let Some(rest) = trimmed.strip_prefix("class ") {
            if let Some(name) = rest.split(|c: char| !c.is_ascii_alphanumeric() && c != '_').next() {
                if !name.is_empty() {
                    definitions.push(SymbolDef {
                        name: name.to_string(),
                        file: rel_path.to_string(),
                        line: lineno,
                        kind: "ClassDef".to_string(),
                    });
                    scope_stack.push((indent, false, name.to_string()));
                    is_def_line = true;
                    def_name_opt = Some(name.to_string());
                }
            }
        } else if let Some(rest) = trimmed.strip_prefix("import ") {
            for part in rest.split(',') {
                let mod_name = part.trim().split_whitespace().next().unwrap_or("");
                if !mod_name.is_empty() {
                    imports_set.insert(mod_name.to_string());
                }
            }
            continue;
        } else if let Some(rest) = trimmed.strip_prefix("from ") {
            if let Some((mod_part, _)) = rest.split_once(" import ") {
                let mod_name = mod_part.trim().trim_start_matches('.');
                if !mod_name.is_empty() {
                    imports_set.insert(mod_name.to_string());
                }
            }
            continue;
        }

        let current_func = scope_stack
            .iter()
            .rev()
            .find(|(_, is_f, _)| *is_f)
            .map(|(_, _, n)| n.clone());

        let cb = cleaned.as_bytes();
        let mut i = 0;
        let mut skipped_def_name = !is_def_line;
        while i < cb.len() {
            if is_ident_start(cb[i]) {
                let start = i;
                i += 1;
                while i < cb.len() && is_ident_continue(cb[i]) {
                    i += 1;
                }
                let ident = &cleaned[start..i];
                if !PY_KEYWORDS.contains(&ident) {
                    if !skipped_def_name && def_name_opt.as_deref() == Some(ident) {
                        skipped_def_name = true;
                        continue;
                    }
                    let caller = match &current_func {
                        Some(f) if f != ident => Some(f.clone()),
                        _ => None,
                    };
                    references.push(SymbolRef {
                        name: ident.to_string(),
                        file: rel_path.to_string(),
                        line: lineno,
                        caller,
                    });
                }
            } else {
                i += 1;
            }
        }
    }

    ScanOutput {
        definitions,
        references,
        imports: imports_set.into_iter().collect(),
    }
}

/// Compressed Sparse Row (CSR) blast-radius index.
pub struct CsrGraph {
    symbol_to_id: HashMap<String, usize>,
    offsets: Vec<usize>,
    edge_files: Vec<String>,
    edge_lines: Vec<usize>,
    edge_callers: Vec<Option<String>>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CsrImpact {
    pub total_usages: usize,
    pub affected_files: Vec<String>,
    pub direct_callers: Vec<String>,
}

impl CsrGraph {
    pub fn from_references(refs: &[SymbolRef]) -> Self {
        let mut grouped: BTreeMap<String, Vec<&SymbolRef>> = BTreeMap::new();
        for r in refs {
            grouped.entry(r.name.clone()).or_default().push(r);
        }

        let mut symbol_to_id = HashMap::with_capacity(grouped.len());
        let mut offsets = Vec::with_capacity(grouped.len() + 1);
        let mut edge_files = Vec::with_capacity(refs.len());
        let mut edge_lines = Vec::with_capacity(refs.len());
        let mut edge_callers = Vec::with_capacity(refs.len());

        offsets.push(0);
        for (idx, (sym, list)) in grouped.into_iter().enumerate() {
            symbol_to_id.insert(sym, idx);
            for r in list {
                edge_files.push(r.file.clone());
                edge_lines.push(r.line);
                edge_callers.push(r.caller.clone());
            }
            offsets.push(edge_files.len());
        }

        Self {
            symbol_to_id,
            offsets,
            edge_files,
            edge_lines,
            edge_callers,
        }
    }

    pub fn impact(&self, symbol: &str) -> CsrImpact {
        let Some(&id) = self.symbol_to_id.get(symbol) else {
            return CsrImpact {
                total_usages: 0,
                affected_files: Vec::new(),
                direct_callers: Vec::new(),
            };
        };
        let start = self.offsets[id];
        let end = self.offsets[id + 1];
        let mut files = BTreeSet::new();
        let mut callers = BTreeSet::new();
        for i in start..end {
            files.insert(self.edge_files[i].clone());
            if let Some(c) = &self.edge_callers[i] {
                callers.insert(c.clone());
            }
            let _ = self.edge_lines[i];
        }
        CsrImpact {
            total_usages: end - start,
            affected_files: files.into_iter().collect(),
            direct_callers: callers.into_iter().collect(),
        }
    }
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                out.push_str(&format!("\\u{:04x}", c as u32));
            }
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

pub fn handle_worker_request(payload: &str) -> String {
    if payload == "PING" {
        return format!("{{\"ok\":true,\"version\":{}}}", json_escape(VERSION));
    }
    if let Some(rest) = payload.strip_prefix("SCAN\n") {
        if let Some((rel_path, source)) = rest.split_once('\n') {
            let scan = scan_python_source(rel_path, source);
            let defs_json: Vec<String> = scan
                .definitions
                .iter()
                .map(|d| {
                    format!(
                        "{{\"name\":{},\"file\":{},\"line\":{},\"type\":{}}}",
                        json_escape(&d.name),
                        json_escape(&d.file),
                        d.line,
                        json_escape(&d.kind)
                    )
                })
                .collect();
            let refs_json: Vec<String> = scan
                .references
                .iter()
                .map(|r| {
                    let caller_json = match &r.caller {
                        Some(c) => json_escape(c),
                        None => "null".to_string(),
                    };
                    format!(
                        "{{\"name\":{},\"file\":{},\"line\":{},\"caller\":{}}}",
                        json_escape(&r.name),
                        json_escape(&r.file),
                        r.line,
                        caller_json
                    )
                })
                .collect();
            let imports_json: Vec<String> = scan.imports.iter().map(|i| json_escape(i)).collect();
            return format!(
                "{{\"ok\":true,\"definitions\":[{}],\"references\":[{}],\"imports\":[{}]}}",
                defs_json.join(","),
                refs_json.join(","),
                imports_json.join(",")
            );
        }
    }
    if let Some(rest) = payload.strip_prefix("CSR_IMPACT\n") {
        let mut lines = rest.lines();
        if let Some(symbol) = lines.next() {
            let mut refs = Vec::new();
            for ln in lines {
                let mut parts = ln.splitn(4, '\t');
                if let (Some(name), Some(file), Some(line_str), Some(caller)) =
                    (parts.next(), parts.next(), parts.next(), parts.next())
                {
                    let line = line_str.parse::<usize>().unwrap_or(0);
                    let caller_opt = if caller.is_empty() {
                        None
                    } else {
                        Some(caller.to_string())
                    };
                    refs.push(SymbolRef {
                        name: name.to_string(),
                        file: file.to_string(),
                        line,
                        caller: caller_opt,
                    });
                }
            }
            let csr = CsrGraph::from_references(&refs);
            let imp = csr.impact(symbol);
            let files_json: Vec<String> = imp.affected_files.iter().map(|f| json_escape(f)).collect();
            let callers_json: Vec<String> =
                imp.direct_callers.iter().map(|c| json_escape(c)).collect();
            return format!(
                "{{\"ok\":true,\"total_usages\":{},\"affected_files\":[{}],\"direct_callers\":[{}]}}",
                imp.total_usages,
                files_json.join(","),
                callers_json.join(",")
            );
        }
    }
    "{\"ok\":false,\"error\":\"unknown command\"}".to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_indentation_stack_multi_function_attribution() {
        let src = "\
def alpha():
    target()

def beta():
    pass
";
        let out = scan_python_source("mod.py", src);
        assert_eq!(out.definitions.len(), 2);
        let target_refs: Vec<_> = out
            .references
            .iter()
            .filter(|r| r.name == "target")
            .collect();
        assert_eq!(target_refs.len(), 1);
        assert_eq!(target_refs[0].caller.as_deref(), Some("alpha"));
    }

    #[test]
    fn test_attribute_call_and_imports() {
        let src = "\
from pkg.core import Helper
import os

async def run(svc):
    svc.execute_task()
";
        let out = scan_python_source("app.py", src);
        assert!(out.imports.contains(&"pkg.core".to_string()));
        assert!(out.imports.contains(&"os".to_string()));
        assert!(out
            .references
            .iter()
            .any(|r| r.name == "execute_task" && r.caller.as_deref() == Some("run")));
    }

    #[test]
    fn test_csr_blast_radius() {
        let refs = vec![
            SymbolRef {
                name: "target".to_string(),
                file: "a.py".to_string(),
                line: 10,
                caller: Some("fn_a".to_string()),
            },
            SymbolRef {
                name: "target".to_string(),
                file: "b.py".to_string(),
                line: 20,
                caller: Some("fn_b".to_string()),
            },
            SymbolRef {
                name: "other".to_string(),
                file: "c.py".to_string(),
                line: 5,
                caller: None,
            },
        ];
        let csr = CsrGraph::from_references(&refs);
        let imp = csr.impact("target");
        assert_eq!(imp.total_usages, 2);
        assert_eq!(imp.affected_files, vec!["a.py", "b.py"]);
        assert_eq!(imp.direct_callers, vec!["fn_a", "fn_b"]);
    }

    #[test]
    fn test_worker_protocol_roundtrip() {
        let ping = handle_worker_request("PING");
        assert!(ping.contains("\"ok\":true"));
        let scan = handle_worker_request("SCAN\na.py\ndef f():\n    g()\n");
        assert!(scan.contains("\"name\":\"f\""));
        assert!(scan.contains("\"caller\":\"f\""));
    }
}
