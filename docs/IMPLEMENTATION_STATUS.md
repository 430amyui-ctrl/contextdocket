# CONTEXTDOCKET v0.1.0 · Release Fast Track

초기 공개판 v0.1.0. 초기 기능 66개 및 기존 SDK 연동 검증 1개 유지. 전체 130개 중 67개 검증, 1개 부분 구현, 1개 통합 대기, 61개 미착수. MIT 저작권자는 430amyui-ctrl이다. [PyPI](https://pypi.org/project/contextdocket/0.1.0/)와 [GitHub Release](https://github.com/430amyui-ctrl/contextdocket/releases/tag/v0.1.0)에 게시했다. 새 Windows / CPython 3.15.2 가상환경에서 PyPI 설치, CLI 버전, 프로젝트 초기화와 스캔을 확인했다.

[GitHub 호환성 CI](https://github.com/430amyui-ctrl/contextdocket/actions/runs/49809664342)에서 Windows 및 Ubuntu의 Python 3.11~3.15 총 10개 조합이 통과했다. macOS 5개는 호스팅 러너 미배정으로 실행 전에 취소돼 미검증 상태를 유지한다. [패키지 검사](https://github.com/430amyui-ctrl/contextdocket/actions/runs/49809664365)는 통과했다. 기존 기능별 검증 수치는 유지한다.

## 이전 05-F 기록 · CONTEXTDOCKET v0.0.6 · PHASE 05-F

2026-12-16 · Windows / CPython 3.15.2 · 로컬 PASS · 미공개

| 범위 | 검증 | 부분 구현 | 통합 대기 | 미착수 |
|---|---:|---:|---:|---:|
| 전체 130 | 67 | 1 | 1 | 61 |
| 초기 66 | 66 | 0 | 0 | 0 |
| 후속 64 | 1 | 1 | 1 | 61 |

AU-06 외부 Python 연동을 로컬 검증했다. AU-01은 설정 및 정적 검사, AU-05는 합성 프로젝트의 파일 기반 자동 검사까지 진행했다. GitHub 러너 결과와 현장 사용자 사례는 집계하지 않았다. SQLite는 스키마 5, JSON 데이터는 버전 1을 유지한다.

## 이전 05-E 기록 · CONTEXTDOCKET v0.0.5 · PHASE 05-E

2026-12-16 · Windows / CPython 3.15.2 · 로컬 단계 PASS · 미공개

| 범위 | 검증 | 부분 | 통합 대기 | 미착수 | 검증률 |
|---|---:|---:|---:|---:|---:|
| 전체 130 | 66 | 0 | 0 | 64 | 50.8% |
| 초기 66 | 66 | 0 | 0 | 0 | 100% |
| 후속 64 | 0 | 0 | 0 | 64 | 0% |

기존 검증 44개와 신규 20개, 실제 문서로 통합 검증한 CL-06과 PS-07을 합산했다. 05-E 행은 src/contextdocket/ 모듈 및 tests/test_handoff.py의 test_ 접두사를 생략한 함수다. 실제 출력은 [Markdown](../examples/HANDOFF.md)과 [JSON](../examples/PROJECT_STATE.json), 검사 환경 및 미검증 범위는 [개발 기록](DEV_LOG.md)에 있다. 기능 행은 현재 상태이고 이전 요약은 당시 수치다. 05-F는 계획 단계다.

## 이전 05-D 기록 · CONTEXTDOCKET v0.0.4 · PHASE 05-D

2026-12-16 · Windows / Python 3.15.2 · 단계 PASS · 미공개

| 범위 | 검증 | 통합 대기 | 미착수 | 검증률 |
|---|---:|---:|---:|---:|
| 전체 130 | 44 | 2 | 84 | 33.8% |
| 초기 66 | 44 | 2 | 20 | 66.7% |
| 후속 64 | 0 | 0 | 64 | 0% |

기존 36개와 CL-01~05, PS-02, PS-03, PS-06을 합산했다. 탐지 범위는 SECURITY.md 및 tests/test_safety.py에서 검사한 패턴에 한한다. CL-06과 PS-07은 독립 검사만 통과해 분자에서 제외했다. 05-D 근거의 모듈은 src/contextdocket/ 아래이며 테스트는 tests/test_safety.py에서 test_를 붙여 찾는다. 스키마 전환 근거는 test_v3_migration이다. 이전 단계 수치는 당시 기록이다.

## 이전 05-C 기록 · CONTEXTDOCKET v0.0.3 · PHASE 05-C

2026-12-16 · Windows / Python 3.15.2 · **단계 PASS** · 미공개

| 범위 | 검증 | 부분 | 미착수 | 검증률 |
|---|---:|---:|---:|---:|
| 전체 130 | 36 | 3 | 91 | 27.7% |
| 초기 66 | 36 | 3 | 27 | 54.5% |
| 후속 64 | 0 | 0 | 64 | 0% |

PC-01~07, CD-01~04의 근거는 src/contextdocket/의 모듈과 tests/test_proof.py의 test_ 접두사를 생략한 함수다. proof_cli.py는 CLI, storage.py는 스키마 3을 담당한다. 백업과 트랜잭션은 test_v2_backup_and_rollback에서 확인했다. 조건과 파일 변경 시 결과를 무효화하는 기본 보호를 포함했다. PC-08 전체와 HI-02는 이번 단계 집계에서 제외했다. PS-02, PS-03, PS-06은 부분 상태다. [개발 기록](DEV_LOG.md)에 환경별 검사와 제한을 기록했다.

## 이전 05-B 기록 · CONTEXTDOCKET 0.0.2 · PHASE 05-B

2026-12-16 · Windows / Python 3.15.2 · 단계 PASS

| 범위 | 검증 | 부분 | 미착수 | 검증률 |
|---|---:|---:|---:|---:|
| 전체 130 | 25 | 3 | 102 | 19.2% |
| 초기 66 | 25 | 3 | 38 | 37.9% |
| 후속 64 | 0 | 0 | 64 | 0% |

TL-01~08의 테스트는 tests/test_ledger.py에서 test_를 붙여 찾을 수 있다. 스키마 1 보존 및 실패 롤백은 test_migration에서 검증했다. 완료 조건과 근거의 등록만 지원하며 자동 검증은 후속 단계다. PS-02, PS-03, PS-06은 원장 입력과 출력의 회귀 검사를 추가했지만 부분 상태를 유지한다.

## 이전 단계 기록

### CONTEXTDOCKET 0.0.1 · PHASE 05-A

2026-12-16 Windows / Python 3.15.2 환경에서 17개 ID의 이번 단계 수용 조건 검증, 3개 부분 구현, 110개 미착수. 전체 130개 중 초기 66개, 후속 64개. 공개 버전 승인 전이며 다른 운영체제와 Python 버전은 미검증이다.

근거 열의 왼쪽은 src/contextdocket/ 아래 .py 모듈, 오른쪽은 tests/test_phase_a.py 내 test_ 접두사를 생략한 함수명이다. WS-03은 초기 이름 지정과 생성 시각 조회, WS-04 및 PR-03은 직접 편집하는 TOML 기준이다. RS-03~05는 Python과 JS 계열의 정적 추정이다. PS-01/04/05는 스캐너 적용 범위에서 검증했다. 상태별 한계와 재현 절차는 [개발 기록](DEV_LOG.md)에 있다.

## 현재 기능별 상태

| ID | 기능 | 범위 | 상태 | 모듈 / 테스트 | 제약 및 다음 조치 |
|---|---|---|---|---|---|
| WS-01 | 프로젝트 초기화 | Initial | 05-A 검증 | core / workspace, corrupt_storage | 05-E 회귀 통과. 이후 회귀 유지 |
| WS-02 | 기존 프로젝트 불러오기 | Initial | 05-A 검증 | core / workspace, privacy | 05-E 회귀 통과. 이후 회귀 유지 |
| WS-03 | 프로젝트 기본 정보 관리 | Initial | 05-A 검증 | core / workspace, sanitized_error | 05-E 회귀 통과. 이후 회귀 유지 |
| WS-04 | 프로젝트별 설정 저장 | Initial | 05-A 검증 | core / settings, workspace | 05-E 회귀 통과. 이후 회귀 유지 |
| WS-05 | 다중 프로젝트 관리 | Later | 미착수 | — | 후속 범위 승인 대기 |
| WS-06 | 최근 작업 프로젝트 | Later | 미착수 | — | 후속 범위 승인 대기 |
| WS-07 | 프로젝트 검색 및 분류 | Later | 미착수 | — | 후속 범위 승인 대기 |
| WS-08 | 프로젝트 설정 복제 | Later | 미착수 | — | 후속 범위 승인 대기 |
| WS-09 | 작업 환경 상태 검사 | Later | 미착수 | — | 후속 범위 승인 대기 |
| WS-10 | 프로젝트 보관 및 관리 기록 제거 | Later | 미착수 | — | 후속 범위 승인 대기 |
| RS-01 | 디렉터리 구조 분석 | Initial | 05-A 검증 | scanner / inventory, limits, deadline_and_unknown | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-02 | 파일 유형 및 사용 언어 식별 | Initial | 05-A 검증 | scanner / inventory, limits, deadline_and_unknown | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-03 | 기술 스택 및 프레임워크 추정 | Initial | 05-A 검증 | scanner / inventory, limits, deadline_and_unknown | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-04 | 의존성 및 패키지 정보 분석 | Initial | 05-A 검증 | scanner / inventory, limits, deadline_and_unknown | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-05 | 주요 실행 파일 식별 | Initial | 05-A 검증 | scanner / inventory, limits, deadline_and_unknown | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-06 | Git 브랜치 및 커밋 분석 | Initial | 05-A 검증 | gitinfo / git, git_linked_executable | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-07 | Git 추가·수정·삭제 파일 분석 | Initial | 05-A 검증 | gitinfo / git, git_linked_executable | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-08 | TODO·FIXME·HACK 추출 | Initial | 05-A 검증 | scanner / inventory, limits, deadline_and_unknown | 05-E 회귀 통과. 이후 회귀 유지 |
| RS-09 | 함수·클래스·모듈 구조 분석 | Later | 미착수 | — | 후속 범위 승인 대기 |
| RS-10 | 파일 간 의존 관계 시각화 | Later | 미착수 | — | 후속 범위 승인 대기 |
| RS-11 | 대형 프로젝트 분할 분석 | Later | 미착수 | — | 후속 범위 승인 대기 |
| RS-12 | 모노레포 하위 프로젝트 분석 | Later | 미착수 | — | 후속 범위 승인 대기 |
| TL-01 | 개발 작업 등록 | Initial | 05-B 검증 | ledger, task_cli, storage / restart, long_input_and_relations | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-02 | 작업 고유 ID 자동 생성 | Initial | 05-B 검증 | ledger, task_cli, storage / concurrent_ids, restart | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-03 | 원본 개발 지시사항 저장 | Initial | 05-B 검증 | ledger, task_cli, storage / long_input_and_relations, redaction_and_sql | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-04 | 작업 완료 조건 등록 | Initial | 05-B 검증 | ledger, task_cli, storage / criteria_and_evidence | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-05 | 관련 파일 지정 | Initial | 05-B 검증 | ledger, task_cli, storage / long_input_and_relations, unsafe_paths, link_rejection | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-06 | 작업 진행 상태 변경 | Initial | 05-B 검증 | ledger, task_cli, storage / progress_counts_and_sort, locales_narrow | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-07 | 구현 근거 연결 | Initial | 05-B 검증 | ledger, task_cli, storage / criteria_and_evidence, redaction_and_sql | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-08 | 작업 우선순위 설정 | Initial | 05-B 검증 | ledger, task_cli, storage / progress_counts_and_sort | 05-E 회귀 통과. 이후 회귀 유지 |
| TL-09 | 상위·하위 작업 연결 | Later | 미착수 | — | 후속 범위 승인 대기 |
| TL-10 | 작업 간 의존성 설정 | Later | 미착수 | — | 후속 범위 승인 대기 |
| TL-11 | 작업 이력 및 담당 AI 기록 | Later | 미착수 | — | 후속 범위 승인 대기 |
| TL-12 | 중복 작업 탐지 | Later | 미착수 | — | 후속 범위 승인 대기 |
| TL-13 | 작업 일괄 가져오기 | Later | 미착수 | — | 후속 범위 승인 대기 |
| TL-14 | 작업 검색·필터·분류 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PC-01 | 관련 파일 존재 여부 확인 | Initial | 05-C 검증 | proof, checks / files_and_decisions, boundaries_and_unavailable | 05-E 회귀 통과. 이후 회귀 유지 |
| PC-02 | 지정 파일 변경 여부 확인 | Initial | 05-C 검증 | proof, checks / baselines | 05-E 회귀 통과. 이후 회귀 유지 |
| PC-03 | 지정 문자열 및 코드 패턴 검사 | Initial | 05-C 검증 | proof, checks / files_and_decisions, limits_and_inert_text | 05-E 회귀 통과. 이후 회귀 유지 |
| PC-04 | 테스트 실행 결과 기록 | Initial | 05-C 검증 | proof, checks / actual_pytest, human_and_import, explicit_consent_and_target, denied_noninteractive | 05-E 회귀 통과. 이후 회귀 유지 |
| PC-05 | 완료 조건별 검증 결과 | Initial | 05-C 검증 | proof, checks / files_and_decisions, human_and_import | 05-E 회귀 통과. 이후 회귀 유지 |
| PC-06 | 완료 보고와 검증 결과 불일치 탐지 | Initial | 05-C 검증 | proof, checks / staleness_and_reports | 05-E 회귀 통과. 이후 회귀 유지 |
| PC-07 | 검증 근거 및 위치 기록 | Initial | 05-C 검증 | proof, checks / staleness_and_reports, files_and_decisions | 05-E 회귀 통과. 이후 회귀 유지 |
| PC-08 | 이전 검증 결과 유효성 확인 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PC-09 | 함수 및 클래스 구현 검사 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PC-10 | 회귀 테스트 결과 비교 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PC-11 | 수동 검증 항목 관리 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PC-12 | 전체 프로젝트 검증 보고서 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CD-01 | 프로젝트 상태 스냅숏 생성 | Initial | 05-C 검증 | snapshots, proof / diff_and_exclusions, snapshot_project_and_rollback | 05-E 회귀 통과. 이후 회귀 유지 |
| CD-02 | 이전 스냅숏 불러오기 | Initial | 05-C 검증 | snapshots, proof / snapshot_project_and_rollback, diff_and_exclusions | 05-E 회귀 통과. 이후 회귀 유지 |
| CD-03 | 추가·삭제·수정 파일 비교 | Initial | 05-C 검증 | snapshots, proof / diff_and_exclusions, boundaries_and_unavailable | 05-E 회귀 통과. 이후 회귀 유지 |
| CD-04 | 작업 상태 변경 비교 | Initial | 05-C 검증 | snapshots, proof / diff_and_exclusions, staleness_and_reports | 05-E 회귀 통과. 이후 회귀 유지 |
| CD-05 | 개발 규칙 변경 비교 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CD-06 | 의존성 변경 비교 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CD-07 | 설정 파일 변경 비교 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CD-08 | 테스트 결과 변화 비교 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CD-09 | 코드 변경 상세 비교 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CD-10 | 장기간 개발 상태 변화 추적 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CL-01 | 개발 규칙 등록 | Initial | 05-D 검증 | constraints, safety_cli / lock_ids_and_ownership, directory_and_tasks | 05-E 회귀 통과. 이후 회귀 유지 |
| CL-02 | 변경 금지 파일 지정 | Initial | 05-D 검증 | constraints, safety_cli / file_lifecycle, incomplete_and_unsafe | 05-E 회귀 통과. 이후 회귀 유지 |
| CL-03 | 변경 금지 디렉터리 지정 | Initial | 05-D 검증 | constraints, safety_cli / directory_and_tasks, limits_and_links | 05-E 회귀 통과. 이후 회귀 유지 |
| CL-04 | 보호 대상 파일 해시 기록 | Initial | 05-D 검증 | constraints, safety_cli / file_lifecycle, changed_during_review | 05-E 회귀 통과. 이후 회귀 유지 |
| CL-05 | 보호 대상 변경 감지 | Initial | 05-D 검증 | constraints, safety_cli / directory_and_tasks, changed_during_review, incomplete_and_unsafe | 05-E 회귀 통과. 이후 회귀 유지 |
| CL-06 | 인수인계 시 개발 규칙 자동 포함 | Initial | 05-E 검증 | constraints, handoff / rules_and_privacy, scopes_and_proof | Windows 검증. 호환성 및 보안 후속 검수 |
| CL-07 | 예외 변경 승인 기록 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CL-08 | 함수 및 코드 블록 단위 보호 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CL-09 | 보호 규칙 충돌 탐지 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CL-10 | 규칙 위반 발생 이력 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HE-01 | 전체 인수인계 문서 생성 | Initial | 05-E 검증 | handoff, proof / scopes_and_proof, review_sources_and_exact_rules | Windows 검증. 호환성 및 보안 후속 검수 |
| HE-02 | 특정 작업 인수인계 | Initial | 05-E 검증 | handoff, proof / scopes_and_proof, review_sources_and_exact_rules | Windows 검증. 호환성 및 보안 후속 검수 |
| HE-03 | 미완료 작업 인수인계 | Initial | 05-E 검증 | handoff, proof / scopes_and_proof, review_sources_and_exact_rules | Windows 검증. 호환성 및 보안 후속 검수 |
| HE-04 | Markdown 내보내기 | Initial | 05-E 검증 | render, exports / scopes_and_proof, rules_and_privacy, empty_and_locales | Windows 검증. 호환성 및 보안 후속 검수 |
| HE-05 | JSON 내보내기 | Initial | 05-E 검증 | render, exports / scopes_and_proof, rules_and_privacy, empty_and_locales | Windows 검증. 호환성 및 보안 후속 검수 |
| HE-06 | 이전 작업 및 검증 근거 포함 | Initial | 05-E 검증 | handoff, proof / scopes_and_proof, review_sources_and_exact_rules | Windows 검증. 호환성 및 보안 후속 검수 |
| HE-07 | 오류 수정 전용 인수인계 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HE-08 | 기능 추가 전용 인수인계 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HE-09 | 리팩터링 전용 인수인계 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HE-10 | 신규 개발자 온보딩 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HE-11 | 사용자 지정 문서 서식 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HE-12 | 인수인계 결과 미리보기 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CO-01 | 불필요한 파일 자동 제외 | Initial | 05-E 검증 | handoff, snapshots / exclusions_and_duplicates, review_sources_and_exact_rules, scopes_and_proof | Windows 검증. 호환성 및 보안 후속 검수 |
| CO-02 | 중복 정보 제거 | Initial | 05-E 검증 | handoff, snapshots / exclusions_and_duplicates, review_sources_and_exact_rules, scopes_and_proof | Windows 검증. 호환성 및 보안 후속 검수 |
| CO-03 | 최대 내보내기 분량 설정 | Initial | 05-E 검증 | handoff, render / profiles_and_budget, scopes_and_proof | Windows 검증. 호환성 및 보안 후속 검수 |
| CO-04 | 작업 관련 정보 우선 배치 | Initial | 05-E 검증 | handoff, render / profiles_and_budget, scopes_and_proof | Windows 검증. 호환성 및 보안 후속 검수 |
| CO-05 | AI별 토큰 수 추정 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CO-06 | 관련 소스코드 자동 선별 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CO-07 | 컨텍스트 분할 및 순차 전달 | Later | 미착수 | — | 후속 범위 승인 대기 |
| CO-08 | 프로젝트 규모별 최적화 정책 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AA-01 | 범용 AI 인수인계 형식 | Initial | 05-E 검증 | render / adapters_and_inert_data | Windows 검증. 호환성 및 보안 후속 검수 |
| AA-02 | Codex용 인수인계 형식 | Initial | 05-E 검증 | render / adapters_and_inert_data | Windows 검증. 호환성 및 보안 후속 검수 |
| AA-03 | Claude Code용 인수인계 형식 | Initial | 05-E 검증 | render / adapters_and_inert_data | Windows 검증. 호환성 및 보안 후속 검수 |
| AA-04 | Cursor용 인수인계 형식 | Initial | 05-E 검증 | render / adapters_and_inert_data | Windows 검증. 호환성 및 보안 후속 검수 |
| AA-05 | Gemini CLI용 인수인계 형식 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AA-06 | GitHub Copilot용 인수인계 형식 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AA-07 | OpenCode용 인수인계 형식 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AA-08 | 사용자 지정 AI 어댑터 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PS-01 | 환경 변수 파일 기본 제외 | Initial | 05-A 검증 | privacy / privacy, git | 05-E 회귀 통과. 이후 회귀 유지 |
| PS-02 | API 키 패턴 탐지 | Initial | 05-D 검증 | shield, scanner, privacy / provider_matrix, private_writes_and_output | 05-E 회귀 통과. 이후 회귀 유지 |
| PS-03 | 비밀번호·인증 토큰 패턴 탐지 | Initial | 05-D 검증 | shield, scanner, privacy / formats_and_context, provider_matrix | 05-E 회귀 통과. 이후 회귀 유지 |
| PS-04 | 인증서 및 개인키 제외 | Initial | 05-A 검증 | privacy / privacy | 05-E 회귀 통과. 이후 회귀 유지 |
| PS-05 | 사용자 지정 제외 경로 | Initial | 05-A 검증 | privacy / privacy, settings | 05-E 회귀 통과. 이후 회귀 유지 |
| PS-06 | 민감 정보 마스킹 | Initial | 05-D 검증 | shield, scanner, privacy / formats_and_context, private_writes_and_output, final_output | 05-E 회귀 통과. 이후 회귀 유지 |
| PS-07 | 내보내기 직전 최종 검사 | Initial | 05-E 검증 | shield, exports, render / rules_and_privacy, fail_closed, staged_change_rejected, approval_and_cleanup, history_and_preferences | Windows 검증. 호환성 및 보안 후속 검수 |
| PS-08 | 개인정보 패턴 탐지 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PS-09 | 민감 정보 검사 보고서 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PS-10 | 사용자 지정 보안 정책 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HI-01 | 인수인계 생성 이력 저장 | Initial | 05-E 검증 | exports, storage, snapshots / history_and_preferences, scopes_and_proof, v4_upgrade | Windows 검증. 호환성 및 보안 후속 검수 |
| HI-02 | 프로젝트 상태 기록 저장 | Initial | 05-E 검증 | exports, storage, snapshots / history_and_preferences, scopes_and_proof, v4_upgrade | Windows 검증. 호환성 및 보안 후속 검수 |
| HI-03 | 이전 인수인계 기록 조회 | Initial | 05-E 검증 | exports, storage, snapshots / history_and_preferences, scopes_and_proof, v4_upgrade | Windows 검증. 호환성 및 보안 후속 검수 |
| HI-04 | 기록 검색 및 필터 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HI-05 | 개발 작업 타임라인 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HI-06 | 이전 설정 불러오기 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HI-07 | 기록 백업 및 복원 | Later | 미착수 | — | 후속 범위 승인 대기 |
| HI-08 | 오래된 기록 보관 및 삭제 정책 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AU-01 | GitHub Actions 연동 | Later | 통합 대기 | .github/workflows, examples/github-actions / test_ci_structure, test_ci_exit_codes | 실제 GitHub 호스팅 실행은 PHASE 06에서 확인 |
| AU-02 | Git 커밋 시 상태 기록 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AU-03 | 변경 파일 자동 감지 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AU-04 | 인수인계 문서 자동 갱신 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AU-05 | 자동 검증 실행 | Later | 부분 구현 | examples/github-actions/check.py / test_ci_exit_codes | 로컬 합성 데이터로 종료 코드 검사. 호스팅 실행 및 자동화 운영 검증 대기 |
| AU-06 | 외부 프로그램 연동 API | Later | 05-F 검증 | api.py, examples/python_sdk / test_api_proof_and_constraints, test_api_export_and_privacy | Windows 로컬 설치본 검증 |
| AU-07 | MCP 서버 | Later | 미착수 | — | 후속 범위 승인 대기 |
| AU-08 | 외부 모듈 및 플러그인 지원 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PR-01 | 영어·한국어 전환 | Initial | 05-A 검증 | cli / commands | 05-E 회귀 통과. 이후 회귀 유지 |
| PR-02 | 기본 내보내기 형식 설정 | Initial | 05-E 검증 | handoff, handoff_cli / history_and_preferences, external_and_links | Windows 검증. 호환성 및 보안 후속 검수 |
| PR-03 | 분석 제외 목록 설정 | Initial | 05-A 검증 | core, privacy / settings, privacy | 05-E 회귀 통과. 이후 회귀 유지 |
| PR-04 | 기본 AI 도구 설정 | Initial | 05-E 검증 | handoff, handoff_cli / history_and_preferences, external_and_links | Windows 검증. 호환성 및 보안 후속 검수 |
| PR-05 | 내보내기 경로 설정 | Initial | 05-E 검증 | handoff, handoff_cli / history_and_preferences, external_and_links | Windows 검증. 호환성 및 보안 후속 검수 |
| PR-06 | 데스크톱 화면 및 테마 설정 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PR-07 | 단축키 및 사용자 조작 설정 | Later | 미착수 | — | 후속 범위 승인 대기 |
| PR-08 | 전체 환경 설정 초기화 | Later | 미착수 | — | 후속 범위 승인 대기 |
