"""v2 가상 인스턴스를 JSON으로 내보낸다 (논문 재현 패키지용). 인스턴스는 seed로 결정되므로 언제든 다시 만들 수 있다.

    python model/export_instances.py --out data/instances_v2
파일 이름: n{job}_f{family}_p{problem}.json  (shuffle_jobs=True, m=4, 10x10 빈, alpha=beta=0.5)
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pilots import make_cfg, make_instance

SIZES = [(30, 3), (30, 6), (60, 3), (60, 6), (120, 3), (120, 6)]


def instance_dict(cfg, data, n, f, p):
    m = data.machines
    return {'name': f'n{n}_f{f}_p{p}', 'n_jobs': n, 'n_families': f, 'problem': p, 'seed': cfg.random_seed,
            'machines': m.n_machine, 'bin_width': m.width, 'bin_height': m.height,
            'alpha': cfg.data_instance['alpha'], 'beta': cfg.data_instance['beta'],
            'jobs': [{'id': j.idx, 'family': j.family, 'width': j.width, 'height': j.height,
                      'p': j.p_time, 'release': j.release_date, 'due': j.due_date} for j in data.job_list]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='data/instances_v2')
    parser.add_argument('--problems', type=int, default=5)
    args = parser.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    os.makedirs(args.out, exist_ok=True)
    for n, f in SIZES:
        for p in range(args.problems):
            cfg = make_cfg()
            data = make_instance(cfg, n, f, p, shuffle=True)
            path = os.path.join(args.out, f'n{n}_f{f}_p{p}.json')
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(instance_dict(cfg, data, n, f, p), fh, indent=1)
    print(f'{len(SIZES) * args.problems}개 저장: {args.out}')


if __name__ == '__main__':
    main()
