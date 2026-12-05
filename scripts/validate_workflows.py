import pathlib
import sys
import yaml

def main() -> int:
    failed = False
    for p in sorted(pathlib.Path('.github/workflows').glob('*.yml')):
        try:
            data = yaml.safe_load(p.read_text(encoding='utf-8'))
            assert isinstance(data, dict), 'root must be a mapping'
            assert 'jobs' in data, 'missing jobs'
            for job_name, job in data['jobs'].items():
                assert job, 'job ' + job_name + ' is empty'
                for i, step in enumerate(job['steps']):
                    assert step, 'empty step in ' + job_name
                    print('OK', p, 'jobs:', len(data['jobs']))
        except Exception as exc:
            print('FAIL', p, exc)
            failed = True
    return 1 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
