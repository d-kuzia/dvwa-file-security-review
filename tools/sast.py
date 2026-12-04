"""Run the same PHP syntax-tree queries on each version of the scoped handlers."""
import json, os, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
paths = ['vulnerabilities/fi/index.php', 'vulnerabilities/fi/source/low.php',
         'vulnerabilities/upload/index.php', 'vulnerabilities/upload/source/low.php',
         'vulnerabilities/upload/image.php']
rules = {'include': ['--kind', 'include_expression'], 'persist': ['-p','move_uploaded_file($$$ARGS)'],
         'name': ['-p','basename($$$ARGS)']}
report = {}
for label, query in rules.items():
    command = [os.environ.get('AST_GREP','ast-grep'), 'run', '-l', 'php', *query, '--json=compact',
               *[p for p in paths if (root/p).exists()]]
    run = subprocess.run(command, cwd=root, capture_output=True, text=True)
    if run.returncode not in (0,1) or run.stderr.strip():
        raise RuntimeError(run.stderr)
    report[label] = json.loads(run.stdout or '[]')
print(json.dumps(report, indent=2))
