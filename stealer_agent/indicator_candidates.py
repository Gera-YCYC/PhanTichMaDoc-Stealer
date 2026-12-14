"""Conservative report vocabulary from already bounded, projected code excerpts.

This is a lexical display constraint, not a malware parser or a dataflow proof.
It never reads samples, evaluates strings, resolves DNS or accesses a network.
Unsupported escaping/interpolation/concatenation yields no candidate.
"""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

DOMAIN = re.compile(r'(?=.{4,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}\Z')
NETWORK = re.compile(
    r'(?:\b(?:[A-Za-z_]\w*[_])?(?:host|hostname|server|endpoint|url|webhook|telegram|c2|gate)\s*=\s*'
    r'|\b(?:SMTP|SMTP_SSL|SmtpClient|requests\.post|urlopen|Request)\s*\(\s*)$',
    re.I,
)
DISCORD_WEBHOOK = re.compile(
    r'^(https?://(?:(?:ptb|canary)\.)?discord(?:app)?\.com/api/webhooks/\d{16,22}/)[A-Za-z0-9_-]{20,}$',
    re.I,
)
TELEGRAM_BOT_API = re.compile(
    r'^(https?://api\.telegram\.org/bot)\d{8,12}:[A-Za-z0-9_-]{25,}(?:/[A-Za-z0-9_]+)?$',
    re.I,
)
PRIVATE = re.compile(r'password|passwd|secret|token|credential|username|api_key|sender|recipient|email', re.I)
DECORATIVE_FIELD = re.compile(
    r'''(?:["'](?:avatar_url|icon_url|thumbnail_url|image_url)["']\s*[,=:]|\b(?:avatar_?url|icon_?url|thumbnail_?url|image_?url)\s*=)\s*(?:\((?:object|string)\)\s*)?$''',
    re.I)


def source_expression(value):
    return bool(re.match(r'^\s*(?:[A-Za-z_]\w*\s*\+|(?:f|fr|rf)[\"\']|[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\s*\()', value))


def quoted_literals(line):
    """Return exact, unescaped whole literals and their preceding source text."""
    i = 0
    while i < len(line):
        if line[i] == '#' or line[i:i+2] in ('//', '/*'):
            break
        if line[i] not in ('"', "'"):
            i += 1
            continue
        start, quote = i, line[i]
        i += 1
        escaped = False
        while i < len(line) and line[i] != quote:
            if line[i] == '\\':
                escaped = True
                i += 2
            else:
                i += 1
        if i >= len(line):
            break
        value, prefix, suffix = line[start+1:i], line[:start], line[i+1:]
        i += 1
        dynamic = bool(prefix and (prefix[-1].isalnum() or prefix[-1] in '_@$'))
        if escaped or dynamic or prefix.rstrip().endswith('+') or suffix.lstrip().startswith('+'):
            continue
        if 1 <= len(value) <= 500 and not any(c in value for c in '{}<>[]\\'):
            yield value, prefix


def candidates(references):
    """Only HTTP(S) literals or network-context host/IP literals, at most 16.

Filenames, path templates, credentials, URL userinfo/query/fragment and decoded
or assembled indicators remain outside this narrow vocabulary. Missing does
not mean benign. A returned value is still only a static candidate.
"""
    result = []
    for ref in references:
        text = ref['quote']
        if len(text) > 4800 or '\"\"\"' in text or "'''" in text or '/*' in text or '*/' in text:
            continue
        for offset, line in enumerate(text.splitlines()):
            for value, prefix in quoted_literals(line):
                if '__PRIVATE_LITERAL_' in value or PRIVATE.search(prefix) or DECORATIVE_FIELD.search(prefix):
                    continue
                kind = None
                if value.lower().startswith(('http://', 'https://')):
                    try:
                        url = urlsplit(value)
                        port = url.port  # validates malformed ports without network access
                        if url.hostname and not (url.username or url.password or url.query or url.fragment) and not re.search(r'\s', value):
                            webhook_match = DISCORD_WEBHOOK.fullmatch(value)
                            telegram_match = TELEGRAM_BOT_API.fullmatch(value)
                            if webhook_match:
                                # Emit only the non-secret webhook prefix so secret tokens never leak into reports.
                                value = webhook_match.group(1)
                                kind = 'webhook'
                            elif telegram_match:
                                value = telegram_match.group(1)
                                kind = 'telegram_api'
                            else:
                                kind = 'url'
                    except ValueError:
                        continue
                elif NETWORK.search(prefix):
                    if DOMAIN.fullmatch(value):
                        kind = 'hostname'
                    else:
                        try:
                            ipaddress.ip_address(value)
                            kind = 'ip'
                        except ValueError:
                            pass
                if kind and value not in {r['value'] for r in result}:
                    result.append({'value': value, 'kind': kind, 'evidence_id': ref['evidence_id'],
                                   'line': ref['line'] + offset, 'status': 'static_candidate_only'})
                if len(result) >= 16:
                    return result
    return result
