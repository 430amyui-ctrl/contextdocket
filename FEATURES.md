# Feature registry
130 total / 66 initial / 64 later. Initial = v0.1.0; Later = not required for v0.1.0. All currently PLANNED. Each ID must link to real tests/evidence before VERIFIED. A security-critical preview/approval (HE-12 minimal CLI) and basic staleness guard (PC-08 minimal) are cross-cutting release gates, not a claim that the full later features are implemented.

## Workspace
| ID | 기능 | 범위 |
|---|---|---|
| WS-01 | 프로젝트 초기화 | Initial |
| WS-02 | 기존 프로젝트 불러오기 | Initial |
| WS-03 | 프로젝트 기본 정보 관리 | Initial |
| WS-04 | 프로젝트별 설정 저장 | Initial |
| WS-05 | 다중 프로젝트 관리 | Later |
| WS-06 | 최근 작업 프로젝트 | Later |
| WS-07 | 프로젝트 검색 및 분류 | Later |
| WS-08 | 프로젝트 설정 복제 | Later |
| WS-09 | 작업 환경 상태 검사 | Later |
| WS-10 | 프로젝트 보관 및 관리 기록 제거 | Later |

## Repository Scanner
| ID | 기능 | 범위 |
|---|---|---|
| RS-01 | 디렉터리 구조 분석 | Initial |
| RS-02 | 파일 유형 및 사용 언어 식별 | Initial |
| RS-03 | 기술 스택 및 프레임워크 추정 | Initial |
| RS-04 | 의존성 및 패키지 정보 분석 | Initial |
| RS-05 | 주요 실행 파일 식별 | Initial |
| RS-06 | Git 브랜치 및 커밋 분석 | Initial |
| RS-07 | Git 추가·수정·삭제 파일 분석 | Initial |
| RS-08 | TODO·FIXME·HACK 추출 | Initial |
| RS-09 | 함수·클래스·모듈 구조 분석 | Later |
| RS-10 | 파일 간 의존 관계 시각화 | Later |
| RS-11 | 대형 프로젝트 분할 분석 | Later |
| RS-12 | 모노레포 하위 프로젝트 분석 | Later |

## Task Ledger
| ID | 기능 | 범위 |
|---|---|---|
| TL-01 | 개발 작업 등록 | Initial |
| TL-02 | 작업 고유 ID 자동 생성 | Initial |
| TL-03 | 원본 개발 지시사항 저장 | Initial |
| TL-04 | 작업 완료 조건 등록 | Initial |
| TL-05 | 관련 파일 지정 | Initial |
| TL-06 | 작업 진행 상태 변경 | Initial |
| TL-07 | 구현 근거 연결 | Initial |
| TL-08 | 작업 우선순위 설정 | Initial |
| TL-09 | 상위·하위 작업 연결 | Later |
| TL-10 | 작업 간 의존성 설정 | Later |
| TL-11 | 작업 이력 및 담당 AI 기록 | Later |
| TL-12 | 중복 작업 탐지 | Later |
| TL-13 | 작업 일괄 가져오기 | Later |
| TL-14 | 작업 검색·필터·분류 | Later |

## Proof Check
| ID | 기능 | 범위 |
|---|---|---|
| PC-01 | 관련 파일 존재 여부 확인 | Initial |
| PC-02 | 지정 파일 변경 여부 확인 | Initial |
| PC-03 | 지정 문자열 및 코드 패턴 검사 | Initial |
| PC-04 | 테스트 실행 결과 기록 | Initial |
| PC-05 | 완료 조건별 검증 결과 | Initial |
| PC-06 | 완료 보고와 검증 결과 불일치 탐지 | Initial |
| PC-07 | 검증 근거 및 위치 기록 | Initial |
| PC-08 | 이전 검증 결과 유효성 확인 | Later |
| PC-09 | 함수 및 클래스 구현 검사 | Later |
| PC-10 | 회귀 테스트 결과 비교 | Later |
| PC-11 | 수동 검증 항목 관리 | Later |
| PC-12 | 전체 프로젝트 검증 보고서 | Later |

## Context Diff
| ID | 기능 | 범위 |
|---|---|---|
| CD-01 | 프로젝트 상태 스냅숏 생성 | Initial |
| CD-02 | 이전 스냅숏 불러오기 | Initial |
| CD-03 | 추가·삭제·수정 파일 비교 | Initial |
| CD-04 | 작업 상태 변경 비교 | Initial |
| CD-05 | 개발 규칙 변경 비교 | Later |
| CD-06 | 의존성 변경 비교 | Later |
| CD-07 | 설정 파일 변경 비교 | Later |
| CD-08 | 테스트 결과 변화 비교 | Later |
| CD-09 | 코드 변경 상세 비교 | Later |
| CD-10 | 장기간 개발 상태 변화 추적 | Later |

## Constraint Lock
| ID | 기능 | 범위 |
|---|---|---|
| CL-01 | 개발 규칙 등록 | Initial |
| CL-02 | 변경 금지 파일 지정 | Initial |
| CL-03 | 변경 금지 디렉터리 지정 | Initial |
| CL-04 | 보호 대상 파일 해시 기록 | Initial |
| CL-05 | 보호 대상 변경 감지 | Initial |
| CL-06 | 인수인계 시 개발 규칙 자동 포함 | Initial |
| CL-07 | 예외 변경 승인 기록 | Later |
| CL-08 | 함수 및 코드 블록 단위 보호 | Later |
| CL-09 | 보호 규칙 충돌 탐지 | Later |
| CL-10 | 규칙 위반 발생 이력 | Later |

## Handoff Engine
| ID | 기능 | 범위 |
|---|---|---|
| HE-01 | 전체 인수인계 문서 생성 | Initial |
| HE-02 | 특정 작업 인수인계 | Initial |
| HE-03 | 미완료 작업 인수인계 | Initial |
| HE-04 | Markdown 내보내기 | Initial |
| HE-05 | JSON 내보내기 | Initial |
| HE-06 | 이전 작업 및 검증 근거 포함 | Initial |
| HE-07 | 오류 수정 전용 인수인계 | Later |
| HE-08 | 기능 추가 전용 인수인계 | Later |
| HE-09 | 리팩터링 전용 인수인계 | Later |
| HE-10 | 신규 개발자 온보딩 | Later |
| HE-11 | 사용자 지정 문서 서식 | Later |
| HE-12 | 인수인계 결과 미리보기 | Later |

## Context Optimizer
| ID | 기능 | 범위 |
|---|---|---|
| CO-01 | 불필요한 파일 자동 제외 | Initial |
| CO-02 | 중복 정보 제거 | Initial |
| CO-03 | 최대 내보내기 분량 설정 | Initial |
| CO-04 | 작업 관련 정보 우선 배치 | Initial |
| CO-05 | AI별 토큰 수 추정 | Later |
| CO-06 | 관련 소스코드 자동 선별 | Later |
| CO-07 | 컨텍스트 분할 및 순차 전달 | Later |
| CO-08 | 프로젝트 규모별 최적화 정책 | Later |

## Agent Adapter
| ID | 기능 | 범위 |
|---|---|---|
| AA-01 | 범용 AI 인수인계 형식 | Initial |
| AA-02 | Codex용 인수인계 형식 | Initial |
| AA-03 | Claude Code용 인수인계 형식 | Initial |
| AA-04 | Cursor용 인수인계 형식 | Initial |
| AA-05 | Gemini CLI용 인수인계 형식 | Later |
| AA-06 | GitHub Copilot용 인수인계 형식 | Later |
| AA-07 | OpenCode용 인수인계 형식 | Later |
| AA-08 | 사용자 지정 AI 어댑터 | Later |

## Privacy Shield
| ID | 기능 | 범위 |
|---|---|---|
| PS-01 | 환경 변수 파일 기본 제외 | Initial |
| PS-02 | API 키 패턴 탐지 | Initial |
| PS-03 | 비밀번호·인증 토큰 패턴 탐지 | Initial |
| PS-04 | 인증서 및 개인키 제외 | Initial |
| PS-05 | 사용자 지정 제외 경로 | Initial |
| PS-06 | 민감 정보 마스킹 | Initial |
| PS-07 | 내보내기 직전 최종 검사 | Initial |
| PS-08 | 개인정보 패턴 탐지 | Later |
| PS-09 | 민감 정보 검사 보고서 | Later |
| PS-10 | 사용자 지정 보안 정책 | Later |

## History
| ID | 기능 | 범위 |
|---|---|---|
| HI-01 | 인수인계 생성 이력 저장 | Initial |
| HI-02 | 프로젝트 상태 기록 저장 | Initial |
| HI-03 | 이전 인수인계 기록 조회 | Initial |
| HI-04 | 기록 검색 및 필터 | Later |
| HI-05 | 개발 작업 타임라인 | Later |
| HI-06 | 이전 설정 불러오기 | Later |
| HI-07 | 기록 백업 및 복원 | Later |
| HI-08 | 오래된 기록 보관 및 삭제 정책 | Later |

## Automation
| ID | 기능 | 범위 |
|---|---|---|
| AU-01 | GitHub Actions 연동 | Later |
| AU-02 | Git 커밋 시 상태 기록 | Later |
| AU-03 | 변경 파일 자동 감지 | Later |
| AU-04 | 인수인계 문서 자동 갱신 | Later |
| AU-05 | 자동 검증 실행 | Later |
| AU-06 | 외부 프로그램 연동 API | Later |
| AU-07 | MCP 서버 | Later |
| AU-08 | 외부 모듈 및 플러그인 지원 | Later |

## Preferences
| ID | 기능 | 범위 |
|---|---|---|
| PR-01 | 영어·한국어 전환 | Initial |
| PR-02 | 기본 내보내기 형식 설정 | Initial |
| PR-03 | 분석 제외 목록 설정 | Initial |
| PR-04 | 기본 AI 도구 설정 | Initial |
| PR-05 | 내보내기 경로 설정 | Initial |
| PR-06 | 데스크톱 화면 및 테마 설정 | Later |
| PR-07 | 단축키 및 사용자 조작 설정 | Later |
| PR-08 | 전체 환경 설정 초기화 | Later |

## Initial acceptance by module
- WS: idempotent init, explicit root, reopen without duplicate rows, validate settings and never touch source. RS: sorted relative file inventory, language counts, manifest heuristics with evidence, Git porcelain parsing including renames/untracked and non-Git fallback, bounded TODO scan without secret values.
- TL: persistent unique ID, original instruction preserved, criteria and related paths editable, status/priority validated, evidence origin explicit; any changed criteria invalidate verification. PC: file/changed/literal pattern checks and authorized or imported test result; per-criterion result plus evidence; reported complete never implies verified. Basic current fingerprint guard required even before full PC-08.
- CD: baseline IDs, content hashes for eligible files, task-state snapshots and A/M/D comparison; excluded/unreadable entries unknown not deleted. CL: protect relative paths and directory contents, detect additions/removals/changes, include approved rules in export; warnings only.
- HE: all/open/task scope; deterministic Markdown and JSON with schema and evidence; explicit review, approval, final scan. CO: exclusions, dedup, deterministic ordering, enforced character budget without hiding warnings. AA: four templates differing only in instructions/format, no session access or config overwrite.
- PS: denylisted paths, bounded pattern detection, mask before persistence and output, no raw secret leakage even on errors; fail closed on unsafe export. HI: persistent sanitized state, export records with hashes and timestamps, list and read. PR: validated TOML preferences, locale, format, excludes, target, output path; override precedence documented. AU later; repository CI for building CONTEXTDOCKET itself is still required for release.
