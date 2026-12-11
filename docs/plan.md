# 논문 개정 진행 계획

원고: "A Hierarchical OBRKGA-CP Framework for 2D Parallel Batch Machine Scheduling Problem under Practical Constraints" v2.1
작업 브랜치: `paper/revision` (main 머지 안 함). 결정 기록은 [`decisions.md`](decisions.md), 진행 보고는 [`progress_report.md`](progress_report.md).

## 원칙
- 기존 흐름(문제 정의 → 프레임워크 → 실험 → 사례)은 유지하되 새 버전으로 다시 만든다. 예전 숫자는 참고만 한다.
- 덧붙이기보다 바꾸고 빼기. 실험 수는 늘리지 않는다.
- 파일럿 결과로 판단하고, 약한 요소는 과감히 빼거나 대체한다. 이유는 decisions.md에 남긴다.
- 모든 결과는 검증기(`model/validate.py`)를 통과한 것만 쓴다. 비교하는 방법은 같은 조기 종료·같은 평가 예산·같은 기계.

## 핵심 주장 (decisions.md D2)
GA는 빠른 휴리스틱(HBFF+RCBS)으로 묶음을 탐색하고, 시간 관련 제약은 CP가 정확히 결정한다.
- A 역할 분담(공간=GA, 시간=CP) / B 새 시간 제약은 CP에만 추가 / C CP가 상위 k개 후보 중 최종 결정(파일럿 후)

## 단계
| 단계 | 내용 | 산출물 | 상태 |
|---|---|---|---|
| 0 | 브랜치, 문서, 실험 기반 | docs/, `model/pilots.py` | 완료 |
| 1 | 선행연구 검증: 참고문헌 서지, 문헌 매트릭스, 경쟁 연구 | `docs/literature/` | 1차 완료(색인·초록 기준, 원문 확인 필요) |
| 2 | 방법 명세 ↔ 코드 점검 | `docs/code_audit.md`, `docs/case_study/data_audit.md` | 완료 |
| 3 | 코드 수정·기능 추가 | 커밋 단위 | 완료(본 실험용 실행기·분석 포함) |
| 4 | 파일럿: CP 단계, 1단계 평가, OED, 묶기 규칙, 정확해, 실데이터 | `results/v2_pilots/`, `progress_report.md` | 완료 |
| 5 | 본 실험 설계 확정 및 실행 (서버 권장) | `run_v2.py`, `run_guide.md` | 설계안 작성, 사용자 결정 대기 |
| 6 | 원고 수정 (섹션별 변경 목록 → 반영) | 변경 목록 문서 | 대기 |
| 7 | 투고 준비 (숫자 자동 대조, 재현 패키지) | | 대기 |

## 본 실험 초안 (파일럿 후 확정)
- 실험 1 (핵심): 1단계 평가 방식 비교 — 대리 목적함수 vs RCBS, 최종 CP 결과 기준 + RCBS–CP 순위 일치도
- 실험 2 (축소): GA 구성요소 — 평가 예산 동일, job 번호 섞은 인스턴스
- 실험 3: 대안 비교 — 규칙 기반+CP, SA/TS+CP, GA+GA, 제안(GA+CP, top-k 여부) / 요약 표 1개 + 부록
- 사례: 실데이터 기반 인스턴스 + 실제 시간 제약을 CP에만 추가
- 지표: 배치 수와 E/T를 분리, 인스턴스별 최고해(BKS) 기준 RPD, Friedman/Wilcoxon
