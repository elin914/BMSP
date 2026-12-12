"""외부 비교 기준 2: 묶음(배치)을 직접 고치는 적응형 대근방 탐색(ALNS, Ropke & Pisinger 2006의 표준 틀).

2D 배치 스케줄링의 ALNS(Zeng & Zhang 2022; Hu et al. 2024)와 같은 계열이지만, 연산자 세부는 해당 논문을 따르지 않고
표준 틀로 우리가 설계했다(원고에 명시).

해: 배치 목록(배치마다 같은 패밀리 job 집합, 2D로 실제 배치 가능해야 함)
평가: 제안 방법과 같은 1단계 평가 (배치 수 × BIN_WEIGHT + RCBS E/T, cfg.grouping_fitness가 mix면 mix)
제거 연산자(q개 job): random / worst(현재 RCBS 일정에서 |C-d|가 큰 job) / related(Shaw: 납기·패밀리가 가까운 job) /
                  batch(채움률이 가장 낮은 배치를 통째로 — 배치 수 줄이기용)
삽입 연산자: greedy(무작위 순서, 비용 증가 최소 배치) / regret-2 / EDD 순 greedy
  삽입 비용 = 배치 단위 relaxed 비용 증가(배치 완료 = max(중앙값 납기, 가장 늦은 release + p)) + 새 배치면 BIN_WEIGHT
  배치 가능 여부 = 배치의 job을 면적 내림차순으로 EMS best-fit(회전 허용)했을 때 모두 들어가는가
수용: 담금질(처음에 5% 나쁜 해를 0.5 확률로 받도록 온도 설정, 기하 냉각), 가중치: 점수 33/9/13, 반응 0.1, 구간 100회
종료: 평가 횟수 예산(GA와 같은 EQ_BUDGET; 이미 평가한 묶음은 세지 않음), 반복 상한, 또는 시간 제한
      (시간 제한이 있으면 냉각도 쓴 시간 비율을 따른다)
삽입 잡음: 비용에 ±NOISE×(납기 범위) 균등 잡음을 더하는 변형을 적응형으로 고름 (Ropke & Pisinger 2006)
"""
import math
import random
import time

from data import Batch, PlacedJob, upper_median
from models.groupers import EMS, BFFPacker, AdjustedBFFPacker, BIN_WEIGHT, surrogate_fitness

SIGMA = (33, 9, 13)
REACTION = 0.1
SEGMENT = 100
NOISE = 0.1             # 삽입 비용 잡음 폭 = NOISE × (최대 납기 - 최소 납기)
MAX_ITER_FACTOR = 3     # 반복 상한 = 예산 × 3 (작은 인스턴스에서 새 묶음을 더 못 찾을 때 멈춤)


class Packer:
    """job 집합 -> 배치 배치(좌표) 캐시. 들어가지 않으면 None"""

    def __init__(self, machines):
        self.machines = machines
        self.cache = {}

    def layout(self, jobs):
        key = frozenset(j.idx for j in jobs)
        if key in self.cache:
            return self.cache[key]
        batch = Batch(0, self.machines.width, self.machines.height)
        batch.ems_list.append(EMS(0, 0, self.machines.width, self.machines.height))
        result = []
        for job in sorted(jobs, key=lambda j: (-j.width * j.height, j.idx)):
            info = BFFPacker.find_best_fit_in_batch_list(job, [batch])
            if info is None:
                self.cache[key] = None
                return None
            AdjustedBFFPacker.place_job_and_update_ems(job, batch, 0, info)
        result = [(pj.job, pj.rotation, pj.x, pj.y) for pj in batch.placed_job_list]
        self.cache[key] = result
        return result

    def restrict(self, jobs, keep):
        """jobs의 배치에서 keep만 남긴 좌표를 keep의 배치로 등록 (직사각형을 빼도 겹침·범위는 그대로 지켜짐)"""
        key = frozenset(j.idx for j in keep)
        if self.cache.get(key) is not None:
            return
        ids = set(key)
        self.cache[key] = [item for item in self.layout(jobs) if item[0].idx in ids]

    def build(self, groups):
        """job 집합 목록 -> Batch 목록 (idx 0..)"""
        batch_list = []
        for jobs in groups:
            b = Batch(len(batch_list), self.machines.width, self.machines.height)
            for job, rot, x, y in self.layout(jobs):
                b.placed_job_list.append(PlacedJob(job, rot, x, y))
            b.family = jobs[0].family
            b.update_by_placed_job_list()
            batch_list.append(b)
        return batch_list


def batch_relaxed(jobs):
    due = [j.due_date for j in jobs]
    c = max(upper_median(due), max(j.release_date for j in jobs) + jobs[0].p_time)
    return sum(abs(c - d) for d in due)


class ALNS:
    def __init__(self, cfg, data, budget, time_limit=None, seed=42):
        self.cfg, self.data = cfg, data
        self.machines = data.machines
        self.packer = Packer(self.machines)
        self.budget, self.time_limit = budget, time_limit
        self.rng = random.Random(seed)
        self.n_eval = 0
        self.destroy = [self.d_random, self.d_worst, self.d_related, self.d_batch]
        self.repair = [self.r_greedy, self.r_regret, self.r_edd]
        self.mode = getattr(cfg, 'grouping_fitness', 'rcbs')
        self.values = {}          # 묶음 -> 평가값 (같은 묶음을 다시 만들면 예산을 쓰지 않음)
        dues = [j.due_date for j in data.job_list]
        self.noise_amp = NOISE * (max(dues) - min(dues) + 1)
        self.noise = False        # 삽입 비용 잡음 (Ropke & Pisinger 2006), 켜고 끄기를 적응형으로 고름

    # ----- 평가 -----
    def evaluate(self, groups, count=True):
        """(평가값, job별 |C-d|). 이미 평가한 묶음이면 예산을 쓰지 않고 값만 돌려준다(dev는 None)."""
        key = self.key(groups)
        if count and key in self.values:
            return self.values[key], None
        if count:
            self.n_eval += 1
        bl = self.packer.build(groups)
        order = self.cfg.heuristic_scheduling_sequencer[0].get_sequence_list(self.cfg, bl, self.machines)
        rcbs = self.cfg.local_scheduler.get_schedule(self.cfg, bl, order, self.machines)[1]
        if self.mode == 'mix':
            w = getattr(self.cfg, 'grouping_mix_weight', 0.5)
            value = int(round(w * rcbs + (1 - w) * surrogate_fitness(bl, 'relaxed')))
        elif self.mode == 'relaxed':
            value = surrogate_fitness(bl, 'relaxed')
        else:
            value = rcbs
        dev = {pj.job.idx: abs(b.end_time - pj.job.due_date) for b in bl for pj in b.placed_job_list}
        total = len(bl) * BIN_WEIGHT + value
        self.values[key] = total
        return total, dev

    # ----- 초기해: EDD 순서로 HBFF -----
    def initial(self):
        groups = []
        for job in sorted(self.data.job_list, key=lambda j: (j.due_date, j.idx)):
            self.insert_cheapest(groups, job)
        return groups

    # ----- 삽입 -----
    def insertion_costs(self, groups, job):
        costs = []
        for i, g in enumerate(groups):
            if g[0].family != job.family:
                continue
            if self.packer.layout(g + [job]) is None:
                continue
            cost = batch_relaxed(g + [job]) - batch_relaxed(g)
            if self.noise:
                cost += self.rng.uniform(-self.noise_amp, self.noise_amp)
            costs.append((cost, i))
        costs.sort()
        new_cost = BIN_WEIGHT + batch_relaxed([job])
        return costs, new_cost

    def insert_cheapest(self, groups, job):
        costs, new_cost = self.insertion_costs(groups, job)
        if costs and costs[0][0] < new_cost:
            groups[costs[0][1]] = groups[costs[0][1]] + [job]
        else:
            groups.append([job])

    def r_greedy(self, groups, removed):
        self.rng.shuffle(removed)
        for job in removed:
            self.insert_cheapest(groups, job)

    def r_edd(self, groups, removed):
        for job in sorted(removed, key=lambda j: (j.due_date, j.idx)):
            self.insert_cheapest(groups, job)

    def r_regret(self, groups, removed):
        pending = list(removed)
        while pending:
            best = None
            for job in pending:
                costs, new_cost = self.insertion_costs(groups, job)
                options = [c for c, _ in costs] + [new_cost]
                options.sort()
                regret = (options[1] - options[0]) if len(options) > 1 else 0
                key = (regret, -options[0])
                if best is None or key > best[0]:
                    best = (key, job)
            job = best[1]
            pending.remove(job)
            self.insert_cheapest(groups, job)

    # ----- 제거 -----
    def q(self, groups):
        n = len(self.data.job_list)
        return self.rng.randint(max(2, int(0.05 * n)), max(3, int(0.2 * n)))

    def remove(self, groups, ids):
        removed = []
        for i in range(len(groups) - 1, -1, -1):
            keep = [j for j in groups[i] if j.idx not in ids]
            if len(keep) == len(groups[i]):
                continue
            removed += [j for j in groups[i] if j.idx in ids]
            if keep:
                # 배치 휴리스틱은 부분집합에서 실패할 수 있으므로(순서 의존), 원래 배치에서 뺀 좌표를 그대로 쓴다
                self.packer.restrict(groups[i], keep)
                groups[i] = keep
            else:
                groups.pop(i)
        return removed

    def d_random(self, groups, dev):
        jobs = [j for g in groups for j in g]
        return self.remove(groups, {j.idx for j in self.rng.sample(jobs, min(self.q(groups), len(jobs)))})

    def d_worst(self, groups, dev):
        jobs = sorted((j for g in groups for j in g), key=lambda j: -dev.get(j.idx, 0) * (0.8 + 0.4 * self.rng.random()))
        return self.remove(groups, {j.idx for j in jobs[:self.q(groups)]})

    def d_related(self, groups, dev):
        jobs = [j for g in groups for j in g]
        seed = self.rng.choice(jobs)
        span = max(j.due_date for j in jobs) - min(j.due_date for j in jobs) + 1
        rel = sorted(jobs, key=lambda j: abs(j.due_date - seed.due_date) / span + (0 if j.family == seed.family else 1)
                     + 0.1 * self.rng.random())
        return self.remove(groups, {j.idx for j in rel[:self.q(groups)]})

    def d_batch(self, groups, dev):
        area = self.machines.width * self.machines.height
        fills = sorted(range(len(groups)), key=lambda i: sum(j.width * j.height for j in groups[i]) / area
                       + 0.05 * self.rng.random())
        ids = {j.idx for j in groups[fills[0]]}
        if len(fills) > 1 and self.rng.random() < 0.5:
            ids |= {j.idx for j in groups[fills[1]]}
        return self.remove(groups, ids)

    # ----- 본 루프 -----
    def solve(self):
        start = time.time()
        cur = self.initial()
        cur_val, cur_dev = self.evaluate(cur)
        best, best_val = [list(g) for g in cur], cur_val
        t0 = max(1.0, 0.05 * (cur_val % BIN_WEIGHT) / math.log(2))   # 5% 나쁜 해를 0.5 확률로
        temp = t0
        wd, wr, wn = [1.0] * len(self.destroy), [1.0] * len(self.repair), [1.0, 1.0]
        sd, sr, sn = [0.0] * len(self.destroy), [0.0] * len(self.repair), [0.0, 0.0]
        nd, nr, nn = [0] * len(self.destroy), [0] * len(self.repair), [0, 0]
        it = 0
        seen = {self.key(cur)}
        while self.n_eval < self.budget and it < MAX_ITER_FACTOR * self.budget:
            if self.time_limit and time.time() - start > self.time_limit:
                break
            it += 1
            di = self.rng.choices(range(len(self.destroy)), weights=wd)[0]
            ri = self.rng.choices(range(len(self.repair)), weights=wr)[0]
            ni = self.rng.choices((0, 1), weights=wn)[0]
            self.noise = bool(ni)
            cand = [list(g) for g in cur]
            removed = self.destroy[di](cand, cur_dev)
            self.repair[ri](cand, removed)
            self.noise = False
            val, dev = self.evaluate(cand)
            score = 0
            key = self.key(cand)
            if val < best_val:
                best, best_val, score = [list(g) for g in cand], val, SIGMA[0]
            # 같은 값이면 받아들이고(평지 이동), 나쁘면 담금질 확률로 받아들인다
            if val <= cur_val or self.rng.random() < math.exp(-(val - cur_val) / max(temp, 1e-9)):
                if key not in seen:
                    score = max(score, SIGMA[1] if val < cur_val else SIGMA[2])
                if dev is None:   # 이미 평가한 묶음: job별 편차만 다시 계산 (예산 미사용)
                    dev = self.evaluate(cand, count=False)[1]
                cur, cur_val, cur_dev = cand, val, dev
            seen.add(key)
            sd[di] += score
            sr[ri] += score
            sn[ni] += score
            nd[di] += 1
            nr[ri] += 1
            nn[ni] += 1
            # 온도: 쓴 예산 비율(시간 제한이 있으면 쓴 시간 비율과 큰 쪽)에 따라 t0 -> 0.01 로 기하 냉각
            progress = self.n_eval / self.budget
            if self.time_limit:
                progress = max(progress, min(1.0, (time.time() - start) / self.time_limit))
            temp = t0 * (0.01 / t0) ** progress if t0 > 0.01 else t0
            if it % SEGMENT == 0:
                for w, s, c in ((wd, sd, nd), (wr, sr, nr), (wn, sn, nn)):
                    for i in range(len(w)):
                        if c[i]:
                            w[i] = (1 - REACTION) * w[i] + REACTION * s[i] / c[i]
                        w[i] = max(w[i], 0.05)
                        s[i], c[i] = 0.0, 0
        batch_list = self.packer.build(best)
        order = self.cfg.heuristic_scheduling_sequencer[0].get_sequence_list(self.cfg, batch_list, self.machines)
        rcbs = self.cfg.local_scheduler.get_schedule(self.cfg, batch_list, order, self.machines)[1]
        return batch_list, rcbs, {'iters': it, 'n_eval': self.n_eval, 'time': round(time.time() - start, 2)}

    @staticmethod
    def key(groups):
        return frozenset(frozenset(j.idx for j in g) for g in groups)
