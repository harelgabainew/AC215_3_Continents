"""Hash ordinary repository files outside this experiment, never ignored secrets."""
import hashlib
import json
import subprocess
from bootstrap import HERE, ROOT


def snapshot():
    listing = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT)
    files = {}
    for name in sorted(set(listing.decode().split('\0')) - {''}):
        path = ROOT / name
        if path == HERE or HERE in path.parents:
            continue
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)
    return {'files': files, 'tracked_diff_sha256': hashlib.sha256(diff).hexdigest()}


if __name__ == '__main__':
    path = HERE / 'outside-scope-before.json'
    if not path.exists():
        path.write_text(json.dumps(snapshot(), indent=2) + '\n', encoding='utf-8')
        print('Captured outside-folder baseline')
    else:
        before, after = json.loads(path.read_text(encoding='utf-8')), snapshot()
        differences = sorted(k for k in set(before['files']) | set(after['files']) if before['files'].get(k) != after['files'].get(k))
        result = {'outside_files_checked': len(after['files']), 'changed_files': differences,
                  'tracked_diff_unchanged': before['tracked_diff_sha256'] == after['tracked_diff_sha256']}
        print(json.dumps(result, indent=2))
        raise SystemExit(bool(differences) or not result['tracked_diff_unchanged'])
