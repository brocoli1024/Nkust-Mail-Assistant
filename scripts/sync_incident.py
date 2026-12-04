import hashlib
import json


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
