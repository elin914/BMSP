from typing import List
from data import Job, PlacedJob, Batch, upper_median

# 사전식 목적(배치 수 먼저)을 하나의 수로: 배치 1개 차이가 어떤 E/T 차이보다 커야 한다.
# 예전 10000은 E/T가 1만을 넘으면 사전식이 깨짐 (현재 실험의 E/T는 최대 약 2천이라 결과는 같음)
BIN_WEIGHT = 10 ** 6


class BaseGrouper:
    def create_batch_list(self, cfg, job_list: List[Job], job_sequence_list: List[int], machines) -> List[Batch]:
        raise NotImplementedError

    # (예전 실험 1의 대리 목적함수 get_obj는 주석으로만 남아 있었음 -> 아래 surrogate_fitness로 정식 구현)

    def calculate_fitness(self, cfg, job_sequence_list, job_list, machines, fitness_cache):
        if tuple(job_sequence_list) in fitness_cache:
            return fitness_cache[tuple(job_sequence_list)]
        batch_list, fitness = self.create_batch_list(cfg, job_list, job_sequence_list, machines)
        value = len(batch_list) * BIN_WEIGHT + fitness
        fitness_cache[tuple(job_sequence_list)] = value
        return value


def _pairwise_abs_sum(values):
    """sum_{i<j} |v_i - v_j| (정렬 후 O(n log n))"""
    total = 0
    prefix = 0
    for i, v in enumerate(sorted(values)):
        total += i * v - prefix
        prefix += v
    return total


def surrogate_fitness(batch_list, mode):
    """1단계(묶기)용 대리 목적함수. 일정을 만들지 않고 묶음만 보고 평가한다.
    - 'due_dev'    : 배치 안 납기들의 쌍별 차이 합 (예전 실험 1의 'Due date deviation')
    - 'release_dev': 배치 안 release date들의 쌍별 차이 합
    - 'both_dev'   : 위 두 값의 합
    - 'relaxed'    : 기계 용량·시작 시각 제약을 무시한 배치별 최소 E/T
                     (완료 시각 C >= max r + p 에서 sum |C - d_j| 를 최소화 -> 중앙값을 하한으로 자른 값)
    """
    total = 0
    for batch in batch_list:
        due = batch.due_date_list
        if mode in ('due_dev', 'both_dev'):
            total += _pairwise_abs_sum(due)
        if mode in ('release_dev', 'both_dev'):
            total += _pairwise_abs_sum([pj.release_date for pj in batch.placed_job_list])
        if mode == 'relaxed':
            completion = max(upper_median(due), batch.max_release_date + batch.processing_time)
            total += sum(abs(completion - d) for d in due)
        if mode not in ('due_dev', 'release_dev', 'both_dev', 'relaxed'):
            raise ValueError(f'알 수 없는 grouping_fitness: {mode}')
    return total


def due_date_distance(batch, job):
    """배치 평균 납기와 job 납기의 차이 (job을 넣어볼 배치 순서의 기준, 빈 배치는 맨 뒤).
    예전 np.average는 짧은 리스트에서 매우 느려서(평가 시간의 약 75%) batch.mean_due_date(파이썬 sum/len)를 씀.
    정수 납기의 합은 float64에서 정확하므로 np.average와 값이 완전히 같다."""
    if not batch.due_date_list:
        return float('inf')
    return abs(batch.mean_due_date - job.due_date)


class EMS:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class BFFPacker(BaseGrouper):
    def create_batch_list(self, cfg, job_list: List[Job], job_sequence_list: List[int], machines) -> List[Batch]:
        batch_list = list()
        min_area_dict_by_family = dict()
        job_list_by_family = dict()
        for job in job_list:
            if job.family not in min_area_dict_by_family:
                min_area_dict_by_family[job.family] = job.width * job.height
                job_list_by_family[job.family] = [job]
            else:
                if job.width * job.height < min_area_dict_by_family[job.family]:
                    min_area_dict_by_family[job.family] = job.width * job.height
                job_list_by_family[job.family].append(job)

        for job_id in job_sequence_list:
            job = job_list[job_id]
            best_fit_info = self.find_best_fit_in_batch_list(job, batch_list)
            if best_fit_info is None:
                new_batch = Batch(len(batch_list), machines.width, machines.height)
                new_batch.ems_list.append(EMS(0, 0, machines.width, machines.height))
                batch_list.append(new_batch)
                # 새 배치에서도 방향을 확인 (예전에는 항상 회전 없이 놓아서, 회전해야만 들어가는 job이
                # 빈 밖으로 나갔음 -> 실제 데이터(290x94 갑판, 긴 블록)에서 발생)
                if job.width <= machines.width and job.height <= machines.height:
                    best_fit_info = {'batch_idx': len(batch_list) - 1, 'ems_idx': 0, 'rotation': False,
                                     'width': job.width, 'height': job.height}
                elif job.height <= machines.width and job.width <= machines.height:
                    best_fit_info = {'batch_idx': len(batch_list) - 1, 'ems_idx': 0, 'rotation': True,
                                     'width': job.height, 'height': job.width}
                else:
                    raise ValueError(f'job {job.idx} ({job.width}x{job.height})가 빈 '
                                     f'({machines.width}x{machines.height})에 어느 방향으로도 들어가지 않습니다.')
            self.place_job_and_update_ems(job, batch_list[best_fit_info['batch_idx']],
                                          min_area_dict_by_family[job.family], best_fit_info)
            job_list_by_family[job.family].remove(job)
            if job.width * job.height == min_area_dict_by_family[job.family]:
                if job_list_by_family[job.family]:
                    min_area_dict_by_family[job.family] = min(temp.width * temp.height
                                                              for temp in job_list_by_family[job.family])
                else:
                    min_area_dict_by_family[job.family] = float('inf')
                for batch in batch_list:
                    if batch.family == job.family:
                        batch.ems_list = [ems for ems in batch.ems_list
                                          if ems.width * ems.height >= min_area_dict_by_family[job.family]]
                        batch.ems_list.sort(key=lambda item: item.width * item.height)

        for batch in batch_list:
            batch.update_by_placed_job_list()
        # 일정은 항상 RCBS(LDD + BW)로 만들어 둔다 (CP 초기해/비교용 batch 시간).
        batch_sequence_list = cfg.heuristic_scheduling_sequencer[0].get_sequence_list(cfg, batch_list, machines)
        rcbs_fitness = cfg.local_scheduler.get_schedule(cfg, batch_list, batch_sequence_list, machines)[1]
        mode = getattr(cfg, 'grouping_fitness', 'rcbs')
        if mode == 'rcbs':
            return batch_list, rcbs_fitness
        if mode == 'mix':
            # 같은 묶음에 대해 relaxed는 CP 최적값의 하한, RCBS는 실행 가능한 일정(상한) -> 두 값의 가중 평균
            w = getattr(cfg, 'grouping_mix_weight', 0.5)
            return batch_list, int(round(w * rcbs_fitness + (1 - w) * surrogate_fitness(batch_list, 'relaxed')))
        return batch_list, surrogate_fitness(batch_list, mode)

    @staticmethod
    def find_best_fit_in_batch_list(job, batch_list):
        for _, batch in enumerate(sorted(batch_list, key=lambda item: due_date_distance(item, job))):
            if batch.family is not None and batch.family != job.family:
                continue
            for j, ems in enumerate(sorted(batch.ems_list, key=lambda item: item.width * item.height)):
                fit_normal = (ems.width >= job.width and ems.height >= job.height)
                fit_rotated = (ems.width >= job.height and ems.height >= job.width)

                if fit_normal and not fit_rotated:
                    return {'batch_idx': batch.idx, 'ems_idx': j, 'rotation': False,
                            'width': job.width, 'height': job.height}
                if not fit_normal and fit_rotated:
                    return {'batch_idx': batch.idx, 'ems_idx': j, 'rotation': True,
                            'width': job.height, 'height': job.width}
                if fit_normal and fit_rotated:
                    metric_normal = min(ems.width - job.width, ems.height - job.height)
                    metric_rotated = min(ems.width - job.height, ems.height - job.width)
                    if metric_rotated >= metric_normal:
                        return {'batch_idx': batch.idx, 'ems_idx': j, 'rotation': False,
                                'width': job.width, 'height': job.height}
                    else:
                        return {'batch_idx': batch.idx, 'ems_idx': j, 'rotation': True,
                                'width': job.height, 'height': job.width}
        return None

    @staticmethod
    def place_job_and_update_ems(job, batch, min_area, best_fit_info):
        ems_to_place_in = batch.ems_list[best_fit_info['ems_idx']]
        job_x, job_y = ems_to_place_in.x, ems_to_place_in.y
        job_w, job_h = best_fit_info['width'], best_fit_info['height']

        batch.placed_job_list.append(PlacedJob(job, best_fit_info['rotation'], job_x, job_y))
        batch.family = job.family

        newly_generated_ems = []
        for ems in batch.ems_list:
            is_overlapping = (job_x < ems.x + ems.width and job_x + job_w > ems.x and
                              job_y < ems.y + ems.height and job_y + job_h > ems.y)

            if not is_overlapping:
                newly_generated_ems.append(ems)
                continue

            if job_x > ems.x:
                newly_generated_ems.append(EMS(ems.x, ems.y, job_x - ems.x, ems.height))
            if job_x + job_w < ems.x + ems.width:
                newly_generated_ems.append(EMS(job_x + job_w, ems.y, (ems.x + ems.width) - (job_x + job_w), ems.height))
            if job_y > ems.y:
                newly_generated_ems.append(EMS(ems.x, ems.y, ems.width, job_y - ems.y))
            if job_y + job_h < ems.y + ems.height:
                newly_generated_ems.append(EMS(ems.x, job_y + job_h, ems.width, (ems.y + ems.height) - (job_y + job_h)))

        final_ems_list = []
        for i, ems1 in enumerate(newly_generated_ems):
            is_maximal = True
            for j, ems2 in enumerate(newly_generated_ems):
                if i == j:
                    continue
                if (ems2.x <= ems1.x and ems2.y <= ems1.y and
                        ems2.x + ems2.width >= ems1.x + ems1.width and
                        ems2.y + ems2.height >= ems1.y + ems1.height):
                    is_identical = (ems2.x == ems1.x and ems2.y == ems1.y and
                                    ems2.width == ems1.width and ems2.height == ems1.height)
                    # 똑같은 EMS가 여러 개면 서로를 포함한다고 판단해 둘 다 지워지므로, 하나(앞의 것)는 남김
                    if is_identical and j > i:
                        continue
                    is_maximal = False
                    break
            # 남은 job 중 가장 작은 면적과 같은 EMS도 쓸 수 있으므로 >= (아래 family 갱신 부분과 동일 기준)
            if is_maximal and ems1.width * ems1.height >= min_area:
                final_ems_list.append(ems1)

        batch.ems_list = final_ems_list
        batch.ems_list.sort(key=lambda item: item.width * item.height)
        batch.update_by_placed_job_list()


def release_aware_distance(batch, job):
    """HBFF-R: 납기 차이(배치 중앙값 기준, RCBS와 같은 기준) + job을 넣으면 배치의 가장 이른 시작이 늦어지는 양"""
    if not batch.due_date_list:
        return float('inf')
    return abs(batch.med_due_date - job.due_date) + max(0, job.release_date - batch.max_release_date)


class AdjustedBFFPacker(BFFPacker):
    """HBFF: 납기가 가까운 배치부터 보고, 들어가는 첫 배치에서 잔여가 가장 작은 EMS를 고른다."""
    batch_distance = staticmethod(due_date_distance)

    def find_best_fit_in_batch_list(self, job, batch_list):
        min_primary_metric = float('inf')
        min_secondary_metric = float('inf')
        best_fit_info = None
        for i, batch in enumerate(sorted(batch_list, key=lambda item: self.batch_distance(item, job))):
            if batch.family is not None and batch.family != job.family:
                continue
            for j, ems in enumerate(sorted(batch.ems_list, key=lambda item: item.width * item.height)):
                for rotation in [False, True]:
                    job_w = job.width if not rotation else job.height
                    job_h = job.height if not rotation else job.width
                    if ems.width >= job_w and ems.height >= job_h:
                        primary_metric = (ems.width - job_w) + (ems.height - job_h)
                        secondary_metric = min(ems.width - job_w, ems.height - job_h)
                        if min_primary_metric > primary_metric:
                            min_primary_metric = primary_metric
                            min_secondary_metric = secondary_metric
                            best_fit_info = {'batch_idx': batch.idx, 'ems_idx': j, 'rotation': rotation,
                                             'width': job_w, 'height': job_h}
                        elif min_primary_metric == primary_metric and min_secondary_metric > secondary_metric:
                            min_secondary_metric = secondary_metric
                            best_fit_info = {'batch_idx': batch.idx, 'ems_idx': j, 'rotation': rotation,
                                             'width': job_w, 'height': job_h}
            if best_fit_info is not None:
                return best_fit_info
        return best_fit_info


class ReleaseAwareBFFPacker(AdjustedBFFPacker):
    """HBFF-R (개선 후보): 배치 선택 거리에 release 지연을 더하고 납기 기준을 중앙값으로 통일"""
    batch_distance = staticmethod(release_aware_distance)


class GlobalBFFPacker(BFFPacker):
    """공간 우선 비교용(GBFF): 납기 근접도로 배치를 먼저 고르지 않고, 같은 패밀리의 모든 열린 배치에서
    잔여 합이 가장 작은 EMS를 고른다. 동점이면 납기 차이가 작은 배치, 그다음 짧은 잔여 변.
    (HBFF는 납기가 가까운 배치부터 보고 처음 들어가는 배치에 넣으므로 배치 수가 늘 수 있다 -> 그 대가를 측정)"""
    @staticmethod
    def find_best_fit_in_batch_list(job, batch_list):
        best_key = None
        best_fit_info = None
        for batch in batch_list:
            if batch.family is not None and batch.family != job.family:
                continue
            distance = due_date_distance(batch, job)
            for j, ems in enumerate(sorted(batch.ems_list, key=lambda item: item.width * item.height)):
                for rotation in (False, True):
                    job_w = job.width if not rotation else job.height
                    job_h = job.height if not rotation else job.width
                    if ems.width >= job_w and ems.height >= job_h:
                        key = ((ems.width - job_w) + (ems.height - job_h), distance,
                               min(ems.width - job_w, ems.height - job_h))
                        if best_key is None or key < best_key:
                            best_key = key
                            best_fit_info = {'batch_idx': batch.idx, 'ems_idx': j, 'rotation': rotation,
                                             'width': job_w, 'height': job_h}
        return best_fit_info
