# 본 실험 실행 안내 (서버용)

## 준비
```bash
git clone -b paper/revision https://github.com/elin914/BMSP.git && cd BMSP
```
```bash
pip install -r requirements.txt
```
```bash
python model/run_checks.py
```
- `docplex`/`cplex`는 pip Community Edition이다. 이번 실험 크기(≤120 job, CP는 배치 일정만)에서는 제한에 걸리지 않았다. 더 큰 문제는 IBM Academic Initiative의 정식 CPLEX가 필요할 수 있다.
- `ortools`는 정확해 모델(`model/exact_cpsat.py`)에만 쓴다.

## 실행
실험 정의는 `model/run_v2.py`의 `EXPERIMENTS`, 방법은 `METHODS`.
```bash
python model/run_v2.py --list
```
```bash
mkdir -p results/v2 && nohup python model/run_v2.py exp3 --seeds 5 > results/v2/exp3.out 2>&1 &
```
- 결과는 `results/v2/<실험>.csv`에 한 행씩 바로 기록된다. 끊기면 같은 명령을 다시 실행하면 끝난 (인스턴스, 방법, seed)는 건너뛴다.
- `--sizes 120x3 120x6`, `--problems 0 1`, `--methods prop prop_top5`로 나눠서 여러 서버/프로세스에 분산할 수 있다. 단, **계산 시간을 비교하는 실험(실험 3)은 한 서버에서** 돌려야 공정하다.
- 모든 해는 검증기로 검사되어 `valid` 열에 남는다. `False`가 있으면 알려주세요.
- 실행 메타데이터(git 커밋, 설정)는 `results/v2/<실험>.meta.jsonl`.

## 분석
```bash
python model/analyze_v2.py results/v2/exp3.csv --ref prop --out docs/exp3_summary.md
```
배치 수와 E/T를 나눠서(인스턴스별 최고해 기준) 요약하고 Friedman/Wilcoxon 검정을 붙인다.

## 결과 올리기
```bash
git add results/v2 && git commit -m "Add v2 results" && git push
```

## 예상 시간 (4코어 기준, 파일럿 측정값으로 추정 — 파일럿 후 갱신)
- 1단계 OBRKGA: job 30개 약 5초, 60개 약 30초, 120개 약 90초 (조기 종료 30세대)
- CP: 인스턴스당 10초 (상위 5개는 2초×5 + 후보 추출)
- 실험 3 (8개 방법 × 30 인스턴스 × seed 5): 약 9시간. 코어가 많으면 GA 평가가 병렬이라 줄어든다.
