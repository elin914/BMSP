"""외부 비교 기준 1: 병렬 배치 기계의 시간 창 BATC-II 디스패칭 규칙(Mönch et al. 2005)을 이 문제에 맞춘 것.

문헌형(공개 원문 4편에서 확인, docs/literature/external_baselines.md: Chiang et al. 2010 식 2-3 등)
  기계가 비는 시각 t마다, 패밀리별로 r_j <= t + Δt인 job을 ATC 지수
      I_j = (w_j/p) exp(-(d_j - p - t + (r_j - t)^+)^+ / (κ p̄))
  순으로 정렬해 상위 thresh개를 두고, 그 job들로 만든 배치 b를 BATC-II 지수
      I_b = Σ_{j∈b} (w_j/p) exp(-(d_j - p - t + (r_b - t)^+)^+ / (κ p̄)) · min(|b|/B, 1)
  로 비교해 모든 패밀리 중 가장 큰 배치를 가장 먼저 비는 기계에서 max(t, r_b)에 시작. κ ∈ {0.5,...,5.0}을
  시험해 인스턴스마다 가장 좋은 해를 고른다.
이 문제에 맞춘 점(원고에 명시)
  - 용량: |b|/B 대신 2D 면적 채움률, 배치는 EMS best-fit(회전 허용)으로 실제 배치 가능해야 함
  - 후보 배치: 문헌은 상위 job의 모든 부분집합을 보지만, 여기서는 준비 시각 상한 c마다 r_j <= c인 job을 ATC 순으로
    채운 배치를 본다(같은 r_b에서는 job을 더할수록 지수가 커지므로 상한별 최대 채움 배치가 후보를 대표)
  - 자원 제약: 이미 쓰인 시작 시각이면 1씩 늦춤. 가중치 1. Δt, thresh도 격자에서 고름. 선택 기준 = (배치 수, E/T)
  - 확장형(extended): 준비 대기 추가 할인 exp(-(r_b - t)^+/(κ2 p̄)), 이른 배치를 (중앙값 납기 - p)까지 늦춤(E/T용)
"""
import math
import time
from itertools import product

from data import Batch
from models.groupers import EMS, BFFPacker, AdjustedBFFPacker
from validate import validate_solution

KAPPA1 = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)   # 문헌의 κ 격자
LOOKAHEAD = (0, 0.25, 0.5, 1, 2, 4)    # Δt (× p̄), 길수록 더 기다려 배치를 채움
THRESH = (10, 15)                       # 패밀리마다 ATC 상위 몇 개 job까지 배치 후보로 볼지
KAPPA2 = (0.5, 1, 2, float('inf'))      # 확장형: 준비 대기 추가 할인 (inf = 문헌형)
DELAY = (False, True)                   # 확장형: 이른 배치를 (중앙값 납기 - p)까지 늦춤


def _pack_one_batch(idx, jobs, machines):
    """주어진 순서대로 한 배치에 넣을 수 있는 job을 넣는다. (배치, 넣은 job 목록)"""
    batch = Batch(idx, machines.width, machines.height)
    batch.ems_list.append(EMS(0, 0, machines.width, machines.height))
    placed = []
    for job in jobs:
        info = BFFPacker.find_best_fit_in_batch_list(job, [batch])
        if info is None:
            continue
        AdjustedBFFPacker.place_job_and_update_ems(job, batch, 0, info)
        placed.append(job)
    return batch, placed


def _atc(job, p, t, r, k1, pbar):
    """문헌형 ATC/BATC 항: (1/p) exp(-(d - p - t + (r - t)^+)^+ / (κ p̄)). 기다려야 하는 job·배치는 지수가 작아진다."""
    slack = job.due_date - p - t + max(r - t, 0)
    return math.exp(-max(slack, 0) / (k1 * pbar)) / p


def dispatch(data, k1, lookahead, thresh, k2=float('inf'), delay=False):
    machines = data.machines
    remaining = list(data.job_list)
    free = [0] * machines.n_machine
    used_starts = set()
    batch_list, schedule_list = [], [[] for _ in range(machines.n_machine)]
    area = machines.width * machines.height
    while remaining:
        m = min(range(machines.n_machine), key=lambda i: free[i])
        pbar = sum(j.p_time for j in remaining) / len(remaining)
        t = max(free[m], min(j.release_date for j in remaining) - lookahead * pbar)
        horizon = t + lookahead * pbar
        best = None
        for fam in sorted({j.family for j in remaining}):
            cands = [j for j in remaining if j.family == fam and j.release_date <= horizon]
            if not cands:
                continue
            p = cands[0].p_time
            # 패밀리 안 순위: job 자신의 준비 시각을 반영한 ATC (큰 것부터), 상위 thresh개만
            cands.sort(key=lambda j: (-_atc(j, p, t, j.release_date, k1, pbar), j.due_date, j.idx))
            cands = cands[:thresh]
            # 후보 배치: 준비 시각 상한 c마다 (r_j <= c인 job을 ATC 순으로 2D에 채운 배치) -> BATC-II 지수로 비교
            # (문헌은 상위 job의 모든 부분집합을 보지만, 같은 r_b에서는 job을 더할수록 지수가 커지므로
            #  준비 시각 상한별 최대 채움 배치로 대신한다)
            seen = set()
            for c in sorted({max(j.release_date, t) for j in cands}):
                group = [j for j in cands if j.release_date <= c]
                batch, placed = _pack_one_batch(len(batch_list), group, machines)
                key = frozenset(j.idx for j in placed)
                if key in seen:
                    continue
                seen.add(key)
                r_b = batch.max_release_date
                fill = min(sum(j.width * j.height for j in placed) / area, 1.0)
                index = fill * sum(_atc(j, p, t, r_b, k1, pbar) for j in placed) \
                    * math.exp(-max(r_b - t, 0) / (k2 * pbar))
                if best is None or index > best[0]:
                    best = (index, batch, placed)
        _, batch, placed = best
        start = max(free[m], batch.max_release_date)
        if delay:
            start = max(start, batch.med_due_date - batch.processing_time)
        while start in used_starts:
            start += 1
        batch.start_time, batch.end_time = start, start + batch.processing_time
        used_starts.add(start)
        free[m] = batch.end_time
        schedule_list[m].append(batch.idx)
        batch_list.append(batch)
        ids = {j.idx for j in placed}
        remaining = [j for j in remaining if j.idx not in ids]
    et = sum(abs(b.end_time - d) for b in batch_list for d in b.due_date_list)
    return batch_list, schedule_list, et


def batc_best(data, extended=False):
    """파라미터 격자에서 (배치 수, E/T)가 가장 좋은 해.
    extended=False: 문헌형 BATC-II (κ, Δt, thresh 격자). True: 우리 확장(준비 대기 할인 κ2, 이른 배치 늦춤)까지 포함"""
    start = time.time()
    best = None
    k2s, delays = (KAPPA2, DELAY) if extended else ((float('inf'),), (False,))
    for k1, la, th, k2, delay in product(KAPPA1, LOOKAHEAD, THRESH, k2s, delays):
        bl, sl, et = dispatch(data, k1, la, th, k2, delay)
        key = (len(bl), et)
        if best is None or key < best[0]:
            best = (key, bl, sl, (k1, la, th, k2, delay))
    (_, et), bl, sl, params = best
    ok = not validate_solution(bl, sl, data.job_list, data.machines, et)
    return bl, sl, et, ok, params, round(time.time() - start, 2)
