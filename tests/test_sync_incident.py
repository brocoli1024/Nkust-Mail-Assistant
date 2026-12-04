import json
from app.diagnostic import diagnostic
from scripts.sync_incident import signature


def test_safe_chain():
    try:
        raise TimeoutError(110, 'private password')
    except TimeoutError as cause:
        error = RuntimeError('private SQL')
        error.__cause__ = cause
        detail = diagnostic(error)
    assert 'private' not in json.dumps(detail)
    assert detail[-1]['type'] == 'TimeoutError'
    assert detail[-1]['errno'] == 110
    assert detail[-1]['location']


def test_grouping():
    def key(code, count):
        return signature({'feed': 1}, [], {'feed': json.dumps(dict(error_code=code, failed=count))})
    assert key('A', 1) == key('A', 2) != key('B', 1)
    assert signature({'feed': 0}, [], {}) == 'ok'
    assert signature({'feed': 1}, [], {}) == 'unknown'


def test_actions_records_failure_without_exposing_details(tmp_path, monkeypatch):
    from subprocess import CompletedProcess
    from scripts.refresh_public_sources import main

    output = tmp_path / 'output'
    monkeypatch.setenv('GITHUB_OUTPUT', str(output))
    monkeypatch.setenv('GITHUB_STEP_SUMMARY', str(tmp_path / 'summary'))
    for name in ('NKUST_OFFICE_DISCOVERY_TRIGGER_SECRET', 'NKUST_PUBLIC_ANNOUNCEMENT_ID',
                 'NKUST_PUBLIC_OFFICE_URL'):
        monkeypatch.delenv(name, raising=False)

    def run(args, **kwargs):
        if 'sync' in args:
            return CompletedProcess(args, 1, '{"error_code":"PUBLIC_MIGRATION_REQUIRED"}', '')
        return CompletedProcess(args, 0, '{}', '')

    assert main(run=run) == 1
    name, key = output.read_text().strip().split('=')
    assert name == 'incident' and len(key) == 64 and int(key, 16)
    assert '| feed | failure |' in (tmp_path / 'summary').read_text()
