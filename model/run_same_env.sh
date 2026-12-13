#!/bin/bash
# 같은 환경 재실행 (decisions.md D36): 원고에 보고하는 모든 실험을 인스턴스 번호 P(0~4)별로 한 기계에서 돌린다.
# 한 인스턴스의 모든 방법이 같은 기계에서 돌므로 쌍별 비교는 모두 같은 기계 결과다.
#   bash model/run_same_env.sh P            # 결과: results/v3e/pP/
#   TEST=1 bash model/run_same_env.sh P     # 빠른 점검: 30x3, seed 1, 결과는 results/v3e_test/pP/
# 다시 실행하면 끝난 단계(.done_*)와 끝난 실행은 건너뛴다. 모든 단계가 끝나면 ALL_DONE을 출력한다.
# PUSH_BRANCH가 있으면 단계마다 결과를 커밋해 그 브랜치로 push한다.
set -u
P=$1
cd "$(dirname "$0")/.."
if [ "${TEST:-0}" = 1 ]; then
  OUT=results/v3e_test/p$P; SIZES="--sizes 30x3"; S5=1; S3=1; MONTHS="4"; EXS="--repeats 1"
else
  OUT=results/v3e/p$P; SIZES=""; S5=5; S3=3; MONTHS="$((2 + 2 * P)) $((3 + 2 * P))"; EXS="--repeats 2"
fi
mkdir -p "$OUT"
[ -f "$OUT/machine.txt" ] || lscpu > "$OUT/machine.txt"
PY="python3 -u"
F="--fitness mix --problems $P"

save() {
  if [ -n "${PUSH_BRANCH:-}" ]; then
    git add "$OUT" >/dev/null 2>&1
    git commit -q -m "v3e p$P: $1" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01NkYPAvqSQ2x8WxSEgqkzGG" >/dev/null 2>&1
    for i in 1 2 3 4; do git push -q origin "HEAD:refs/heads/$PUSH_BRANCH" >/dev/null 2>&1 && break; sleep $((2 ** i)); done
  fi
}

step() {   # step 이름 명령...
  local name=$1; shift
  if [ -f "$OUT/.done_$name" ]; then return; fi
  echo "[$(date +%H:%M:%S)] start $name" | tee -a "$OUT/progress.txt"
  "$@" 2>&1 | grep --line-buffered -v "Final objective" >> "$OUT/$name.out"
  touch "$OUT/.done_$name"
  echo "[$(date +%H:%M:%S)] done $name" | tee -a "$OUT/progress.txt"
  save "$name"
}

# 실험 1: 1단계 평가 4종 (prop = mix). prop의 seed 42~44는 실험 3의 top-1로도 쓴다.
step exp1 $PY model/run_v2.py exp1 --methods prop sur_rcbs sur_relaxed sur_due_dev --seeds $S5 $F $SIZES --out $OUT/exp1.csv
# 실험 3: 확률적 방법 (seed 3개)
step exp3 $PY model/run_v2.py exp3 --methods prop_top5p gaga sima_cp tabu_cp sima_eq tabu_eq --seeds $S3 $F $SIZES --out $OUT/exp3.csv
# 실험 3: 규칙 기반 (결정적, 한 번)
step rules $PY model/run_v2.py exp3 --methods edd_cp sst_cp la_cp $F $SIZES --out $OUT/rules.csv
# 문헌 방법: ALNS + CP (seed 3개), BATC, BATC + CP, CP-SAT 120초 (결정적)
step alns $PY model/run_v2.py ext --methods alns_cp --seeds $S3 $F $SIZES --out $OUT/alns.csv
step ext $PY model/run_v2.py ext --methods batc batc_cp cpsat120 $F $SIZES --out $OUT/ext.csv
# 같은 120초 비교 (seed 42만)
step timematch $PY model/run_v2.py timematch --methods prop_t120 alns_t120 --seeds 1 $F $SIZES --out $OUT/timematch.csv
# 5.8절: 패킹 규칙, 같은 예산의 GA 변형
step supp $PY model/run_v2.py supp --methods prop_gbff rkga_b30k brkga_b30k obrkga_b30k --seeds $S3 $F $SIZES --out $OUT/supp.csv
# 5.3절: mix 가중치 0.25 / 0.75
step mixw $PY model/run_v2.py mixw --methods sur_mix25 sur_mix75 --seeds $S3 $F $SIZES --out $OUT/mixw.csv
# 실험 2, 2b: CP 단계 분석
step exp2 $PY model/run_exp2.py --seeds $S3 $F $SIZES --out $OUT/exp2_cp
if [ -n "$SIZES" ]; then E2B="$SIZES"; else E2B="--sizes 30x3 30x6 60x3 60x6 120x3 120x6"; fi
step exp2b $PY model/run_exp2b.py --seeds $S3 $F $E2B --out $OUT/exp2b_cp
# 실험 4: 소규모 정확해 비교
step exact $PY model/run_exact_small.py --problems $P $EXS --out $OUT/exact_small.csv
# 사례 연구: 창 2개 (P=0: 2·3월, P=1: 4·5월, ...)
step case $PY model/run_case.py --months $MONTHS --seeds $S3 --fitness mix --out $OUT/case.csv

n_done=$(ls "$OUT"/.done_* 2>/dev/null | wc -l)
if [ "$n_done" -ge 12 ]; then echo ALL_DONE; else echo "steps done: $n_done/12"; fi
