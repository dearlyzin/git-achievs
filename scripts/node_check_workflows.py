import pathlib
import subprocess
import sys
import tempfile
import yaml

def main() -> int:
    failed = False
    for p in sorted(pathlib.Path('.github/workflows').glob('*.yml')):
        data = yaml.safe_load(p.read_text(encoding='utf-8'))
        for job_name, job in data['jobs'].items():
            for i, step in enumerate(job['steps']):
                script = (step.get('with') or {}).get('script')
                if not script:
                    continue
                wrapped = 'async function main(context, github, core) {' + chr(10) + script + chr(10) + '}'
                with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as tf:
                    tf.write(wrapped)
                    path = tf.name
                result = subprocess.run(['node', '--check', path], capture_output=True, text=True)
                if result.returncode != 0:
                    print('FAIL', p, 'job', job_name, 'step', i)
                    print(result.stderr)
                    failed = True
                else:
                    print('OK', p, 'job', job_name, 'step', i)
    return 1 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
