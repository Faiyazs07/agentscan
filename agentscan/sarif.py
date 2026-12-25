"""SARIF 2.1.0 output, the format GitHub code scanning ingests."""
from pathlib import Path, PurePosixPath

from . import __version__
from .registry import RULES

SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
INFO_URI = "https://github.com/Faiyazs07/agentscan"
LEVEL = {"high": "error", "medium": "warning", "low": "note"}
# GitHub ranks security alerts by this score (critical >= 9, high >= 7, medium >= 4).
SECURITY_SEVERITY = {"high": "8.0", "medium": "5.0", "low": "2.0"}


def _rule_descriptor(rule):
    return {
        "id": rule.id,
        "name": rule.name,
        "shortDescription": {"text": rule.description},
        "defaultConfiguration": {"level": LEVEL[rule.severity]},
        "helpUri": f"{INFO_URI}#what-it-checks-today",
        "properties": {"tags": ["security"], "security-severity": SECURITY_SEVERITY[rule.severity]},
    }


def _relative_uri(path, root):
    p, r = Path(path).resolve(), Path(root).resolve()
    if r.is_file():
        r = r.parent
    try:
        rel = p.relative_to(r)
    except ValueError:
        rel = p
    return str(PurePosixPath(*rel.parts))


def to_sarif(findings, root="."):
    index = {r.id: i for i, r in enumerate(RULES)}
    results = []
    for f in findings:
        message = f.message + (f": {f.snippet}" if f.snippet else "")
        results.append({
            "ruleId": f.rule_id,
            "ruleIndex": index[f.rule_id],
            "level": LEVEL[f.severity],
            "message": {"text": message},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": _relative_uri(f.path, root), "uriBaseId": "%SRCROOT%"},
                    "region": {"startLine": f.line, "startColumn": f.column},
                }
            }],
        })
    return {
        "$schema": SCHEMA,
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": "agentscan",
                "version": __version__,
                "informationUri": INFO_URI,
                "rules": [_rule_descriptor(r) for r in RULES],
            }},
            "results": results,
        }],
    }
