# 원고 수정 목록 (v2.1 → v3)

원고 본문은 저장소에 올리지 않고, 고칠 내용만 여기에 정리한다. 파일럿 결과에 따라 바뀌는 항목은 *(파일럿 후)* 로 표시.

## 0. 전체 방향
- 중심 주장: **GA는 빠른 휴리스틱(HBFF+RCBS)으로 묶음을 탐색하고, 시간 관련 제약은 CP가 정확히 결정한다.** (decisions.md D2)
- OED는 기여가 아니라 GA 초기화 구성요소로 (D3). 제목에서 "OBRKGA"를 빼는 것도 검토.
  - 제목 후보: "A GA–CP framework for two-dimensional parallel batch scheduling with time windows and a loading-resource constraint" / "Heuristic search, exact timing: …"
- 예전 수치는 모두 새 실험으로 교체. 표의 RPD 정의를 본문과 일치시킴.

## 1. 서론
- 기여 4개로 재작성: (1) 문제 정의·정식화, (2) GA–CP 역할 분담 프레임워크(+상위 k개 결정 *(파일럿 후)*), (3) HBFF·RCBS, (4) 실데이터 기반 인스턴스에서 CP 확장만으로 실제 제약 반영.
- 응용 예: 반도체 웨이퍼(1D 용량) 대신 조선 블록 바지선 운송, 3D 프린팅 빌드 플레이트, 오토클레이브 등 2D 사례.

## 2. 선행연구 (`docs/literature/` 참고)
- 참고문헌 9건 서지 오류 수정 (`references_check.md`): Fowler & Mönch, Hidri, Hu, Huertas, Mönch, Polyakovskiy, Soares, Zhang(→ Zhang, Shan, Zeng, IEEE T-Rel), Zipfel.
- Hidri et al.은 배치·패킹과 무관 → 삭제 검토. Huertas(ORP, s-batch)는 Huertas(IEEE TSM 2025, p-batch+패밀리)로 교체.
- 추가: Horn et al. ICAPS 2023(배치 수 + 2D + 시간창, LBBD), Gai & Zhou 2026 SSRN(E/T + 2D), Polyakovskiy & M'Hallah 2021 Omega, Nascimento et al. 2024 EJOR(LBBD, 납기), Ham et al. 2017 IEEE TSM(CP, 패밀리, release), Hall et al. 2000(공용 서버), Leung & Wang 2001(직교 GA), Gonçalves & Resende 2013(BRKGA 2D 패킹, maximal space), Kweon et al. 2026 C&OR(조선 블록 바지선 운송 + 2D 적재, 같은 응용 분야), He et al. 2024 J. Sched.
- 구성: 2.1 p-batch(패밀리·시간창) / 2.2 배치 스케줄링의 2D 패킹 / 2.3 해법(BRKGA, CP, 분해, 대리 평가) / 2.4 투입 자원(공용 서버) / 2.5 위치 설정 + 표 1 갱신.
- 차별점 문장: 패밀리, 회전 있는 2D 패킹, release·due, 단일 투입 자원, (배치 수 → E/T) 사전식 목적을 함께 다룬 연구는 없음. 가장 가까운 연구와의 차이를 직접 서술(Hu 2024, Zhang 2023, Horn 2023, Gai & Zhou 2026).

## 3. 문제 정의
- 목적함수를 사전식으로 정의 (W_bin 가중합 → (배치 수, E/T) 사전식). 한계 절의 "W_bin 민감도 미수행" 삭제.
- RC = 배치 투입에 필요한 단일 자원(크레인·작업자), 투입 1단위 시간 → 공용 서버 관점으로 정의. 그림 1 자원 그래프의 t=4 피크를 t=2로 수정.
- 정식화: 현재 식은 선형이 아님(절댓값×이진, 지시함수 합, 논리합, ≠). 선형화하거나 "개념 모델"로 명시. 식 (7) 첨자 조건, 식 (10) ∀t 누락, ρ_j 정의의 "job b" 오타 수정. 이산 시간(정수 시작 시각) 명시.

## 4. 방법
- 4.2 OED: 실제 구현(최대 4000개 추출 → 평가 → 상위 선택) 그대로 서술. "해 공간을 균일하게 덮는다" 표현 완화. 모든 GA에 휴리스틱 초기해 4개(EDD, SST, SA, LA)가 들어간다는 점 명시. *(OED 서술 수준은 파일럿 후)*
- 4.3 HBFF: 평균 납기 기준 배치 정렬, 패밀리 최소 job 면적 기반 EMS 가지치기 추가 서술.
- 4.4 RCBS: 각 기계의 맨 앞에만 삽입하는 역방향 구조, 짝수 개일 때 중앙값 규칙 명시.
- 4.5 GA: RKGA는 토너먼트 선택 GA로, BRKGA 두 번째 부모가 비엘리트 토너먼트라는 점 명시(또는 표준으로 변경).
- 4.6 CP: end_eval(구간 선형 비용), 웜스타트(RCBS 해), 시작 시각 상한 정의, 기계 배정은 풀이 후 탐욕적 배정(동일 기계라 항상 가능). 시간 제한 안의 결과이므로 "최적 보장" 표현 삭제, 최적 증명 비율 보고.
- 상위 k개 후보 결정 *(파일럿 후)*.

## 5. 실험 *(파일럿 후 확정)*
- 인스턴스 생성식(표 8)을 코드와 일치: release 상한 α·Σp_j·(평균 면적)/(mWH), 패밀리별 job 균등 배분, job 번호 무작위.
- 지표: 배치 수 차이와 E/T RPD를 분리, 인스턴스별 최고해(BKS) 공통 기준, Friedman/Wilcoxon.
- 실험 1: 1단계 평가 방식(대리 목적함수 vs RCBS) → 최종 CP 결과로 비교 + RCBS–CP 순위 일치도.
- 실험 2: GA 구성요소(평가 예산 동일, 같은 조기 종료).
- 실험 3: 대안 비교 요약 표 1개 + 세부는 부록. 시간 비교는 같은 기계에서.

## 6. 사례
- "수작업 계획 대비"가 아니라 "실데이터 기반 인스턴스 + 실제 시간 제약을 CP에만 추가"로 재구성 (D5). 데이터 전처리 규칙(블록 묶기, release 정의, 스케일링)을 가정으로 명시.
- 구간 금지 제약 서술과 코드 일치, 날짜 단위 수정 후 재실행. 표 20의 G3 값(1단계 값이 들어감) 등 오류는 새 결과로 대체.

## 7. 결론
- 한계·향후 연구: 정밀 분해(LBBD) 비교, 비동일 기계, 3D, 동적 환경.
