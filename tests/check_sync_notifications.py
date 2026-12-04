"""Exercise the actual workflow shell with a local stand-in for GitHub."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import yaml

workflow = Path(__file__).resolve().parents[1] / '.github/workflows/public-announcements.yml'
steps = yaml.safe_load(workflow.read_text(encoding='utf8'))['jobs']['sync']['steps']
script = next(step['run'] for step in steps if step.get('id') == 'compare')
key = 'a' * 64
mock = """
gh() {
  if [[ "$2" == */artifacts ]]; then echo "$NAMES"; else echo "$LAST"; fi
}
"""
for last, names, current, targeted, repeat in [
    ('', '', key, 'false', False),
    ('1', 'incident-' + key, key, 'false', True),
    ('2', 'incident-' + key, 'b' * 64, 'false', False),
    ('3', '', key, 'false', False),
    ('4', 'incident-' + key, key, 'true', False),
    ('5', '', 'unknown', 'false', False),
]:
    with tempfile.TemporaryDirectory() as directory:
        env = dict(os.environ, LAST=last, NAMES=names, KEY=current, TARGETED=targeted,
                   GITHUB_OUTPUT='output', GITHUB_STEP_SUMMARY='summary', RUNNER_TEMP='.',
                   GITHUB_REPOSITORY='owner/repo', GITHUB_REF_NAME='main', GITHUB_SERVER_URL='https://github.com')
        subprocess.run([sys.argv[1] if len(sys.argv)>1 else 'bash', '-c', mock + script],
                       cwd=directory, env=env, check=True)
        output = Path(directory, 'output')
        assert (output.exists() and 'repeat=true' in output.read_text()) == repeat
print('6 workflow scenarios passed')
