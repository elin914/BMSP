# 진행 보고 (자율 작업, 2026-12-11 15:13–19:10 UTC)

> 작성 중. 파일럿 결과가 들어오면 갱신한다.

## 한 일
- 계획·결정·점검 문서: `plan.md`, `decisions.md`, `code_audit.md`, `manuscript_changes.md`, `formulation.md`
- 선행연구: `literature/references_check.md`, `literature/literature_matrix.md` (서브에이전트)
- 실데이터 점검: `case_study/data_audit.md` (서브에이전트)
- 코드 (`paper/revision`)
  - GA 평가 예산·시간 제한, 평가 횟수 기록, 상위 k개 후보 추출
  - 1단계 대리 목적함수(relaxed, due_dev, release_dev, both_dev), 공간 우선 묶기(GBFF)
  - 인스턴스: 패밀리별 job 수 나머지 분배, job 번호 섞기 옵션
  - CP: 넓은 시작 범위 옵션, (v2 설정) 웜스타트·end_eval
  - 정확해 모델(OR-Tools CP-SAT), 사례연구 v2(`real_v2.py`), 본 실험 실행기(`run_v2.py`), 분석(`analyze_v2.py`, `analyze_pilots.py`)
  - 버그 수정: 새 배치를 열 때 회전 확인 누락(실데이터에서 갑판 밖 배치)

## 파일럿 결과
(작성 예정)

## 결정한 것 / 정해주셔야 할 것
(작성 예정)
