"""Verify citations, not semantic truth. Keep rejected claims for independent scoring."""
from __future__ import annotations

import copy
import re
from jsonschema import Draft202012Validator

from .contracts import ATTACK, REPORT_SCHEMA
from .claim_qualifiers import NOTES, unsupported_detail
from . import copy_source, path_roles
from .indicator_candidates import source_expression
from .module_scope import literal_citations_only, literal_scope
from .operation_assertions import field_arguments


_CRYPTO_CLAIM_RE = re.compile(
    r"\b(?:decrypts?|decryption|aes[-_\s]?gcm|dpapi|unprotects?)\b", re.I
)
_CRYPTO_API_RE = re.compile(
    r"(?:\.(?:decrypt|unprotect)\s*\(|cryptunprotectdata|protecteddata|aesgcm|\baes\b|mode_gcm|bcryptdecrypt|rijndael|fernet)",
    re.I,
)
_NET_CLAIM_RE = re.compile(
    r"\b(?:exfiltrat(?:es?|ion)|uploads?\s+(?:to|the|a)|sends?\s+.*(?:via\s+smtp|to\s+(?:a\s+)?webhook|over\s+http|to\s+telegram))\b",
    re.I,
)
_NET_API_RE = re.compile(
    r"(?:sendmail|smtp|uploadfile|webclient|httpclient|requests\.post|urlopen|webhook|senddocument|sendmessage|sendasync|postasync|http\.client|socket)",
    re.I,
)
_CRED_CLAIM_RE = re.compile(
    r"\b(?:steals?|harvests?|collects?|extracts?)\s+.*(?:browser\s+passwords?|login\s+data|browser\s+credentials?|credit\s+cards?|cookies?)\b",
    re.I,
)
_CRED_SOURCE_RE = re.compile(
    r"(?:login\s*data|local\s*state|web\s*data|cookies|logins|credit_cards|autofill|chrome|edge|opera|brave|firefox|select\s)",
    re.I,
)
_CRED_READ_RE = re.compile(
    r"(?:open\s*\(|\.read\s*\(|copy|connect\s*\(|execute\s*\(|fetchall|readtable|getvalue|getstring)",
    re.I,
)


def _unsupported_behavior_overclaim(claim_text: str, combined_quotes: str) -> str | None:
    """Reject high-risk semantic overclaims whose required API/source is absent from cited quotes."""
    if _CRYPTO_CLAIM_RE.search(claim_text) and not _CRYPTO_API_RE.search(combined_quotes):
        return "behavior_claims_crypto_without_api_in_quote"
    if _NET_CLAIM_RE.search(claim_text) and not _NET_API_RE.search(combined_quotes):
        return "behavior_claims_network_transfer_without_api_in_quote"
    if _CRED_CLAIM_RE.search(claim_text) and not (
        _CRED_SOURCE_RE.search(combined_quotes) and _CRED_READ_RE.search(combined_quotes)
    ):
        return "behavior_claims_credential_collection_without_source_and_read"
    return None


def imports_only(text: str) -> bool:
    """A narrow textual evidence check, not a parser or proof of benignness.

    Reject behavior inferred from a block containing ONLY plain import/using
    declarations. Semicolons with calls, dynamic imports and executable using
    statements deliberately do not match this simple grammar.
    """
    names = r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*'
    alias = names + r'(?:\s+as\s+[A-Za-z_]\w*)?'
    patterns = (rf'import\s+{alias}(?:\s*,\s*{alias})*',
                rf'from\s+\.*(?:{names})?\s+import\s+(?:\*|{alias}(?:\s*,\s*{alias})*)',
                rf'using\s+(?:static\s+)?{names}\s*;',
                rf'using\s+[A-Za-z_]\w*\s*=\s*{names}\s*;')
    rows = [line.strip() for line in text.splitlines() if line.strip() and
            not line.lstrip().startswith(('#', '//'))]
    return bool(rows) and all(any(re.fullmatch(p, row) for p in patterns) for row in rows)


def citation_errors(claim: dict, evidence: dict, sample_sha256: str) -> list[str]:
    """Check the provenance of each quote independently of the interpretation."""
    errors = []
    for ref in claim["evidence"]:
        source = evidence.get(ref["evidence_id"])
        if not source or source.get("status") != "ok" or source.get("sample_sha256") != sample_sha256:
            errors.append("unknown_failed_or_wrong_sample_evidence")
            continue
        line_map = source.get('line_map', {})
        if 'end_line' in ref:
            end = ref['end_line']
            if end < ref['line'] or end - ref['line'] >= 40:
                errors.append('invalid_evidence_range')
                continue
            numbers = range(ref['line'], end + 1)
            if any(n not in line_map for n in numbers):
                errors.append('evidence_range_has_missing_lines')
                continue
            line = '\n'.join(line_map[n] for n in numbers)
            matches = ref['quote'] == line
        else:
            line = line_map.get(ref['line'], '')
            matches = len(ref['quote']) <= 600 and ref['quote'] in line
        if any(marker in line for marker in ('[REDACTED-INJECTION]', '[REDACTED-PRIVATE-FRAGMENT]')) or not matches:
            errors.append("quote_not_found_at_cited_line")
    return errors


def validate_report(raw: dict, evidence: dict, sample_sha256: str, *, check_details=True) -> dict:
    Draft202012Validator(REPORT_SCHEMA).validate(raw)
    accepted, rejected, seen = [], [], set()
    arguments = field_arguments(evidence, sample_sha256)
    argument_ids = []
    scope = literal_scope(evidence, sample_sha256)
    for claim in raw["claims"]:
        errors = []
        if claim["id"] in seen:
            errors.append("duplicate_claim_id")
        seen.add(claim["id"])
        errors.extend(citation_errors(claim, evidence, sample_sha256))
        if claim["kind"] == "ioc":
            if source_expression(claim['value']):
                errors.append('ioc_is_source_expression_not_literal')
            if any(marker in claim['value'] for marker in ('[REDACTED','__PRIVATE_LITERAL_','[PRIVATE_')):
                errors.append('ioc_is_redacted_placeholder_not_indicator')
            if not claim["value"] or not any(claim["value"] in e["quote"] for e in claim["evidence"]):
                errors.append("ioc_value_not_in_quote")
        if claim["kind"] == "attack" and claim["technique_id"] not in ATTACK:
            errors.append("unknown_attack_technique")
        if claim['kind']=='ioc' and claim['technique_id']:
            errors.append('ioc_cannot_double_as_attack_claim')
        if claim['kind'] in ('behavior','attack'):
            code_tools={'decompile_dotnet','decompile_python','disassemble_python','python_ast','decode_python_literals'}
            if not any(evidence.get(ref['evidence_id'],{}).get('tool') in code_tools for ref in claim['evidence']):
                errors.append('behavior_or_attack_requires_code_evidence_not_only_strings_or_ioc')
            if all(imports_only(ref['quote']) for ref in claim['evidence']):
                errors.append('import_declarations_do_not_establish_behavior')
            if scope and not errors and literal_citations_only(claim, evidence):
                errors.append('literal_only_module_supports_data_observation_not_operation')
            if claim['kind'] == 'behavior' and not errors:
                combined_quotes = "\n".join(ref.get("quote", "") for ref in claim["evidence"])
                # A helper name inside a verified call site says nothing about its implementation.
                text = claim["text"]
                if any(text == entry["text"] and claim["evidence"] == entry["evidence"] for entry in arguments):
                    argument_ids.append(claim["id"])
                    text = re.sub(r'call named "[A-Za-z_][A-Za-z0-9_]*"\.', "named call.", text, count=1)
                overclaim = _unsupported_behavior_overclaim(text, combined_quotes)
                if overclaim:
                    errors.append(overclaim)
        if claim['kind']!='ioc' and claim['value']:
            errors.append('value_is_reserved_for_literal_ioc')
        if claim['kind']!='attack' and claim['technique_id']:
            errors.append('technique_id_requires_an_attack_claim')
        detail = unsupported_detail(claim) if check_details and not errors else None
        if detail:
            rejected.append({"claim": claim, "reasons": [detail], "review_note": NOTES[detail]})
        elif check_details and not errors and copy_source.contradicts_copy_source(claim):
            rejected.append({"claim": claim, "reasons": [copy_source.REASON], "review_note": copy_source.NOTE})
        elif check_details and not errors and (conflict := path_roles.file_type_conflict(claim, evidence, sample_sha256)):
            rejected.append({"claim": claim, "reasons": [path_roles.REASON],
                             "review_note": path_roles.explanation(conflict), "path_conflict": conflict})
        elif errors:
            rejected.append({"claim": claim, "reasons": sorted(set(errors))})
        else:
            accepted.append(claim)
    accepted_ids = {c["id"] for c in accepted}
    argument_ids = [key for key in argument_ids if key in accepted_ids]
    refs = raw["verdict_claim_ids"]
    verdict = raw["verdict"]
    reasons = []
    if verdict != "inconclusive" and (not refs or not set(refs) <= accepted_ids):
        verdict = "inconclusive"
        reasons.append("verdict_has_no_verified_claim_references")
    if set(refs).intersection(argument_ids):
        verdict = "inconclusive"
        reasons.append("argument_context_cannot_establish_verdict")
    if rejected:
        # A rejected claim may affect the conclusion; never silently keep it.
        verdict = "inconclusive"
        reasons.append("one_or_more_claims_rejected")
    if verdict != "inconclusive" and not any(c["kind"] == "behavior" and c['id'] in refs for c in accepted):
        verdict = "inconclusive"
        reasons.append("metadata_and_ioc_candidates_do_not_establish_a_verdict")
    result = copy.deepcopy(raw)
    if argument_ids:
        result["argument_context_claim_ids"] = argument_ids
    if scope:
        result["literal_module_scope"] = scope
    result.update(verdict=verdict, proposed_verdict=raw["verdict"], claims=accepted, rejected_claims=rejected,
                  validation_notes=reasons, requires_semantic_review=True,
                  citation_coverage=(len(accepted) / len(raw["claims"]) if raw["claims"] else None),
                  validation_scope="quote/line/source verification only; not semantic truth or measured hallucination")
    if any(source.get('model_projection') for source in evidence.values()):
        result['citation_view'] = 'credential-reduced model projection at original VM line coordinates; not byte-identical raw source'
        result['validation_scope'] = 'quote/line verification against the model projection; original evidence remains private; not semantic truth'
    return result
