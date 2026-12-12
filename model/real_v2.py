"""사례연구 v2: 실데이터 기반 인스턴스 + 실제 시간 제약을 CP 모델에만 추가 (decisions.md D2-B, D5).

예전 load_data / RCP / RBW의 문제(docs/case_study/data_audit.md)를 피해서 새로 만든 모듈이다.
- job 구성: 실적 항차(품목항차)를 쓰지 않고 (제작처, 품목구분)만으로 블록을 묶는다 (수작업 계획 정보가 섞이지 않게).
- release = 소요일 - 30일 (데이터에 제작 완료일이 없으므로 가정으로 명시)
- 날짜는 모두 같은 기준(base = 창 시작 - 30일)의 상대 일수. 예전에는 달력만 엑셀 일련번호로 남아 제약이 걸리지 않았다.
- CP에만 추가하는 시간 제약
  (i)  시작일 중복 금지 (모든 배치, 합성 문제와 동일)
  (ii) 같은 제작처(HZ, C, HK) 배치끼리 시작일 간격 3일 이상
  (iii) 바지 1척 정비 기간(2013-06-14 ~ 07-15) 동안 가용 바지 1척 감소
  (iv) 제작처 작업 달력: 휴일·악기상일에는 작업하지 않음(처리시간 = 작업일 수), 휴일에 시작·종료하지 않음
- 1단계(GA의 HBFF + RCBS)는 합성 문제와 똑같이 둔다 — 위 제약을 모른다.
- D-30 규칙은 실적 데이터와 맞지 않아 쓰지 않는다 (data_audit.md 3절).

    python model/real_v2.py --start 2013-04-01 --days 60 --time 60
"""
import argparse
import os
import sys
import time
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
from docplex.cp.model import CpoModel, CpoModelSolution, CpoStepFunction

from data import Job, Machine
from validate import validate_batches

FAMILY = {'S': 0, 'HZ': 1, 'C': 2, 'HK': 3}
P_TIME = {'S': 8, 'HZ': 10, 'C': 10, 'HK': 12}
GAP_FAMILIES = {1, 2, 3}       # HZ, C, HK
GAP_DAYS = 3
RELEASE_MARGIN = 30
MAINTENANCE = (41439, 41470)   # 엑셀 일련번호, BC_07 정비 (2013-06-14 ~ 2013-07-15)
DECK = (290, 94)               # 0.1 m 단위 (x10)
N_BARGES = 10
EXCEL_EPOCH = date(1899, 12, 30)


def to_serial(d):
    return (d - EXCEL_EPOCH).days


class RealInstance:
    def __init__(self, job_list, machines, holidays, maintenance_days, horizon, base_serial, name):
        self.job_list = job_list
        self.machines = machines
        self.holidays = holidays              # {family: set(상대일)}
        self.maintenance_days = maintenance_days  # set(상대일)
        self.horizon = horizon
        self.base_serial = base_serial
        self.name = name


def _stack_blocks(group, add_job):
    """예전 create_job_list의 적층 규칙(B_CC 쌍, B_BB 최대 4단)을 따르되 실적 항차 대신 (제작처, 품목구분) 그룹 안에서,
    짝이 없는 단품은 소요일 순으로 쌓는다."""
    category = group['품목구분'].iloc[0]
    if category == 'B_AA':
        for _, r in group.iterrows():
            add_job(r.BTH, r.LTH, r.소요일)
        return
    g = group.assign(prefix=group['키값'].str[:-1], suffix=group['키값'].str[-1])
    p1 = g[g.suffix == '1'].drop_duplicates('prefix').set_index('prefix')
    p2 = g[g.suffix == '2'].drop_duplicates('prefix').set_index('prefix')
    common = p1.index.intersection(p2.index)
    pairs = [{'w': max(p1.loc[k].BTH, p2.loc[k].BTH), 'h': max(p1.loc[k].LTH, p2.loc[k].LTH),
              'due': min(p1.loc[k].소요일, p2.loc[k].소요일), 'level': 2} for k in common]
    used = set(k + '1' for k in common) | set(k + '2' for k in common)
    if category == 'B_CC':
        for s in pairs:
            add_job(s['w'], s['h'], s['due'])
        for _, r in g[~g['키값'].isin(used)].iterrows():
            add_job(r.BTH, r.LTH, r.소요일)
        return
    # B_BB: 쌍 위에 단품(suffix 3)을 소요일 순으로 최대 4단까지, 남은 단품은 4개씩
    singles = g[g.suffix == '3'].sort_values('소요일').to_dict('records')
    for s in sorted(pairs, key=lambda s: s['due']):
        while s['level'] < 4 and singles:
            b = singles.pop(0)
            s['w'], s['h'], s['due'] = max(s['w'], b['BTH']), max(s['h'], b['LTH']), min(s['due'], b['소요일'])
            s['level'] += 1
    while singles:
        chunk, singles = singles[:4], singles[4:]
        pairs.append({'w': max(c['BTH'] for c in chunk), 'h': max(c['LTH'] for c in chunk),
                      'due': min(c['소요일'] for c in chunk), 'level': len(chunk)})
    orphans = g[g.suffix.isin(['1', '2']) & ~g['키값'].isin(used)]
    for _, r in orphans.iterrows():
        add_job(r.BTH, r.LTH, r.소요일)
    for s in pairs:
        add_job(s['w'], s['h'], s['due'])


def load_instance(start, days, data_dir='./data'):
    """start: date 또는 엑셀 일련번호. 소요일이 [start, start+days] 인 블록으로 인스턴스를 만든다."""
    start_serial = start if isinstance(start, int) else to_serial(start)
    base = start_serial - RELEASE_MARGIN
    df = pd.read_excel(os.path.join(data_dir, 'data2.xlsx'), sheet_name='Sheet3')
    swap = df['LTH'] < df['BTH']
    df.loc[swap, ['LTH', 'BTH']] = df.loc[swap, ['BTH', 'LTH']].values
    df = df[(df['LTH'] <= DECK[0] / 10) & (df['BTH'] <= DECK[1] / 10)]
    df = df[(df['소요일'] >= start_serial) & (df['소요일'] <= start_serial + days)]

    job_list = []

    def add_job(width, height, due_serial, family_name):
        due = int(due_serial) - base
        job_list.append(Job(len(job_list), FAMILY[family_name], int(round(width * 10)), int(round(height * 10)),
                            P_TIME[family_name], due - RELEASE_MARGIN, due))

    for (maker, _), group in df.groupby(['제작처', '품목구분']):
        _stack_blocks(group, lambda w, h, d, m=maker: add_job(w, h, d, m))

    horizon = max(j.due_date for j in job_list) + 60
    cal_end = horizon + 200  # CP 시작/종료 범위의 끝과 같게 (그 너머까지 달력과 정비를 반영)
    # 작업 달력: 날짜별 전체(ALL/빈칸) 행이 기본, 제작처 행이 있으면 그 값으로 덮어씀. WorkingDay=0 또는 악기상=1 -> 휴무
    cal = pd.read_excel(os.path.join(data_dir, 'data.xlsx'), sheet_name='Sheet3')
    cal['제작처'] = cal['제작처'].fillna('ALL')
    holidays = {f: set() for f in FAMILY.values()}
    for day, g in cal.groupby('날짜'):
        rel = int(day) - base
        if not 0 <= rel <= cal_end:
            continue
        base_row = g[g['제작처'] == 'ALL']
        default_off = bool(not base_row.empty and (base_row.iloc[0].WorkingDay == 0 or base_row.iloc[0].악기상 == 1))
        for name, f in FAMILY.items():
            row = g[g['제작처'] == name]
            off = default_off if row.empty else bool(row.iloc[0].WorkingDay == 0 or row.iloc[0].악기상 == 1)
            if off:
                holidays[f].add(rel)
    maint = {d - base for d in range(MAINTENANCE[0], MAINTENANCE[1] + 1) if 0 <= d - base <= cal_end}
    machines = Machine(N_BARGES, DECK[0], DECK[1])
    return RealInstance(job_list, machines, holidays, maint, horizon, base,
                        name=f'{start_serial}_{days}d')


def working_end(start, p, holidays):
    """start일부터 작업일 p일을 채운 다음 날(= 종료 시각, 배타적)"""
    t, worked = start, 0
    while worked < p:
        if t not in holidays:
            worked += 1
        t += 1
    return t


def solve_real_cp(batch_list, inst, time_limit=60, warm=True, log=False, workers=None):
    """확장 CP. 반환: (fitness, status). batch.start_time/end_time을 해로 갱신."""
    from models.integrated_schedulers import jit_cost_function
    md = CpoModel()
    H = inst.horizon + 200
    calendars = {}
    for f, hol in inst.holidays.items():
        cal = CpoStepFunction()
        cal.set_value(0, H, 100)
        for d in hol:
            cal.set_value(d, d + 1, 0)
        calendars[f] = cal
    vars_, load = [], md.step_at(0, 0)
    for b in batch_list:
        v = md.interval_var(size=b.processing_time, intensity=calendars[b.family],
                            start=(b.max_release_date, H), end=(0, H), name=f'B{b.idx}')
        md.add(md.forbid_start(v, calendars[b.family]))
        md.add(md.forbid_end(v, calendars[b.family]))
        load += md.pulse(v, 1)
        vars_.append(v)
    for d in inst.maintenance_days:
        load += md.pulse((d, d + 1), 1)
    md.add(load <= inst.machines.n_machine)
    # 시작일 중복 금지 + 같은 제작처 간격: 시작에 붙인 길이 1 / 길이 3 표지 구간의 no_overlap
    unit = []
    gap_markers = {f: [] for f in GAP_FAMILIES}
    for b, v in zip(batch_list, vars_):
        u = md.interval_var(size=1)
        md.add(md.start_at_start(u, v))
        unit.append(u)
        if b.family in GAP_FAMILIES:
            g = md.interval_var(size=GAP_DAYS)
            md.add(md.start_at_start(g, v))
            gap_markers[b.family].append(g)
    md.add(md.no_overlap(unit))
    for f, ms in gap_markers.items():
        if len(ms) > 1:
            md.add(md.no_overlap(ms))
    md.add(md.minimize(md.sum([md.end_eval(v, jit_cost_function(b.due_date_list))
                               for b, v in zip(batch_list, vars_)])))
    if warm and all(b.start_time is not None for b in batch_list):
        sp = CpoModelSolution()
        for b, v in zip(batch_list, vars_):
            sp.add_interval_var_solution(v, start=b.start_time)
        md.set_starting_point(sp)
    params = {'Workers': workers} if workers else {}
    sol = md.solve(TimeLimit=time_limit, log_output=sys.stdout if log else None, **params)
    status = sol.get_solve_status()
    if not sol:
        return None, status
    total = 0
    for b, v in zip(batch_list, vars_):
        s = sol.get_var_solution(v)
        b.start_time, b.end_time = s.get_start(), s.get_end()
        b.delay_time = sum(abs(b.end_time - d) for d in b.due_date_list)
        total += b.delay_time
    return total, status


def assign_with_maintenance(batch_list, inst):
    """정비 구간도 하나의 '배치'로 보고 시작 시각 순 탐욕 배정 (바지는 모두 같으므로 정비 바지는 그때 빈 바지 중 하나).
    동시 사용 수 <= 바지 수가 보장되면 항상 성공(구간 그래프 색칠)."""
    items = [(b.start_time, b.end_time, i) for i, b in enumerate(batch_list)]
    if inst.maintenance_days:
        items.append((min(inst.maintenance_days), max(inst.maintenance_days) + 1, 'M'))
    ends = [float('-inf')] * inst.machines.n_machine
    schedule = [[] for _ in ends]
    for s, e, i in sorted(items, key=lambda t: (t[0], t[1])):
        free = [m for m in range(len(ends)) if ends[m] <= s]
        if not free:
            raise RuntimeError(f'바지 배정 실패: {i} ({s}~{e})')
        m = max(free, key=lambda k: ends[k])
        ends[m] = e
        if i != 'M':
            schedule[m].append(i)
    return schedule


def validate_real(batch_list, inst, reported=None):
    """패킹 + 실제 시간 제약 전체 검사. 오류 문자열 목록."""
    errors = validate_batches(batch_list, inst.job_list, inst.machines)
    starts = [b.start_time for b in batch_list]
    if len(set(starts)) != len(starts):
        errors.append('시작일 중복')
    for b in batch_list:
        hol = inst.holidays[b.family]
        if b.start_time < b.max_release_date:
            errors.append(f'B{b.idx} release 위반')
        if b.start_time in hol or (b.end_time - 1) in hol:
            errors.append(f'B{b.idx} 휴무일 시작/종료')
        if working_end(b.start_time, b.processing_time, hol) != b.end_time:
            errors.append(f'B{b.idx} 작업일 수 불일치')
    by_f = {}
    for b in batch_list:
        if b.family in GAP_FAMILIES:
            by_f.setdefault(b.family, []).append(b.start_time)
    for f, ss in by_f.items():
        ss = sorted(ss)
        if any(y - x < GAP_DAYS for x, y in zip(ss, ss[1:])):
            errors.append(f'패밀리 {f} 시작 간격 < {GAP_DAYS}')
    try:
        assign_with_maintenance(batch_list, inst)
    except RuntimeError as e:
        errors.append(str(e))
    if reported is not None and not errors:
        total = sum(abs(b.end_time - d) for b in batch_list for d in b.due_date_list)
        if total != reported:
            errors.append(f'E/T 불일치: {reported} vs {total}')
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--start', default='2013-04-01')
    parser.add_argument('--days', type=int, default=60)
    parser.add_argument('--time', type=float, default=60)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    inst = load_instance(date.fromisoformat(args.start), args.days)
    print(f'{inst.name}: job {len(inst.job_list)}, 휴무일 '
          f'{ {k: len(v) for k, v in inst.holidays.items()} }, 정비 {len(inst.maintenance_days)}일')
    from pilots import make_cfg, run_phase1
    from data import Data
    cfg = make_cfg()
    data = Data()
    data.job_list, data.machines = inst.job_list, inst.machines
    model_s, model_c, batch_list, info = run_phase1(cfg, data, 'OBRKGA', args.seed)
    rc_err = validate_real(batch_list, inst)
    print('1단계', info, '| RCBS 일정의 실제 제약 위반', len(rc_err))
    t0 = time.time()
    fit, status = solve_real_cp(batch_list, inst, args.time)
    errs = validate_real(batch_list, inst, fit) if fit is not None else ['해 없음']
    print(f'CP {status} E/T {fit} ({time.time() - t0:.1f}s) 검증 {"통과" if not errs else errs[:3]}')


if __name__ == '__main__':
    main()
