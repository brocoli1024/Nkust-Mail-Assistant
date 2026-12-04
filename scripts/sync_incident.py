"""Public Actions logs must never contain raw exceptions, SQL or response bodies."""
import hashlib
import json
import re
import traceback
from pathlib import Path


def diagnostic(error):
    chain = []
    while error is not None and len(chain) < 4:
        frames = traceback.extract_tb(error.__traceback__)
        item = {'type': type(error).__name__}
        if frames:
            frame = frames[-1]
            item['location'] = f'{Path(frame.filename).name}:{frame.lineno}:{frame.name}'
        state = getattr(error, 'sqlstate', None) or getattr(error, 'pgcode', None)
        if isinstance(state, str) and re.fullmatch('[A-Z0-9]{5}', state):
            item['sqlstate'] = state
        for name, value in [('errno', getattr(error, 'errno', None)),
                            ('http', getattr(getattr(error, 'response', None), 'status_code', None))]:
            if type(value) is int:
                item[name] = value
        # Connection failures often lack SQLSTATE. Only emit fixed categories.
        message = str(error).lower()
        for hint in ('quota', 'compute time', 'too many connections', 'password authentication',
                     'connection refused', 'timed out', 'name resolution', 'disk space', 'suspended'):
            if hint in message:
                item['category'] = hint
                break
        chain.append(item)
        error = error.__cause__ or getattr(error, 'orig', None) or error.__context__
    return chain


def signature(results, warnings, outputs):
    failures = {}
    for stage, status in results.items():
        if not status or stage in warnings:
            continue
        try:
            report = json.loads(outputs[stage].splitlines()[0])
            codes = sorted({row['error_code'] for row in report.get('failures', [])})
            if not codes and not report.get('error_code') and not report.get('diagnostic'):
                return 'unknown'
            failures[stage] = [report.get('error_code'), codes, report.get('diagnostic'),
                               report.get('http_status')]
        except (KeyError, IndexError, ValueError, AttributeError, TypeError):
            return 'unknown'
    if not failures:
        return 'ok'
    return hashlib.sha256(json.dumps(failures, sort_keys=True).encode()).hexdigest()
