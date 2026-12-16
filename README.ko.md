# CONTEXTDOCKET

**추측이 아닌 근거를 바탕으로 개발을 이어갑니다.**

AI 개발 작업을 이어가기 위한 로컬 CLI입니다. 완료 보고를 등록된 조건과 대조하고, 보호 대상의 변경을 감지하며, 검토한 근거를 Markdown과 JSON으로 인수인계합니다.

[English](README.md) · [PyPI](https://pypi.org/project/contextdocket/) · [GitHub Release v0.1.0](https://github.com/430amyui-ctrl/contextdocket/releases/tag/v0.1.0) · [MIT](LICENSE)

[공개 로드맵](ROADMAP.md) · [Discussions](https://github.com/430amyui-ctrl/contextdocket/discussions) · [Projects](https://github.com/users/430amyui-ctrl/projects/1)

![실제 CLI로 합성 예제를 실행한 시연. 완료 보고된 작업이 검증에 실패하고, 보호 파일 변경을 감지한 뒤 인수인계 파일 두 종류를 저장하고 확인합니다.](docs/media/cli-demo.gif)

[시연 출력 읽기](docs/media/demo-transcript.txt)

## 설치와 빠른 시작

Python 3.11 이상 가상환경에서 설치하세요. 설치와 버전 확인이 끝나면 분석할 기존 프로젝트 폴더에서 나머지 명령을 실행합니다.

```sh
python -m pip install contextdocket
contextdocket --version
contextdocket init
contextdocket scan
contextdocket --lang ko handoff --target codex --preview
```

[빠른 시작](docs/QUICK_START.ko.md)에서 작업과 완료 조건 등록, 검증, 인수인계 검토 및 승인 저장을 따라 할 수 있습니다. 시연은 CSV 내보내기 파일이 일부러 빠진 합성 예제를 사용했습니다.

## 활용 사례 세 가지

| 활용 사례 | 실제 시연 결과 |
|---|---|
| AI의 완료 보고 확인 | TASK-001은 완료 보고됐지만 필수 파일 export.py가 없어 검증에 실패합니다. |
| 보호 파일 변경 감지 | LOCK-001이 저장된 기준과 비교해 settings.py 변경을 감지합니다. |
| 다른 AI에서 작업 이어가기 | Markdown과 JSON을 검토하고 승인해 저장한 뒤 직접 전달합니다. Codex, Claude Code, Cursor와 범용 형식을 지원합니다. |

작업 원장, 구현 검증, 스냅숏과 변경 비교, 보호 규칙, 검토형 내보내기를 지원합니다. 연동 방법은 [Python SDK](docs/PYTHON_API.ko.md), [JSON 스키마](docs/JSON_SCHEMA.ko.md), [CI 예제](docs/GITHUB_ACTIONS.ko.md)를 참고하세요.

## 호환성과 참여

[GitHub Actions](https://github.com/430amyui-ctrl/contextdocket/actions/runs/49809664342)에서 Windows·Ubuntu와 Python 3.11~3.15의 10개 조합을 확인했습니다. macOS는 호스팅 러너가 배정되지 않아 실행 전에 취소됐으며 미검증입니다.

오류나 개선 제안은 [GitHub Issues](https://github.com/430amyui-ctrl/contextdocket/issues/new/choose)에 CLI·Python 버전, OS, 최소 합성 재현 방법과 함께 남겨주세요. 코드와 번역 기여는 [CONTRIBUTING.md](CONTRIBUTING.md)를 참고하세요. GitHub 비공개 보안 제보는 비활성 상태입니다. 취약점 상세나 민감 정보는 공개 이슈에 올리지 말고 [보안 정책](SECURITY.md)을 확인하세요.

## 소스 체크아웃에서 설치

소스 체크아웃에서 설치하려면 저장소 루트에서 아래 두 명령을 실행하세요.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
```

PowerShell에서 분석할 기존 폴더 경로를 지정하세요. init은 .contextdocket/만 생성합니다. 이 폴더를 Git 제외 목록에 직접 추가하세요.

```powershell
$tool = ".\.venv\Scripts\contextdocket.exe"
$project = "C:\path\to\project"
& $tool --help
& $tool --project $project doctor
& $tool --project $project --lang ko init --name demo
& $tool --project $project scan
& $tool --project $project --json scan
& $tool --project $project status
```

기본 언어는 영어입니다. 명령행 --lang en 또는 --lang ko가 프로젝트 설정에 우선합니다. 이름은 최초 초기화 시 저장됩니다. .contextdocket/config.toml의 language와 [scan] 항목을 직접 편집하세요. 예를 들어 exclude = ["vendor/", "*.local"]을 지정할 수 있습니다. 경로는 프로젝트 기준이며 기본 제외 정책을 해제할 수 없습니다.

--verbose는 파일 목록을 보여줍니다. JSON은 언어와 무관한 식별자를 사용합니다. 종료 코드 0은 명령 실행 성공, 2는 사용법 또는 설정 오류, 5는 작업 오류입니다. 결과의 partial, issues, omissions를 확인하세요. Git 분석이 제한되면 .gitignore 적용이 보장되지 않습니다. DB는 암호화되지 않으며 탐지에 누락이 있을 수 있습니다. 공유 전 출력을 검토하세요. [변경 이력](CHANGELOG.md)과 [기능별 상태](docs/IMPLEMENTATION_STATUS.md)를 참고하세요.

## 작업 원장

위에서 지정한 $tool과 $project를 사용합니다. 다음은 초기화한 빈 프로젝트용 합성 예제입니다. 기존 프로젝트에서는 실제 작업 ID와 숫자 조건 ID를 확인하세요. 마지막 명령은 조건을 비활성화합니다.

```powershell
& $tool --project $project task add "Autosave" --priority high --instruction "Save on edit" --description "Editor" --requirement "Save" --requirement "Restore" --file src/editor.py
& $tool --project $project task list --sort priority
& $tool --project $project --json task show TASK-001
& $tool --project $project task update TASK-001 --status in_progress --priority critical
& $tool --project $project task criterion add TASK-001 --type file_exists --path src/editor.py
& $tool --project $project task criterion list TASK-001
& $tool --project $project task criterion update TASK-001 1 --optional --description "Review file"
& $tool --project $project task evidence add TASK-001 --type file --path src/editor.py --criterion-id 1
& $tool --project $project task evidence list TASK-001
& $tool --project $project task update TASK-001 --status reported_complete
& $tool --project $project status
& $tool --project $project task criterion remove TASK-001 1
```

- task add TITLE에 --instruction 또는 --instruction-file을 지정합니다. 생략하면 최초 제목을 원본으로 저장합니다. 원본은 이후 수정할 수 없습니다. task update ID는 --title, --status, --priority를 지원합니다.
- 등록과 변경에서 --description 또는 --description-file, 반복 가능한 --requirement와 --file, 줄마다 경로 하나를 넣은 --files-from을 지원합니다. 변경 시 지정한 목록은 기존 목록 전체를 대체합니다. --clear-files와 --clear-requirements로 비울 수 있습니다. 파일 입력은 프로젝트 기준 UTF-8, 최대 1 MiB입니다. 관련 경로에는 생성 예정 파일도 허용합니다.
- task list --sort created가 기본이고 priority는 긴급도 순입니다. 우선순위는 critical, high, medium(기본), low입니다. 진행 상태는 pending, in_progress, reported_complete, blocked, reopened, cancelled입니다.
- 조건 등록과 수정에서 --type, --path, --value, --description, --required(기본) 또는 --optional을 사용합니다. file_exists와 file_changed는 경로, pattern_match는 경로와 값, test_pass와 manual_review는 설명이나 관련 정보를 지정합니다. 조건 등록은 실행을 유발하지 않습니다.
- 근거는 --type file과 --path, git_commit과 --identifier(16진수 7~64자), test_result 또는 manual_note와 --description 등을 사용합니다. --description-file도 지원합니다. --criterion-id는 선택 사항입니다. 모든 근거의 출처는 user_reported이며 완료 보고만으로 검증 상태가 바뀌지 않습니다.
- 기존 DB는 init 재실행 또는 첫 쓰기에서 스키마 5로 전환합니다. 구버전은 새 DB를 열 수 없습니다. 중요한 데이터는 사용 전 별도로 백업하세요. JSON과 TOML 버전은 1입니다. 알려진 민감 정보가 있는 줄은 [REDACTED]로 대체합니다. 완전한 비밀 탐지는 보장되지 않습니다. 명령행 기록과 원본 파일에는 입력이 남을 수 있으므로 인증 정보는 넣지 마세요.

## 구현 근거 검증과 상태 비교

기존 스키마 1·2·3·4는 첫 쓰기 또는 init 재실행 시 .contextdocket/before-v번호-임의값.bak에 SQLite 백업을 만든 뒤 스키마 5로 전환합니다. 중요 데이터는 미리 별도 보관하세요. 이전 도구는 전환한 폴더를 열 수 없고 일반 저장소 오류를 표시할 수 있습니다. 백업은 평문입니다. 복구하려면 원본을 보존한 채 별도 복사본에서 도구를 모두 종료하고 백업을 state.db로, 기존 설정을 config.toml로 사용하세요.

다음은 합성 사용 예시입니다. 실제 작업 및 조건 ID, 프로젝트 내 경로와 스냅숏 ID를 사용하세요. 빈 프로젝트는 init 후 먼저 작업을 등록하세요. 두 시점 비교에는 두 번째 스냅숏이 필요합니다.

```powershell
& $tool --project $project snapshot create --name "Before" --description "Baseline"
& $tool --project $project snapshot list
& $tool --project $project snapshot show SNAP-001
& $tool --project $project task criterion add TASK-001 --type file_exists --path app.py
& $tool --project $project task criterion add TASK-001 --type file_changed --path app.py --value SNAP-001
& $tool --project $project task criterion add TASK-001 --type pattern_match --path app.py --value "save" --mode contains --ignore-case
& $tool --project $project verify
& $tool --project $project --json verify --task TASK-001
& $tool --project $project verification-history TASK-001
& $tool --project $project diff
& $tool --project $project diff --from SNAP-001
& $tool --project $project diff --from SNAP-001 --to SNAP-002
```

file_changed의 --value는 명시적인 스냅숏 ID 또는 64자리 SHA-256입니다. 기준이 없으면 미확인입니다. pattern_match는 --mode contains, absent, regex와 --ignore-case를 지원합니다. 수정 시 --case-sensitive로 되돌릴 수 있습니다. 정규식은 128자, 입력 256 KiB, 별도 프로세스 1초로 제한합니다. 그룹, 중괄호, 선택 연산, 역참조와 과도한 반복은 제한됩니다. 문자열 일치는 실행 동작의 증명이 아닙니다.

검증은 기본적으로 프로젝트 코드를 실행하지 않습니다. 아래 테스트 예시는 신뢰할 수 있는 프로젝트에서만 사용하세요. --allow-tests는 등록된 .py 파일을 대상으로 매번 argv, 실행 경로, 시간과 출력 한도를 표시하고 대화형 YES를 요구합니다. 비대화형 실행은 거부합니다. 테스트가 파일을 수정하거나 외부와 통신할 수 있습니다. 샌드박스가 아니며 자식 프로세스 격리를 보장하지 않습니다.

```powershell
& $tool --project $project task criterion add TASK-001 --type test_pass --path tests/test_app.py --value test_save
& $tool --project $project verify --task TASK-001 --allow-tests --timeout 30
& $tool --project $project import-junit TASK-001 4 --path report.xml
& $tool --project $project task criterion add TASK-001 --type manual_review --description "Layout"
& $tool --project $project manual-review TASK-001 5 --result passed --reviewer Reviewer --note "Layout checked"
& $tool --project $project verify --task TASK-001
```

- pytest는 현재 Python 환경에 별도 설치해야 합니다. test_pass의 --path는 프로젝트 내 .py 파일이고 --value는 선택적인 함수명 또는 Class::method입니다. 임의 셸 명령은 받지 않습니다. 기본 30초, 허용 1~120초, 출력 256 KiB입니다. 시스템·임시 경로 변수만 선별하고 외부 플러그인 자동 로드, 캐시와 프로젝트 pytest 설정을 끕니다. 원문 로그를 저장하지 않습니다.
- JUnit은 1 MiB 이하 UTF-8 XML에서 testcase 수만 집계하며 외부 제공 기록으로 남습니다. 직접 등록한 test_result도 자동 통과 근거가 아닙니다. 검증할 때 과거 pytest 성공을 재사용하지 않습니다. manual-review는 passed, failed, pending 중 명시한 결과를 사람의 확인으로 사용하며 서명이나 신원 인증은 없습니다.
- 필수 조건이 하나 이상이고 모두 통과해야 verified입니다. 필수 실패는 failed, 일부만 통과하면 partial, 확인된 필수 조건이 없으면 unverified입니다. 조건과 관련 파일 변경 시 stale로 표시합니다. 테스트·수동 검토는 분석 가능한 전체 파일 목록과 해시까지 비교하므로 관련 없는 변경에도 재검증이 필요할 수 있습니다. 제외 파일이나 모든 의존 관계는 추적하지 않습니다. 과거 실행은 당시의 결과입니다.
- 스냅숏은 소스 복원용 백업이 아닙니다. diff는 기본적으로 최신 스냅숏과 현재 상태를 비교합니다. 읽기 실패·정책상 제외·해시 미확보는 검사 불가로 구분합니다. Git이 없을 때 해시 비교와 원장 변경만 제공합니다.
- 종료 코드 0은 정상, 1은 필수 검증 실패, 2는 입력·설정 오류, 5는 검사 또는 실행 오류, 6은 미완료·미검증입니다. 선택 조건 경고는 필수 조건의 판정을 바꾸지 않습니다. --json은 단일 JSON을 stdout에 쓰고 승인 안내는 stderr로 보냅니다.

## 보호 규칙과 민감 정보 검사

프로젝트 루트에서 기존 $tool과 $project 변수를 사용합니다. 아래는 합성 예시입니다. 실제 경로와 ID로 바꾸고 필요한 명령만 실행하세요. rebaseline과 remove는 각각 기준 교체와 규칙 비활성화를 요청합니다.

```powershell
& $tool --project $project lock add "Keep offline support"
& $tool --project $project lock add "Keep logo" --path assets/logo.svg --description "Brand asset"
& $tool --project $project lock add "Keep settings" --directory src/settings --task TASK-001
& $tool --project $project lock list --all
& $tool --project $project lock show LOCK-002
& $tool --project $project lock check
& $tool --project $project lock check --id LOCK-003
& $tool --project $project lock update LOCK-002 --title "Keep existing logo"
& $tool --project $project lock rebaseline LOCK-002
& $tool --project $project lock remove LOCK-002
& $tool --project $project privacy scan
& $tool --project $project privacy scan --path src/config.py
& $tool --project $project --json privacy scan
```

- lock add TITLE은 자연어 규칙입니다. --path 또는 --directory는 현재 존재하는 프로젝트 상대 경로를 지정합니다. --task를 생략하면 공통 규칙입니다. --description으로 세부 지침을 등록합니다. update는 --title과 --description만 바꿉니다. 목록은 기본적으로 활성 규칙만 표시합니다.
- 원본 파일의 권한을 바꾸거나 복구하지 않습니다. SHA-256 내용 비교를 사용합니다. 제외·읽기 실패·민감 정보 의심·제한 초과로 전체 기준을 확정할 수 없으면 등록을 거부합니다. 자연어 준수는 사람이 검토해야 합니다.
- rebaseline과 remove는 stderr 미리보기를 확인한 뒤 대화형 터미널에 YES를 입력해야 합니다. 기준 변경 중 파일이 바뀌면 중단합니다. 이전 기준과 시각은 lock show로 조회합니다. check는 마지막 검사 상태만 기록합니다. status와 task show는 현재 상태를 조회합니다. diff의 current_rules는 두 과거 스냅숏을 비교할 때도 현재 작업 공간을 기준으로 합니다.
- privacy scan은 로컬 UTF-8 텍스트를 검사합니다. --path도 기본 및 사용자 제외를 준수합니다. 제외 경로는 디렉터리 단위로 집계할 수 있습니다. 한 줄에 여러 유형이 있으면 유형별로 집계합니다. 파일에 쓰지 않으며 DB에는 검사 요약만 남깁니다. 기존 저장 데이터는 출력 시 다시 검사합니다. 전체 DB나 과거 백업을 자동 정리하지 않습니다.
- 종료 코드 0은 정상, 1은 필수 검증 실패, 2는 입력·승인·스키마 오류, 3은 보호 변경, 4는 민감 정보 탐지 또는 검사 범위 부족으로 차단, 5는 경로·실행 오류, 6은 미확인 또는 불완전한 보호 검사입니다. eligible_only는 검사한 범위에만 적용됩니다.
- SQLite와 백업은 평문입니다. 버전 불일치 시 호환 도구 또는 별도 복원본을 사용하세요. 자세한 제한은 [보안 정책](SECURITY.md)에 있습니다.

## 인수인계 검토와 저장

설치 후 이 저장소에서 아래 두 줄을 먼저 실행하세요. Demo는 아직 없는 폴더여야 합니다. 합성 예제가 초기화, 스캔, 작업 등록, 보호 파일 변경, 차이 비교, 검증을 실행합니다. 완료 보고와 달리 export.py가 없고 app.py 검증은 통과합니다. 문서 작업은 대기 중입니다. 설정 변경과 합성 값 마스킹도 확인하세요. 두 미리보기를 검토한 후 REVIEWED_TOKEN을 예제에서 출력한 시각과 해시 전체로 바꿔 저장하세요. [실제 Markdown](examples/HANDOFF.md)과 [실제 JSON](examples/PROJECT_STATE.json)의 시각, ID, 해시는 실행마다 달라질 수 있습니다.

```powershell
$project = ".\Demo"
.\.venv\Scripts\python.exe examples\demo.py $project
$tool = ".\.venv\Scripts\contextdocket.exe"
& $tool --project $project handoff --scope all --approve-digest REVIEWED_TOKEN
& $tool --project $project history
& $tool --project $project history show HANDOFF-001
& $tool --project $project --lang ko handoff --task TASK-001 --preview
& $tool --project $project --json handoff --scope open --target codex --max-chars 12000 --preview
& $tool --project $project handoff --profile detailed --split --preview
& $tool --project $project config
& $tool --project $project config set format both
& $tool --project $project config get format
```

- 초기화된 프로젝트에서 handoff를 대화형으로 실행하면 검토 후 YES를 입력해야 저장됩니다. 리디렉션 또는 --json 사용 시 --preview의 files와 approve_digest를 검토한 뒤 동일한 옵션에서 --preview를 --approve-digest TOKEN으로 교체하세요. 30분이 지나거나 내용이 달라지면 다시 검토하세요. 자동 승인 연결은 피하고 문서는 직접 전달하세요.
- config set KEY VALUE로 프로젝트별 SQLite 기본값을 지정합니다. CLI 옵션, 저장 설정, 내장 기본값 순으로 적용합니다. target은 universal 또는 codex, claude, cursor입니다. scope는 open 또는 all, task입니다. --task ID는 특정 작업을 선택합니다. open은 취소와 검증 통과한 완료 보고를 제외합니다. profile은 standard 또는 compact, detailed입니다. format은 both 또는 md, json입니다. language는 TOML의 en 또는 ko를 따릅니다. output은 .contextdocket/handoffs, max_chars는 파일당 1000000자입니다. 허용 범위는 1~1000000자입니다. --lang은 명령 앞에 두세요. --target, --scope, --profile, --format, --output, --max-chars는 명령 뒤에 둡니다.
- standard는 전체 파일 목록과 스냅숏 색인을 생략합니다. compact는 이전 검증, 구조 및 변경 상세를 더 줄입니다. detailed에서 --split을 지정하면 Markdown 6개를 추가합니다. 공통 모델에서 분량을 줄이며 privacy.omitted에 종류와 수량을 표시합니다. 보호 규칙과 현재 실패를 유지할 수 없으면 중단합니다. 글자 수는 토큰 수와 다릅니다.
- 선택한 폴더에 HANDOFF-NNN을 새로 만듭니다. 프로젝트 안에서는 안전한 상대 경로를 쓰세요. 사용자 지정 경로는 다음 스캔에 포함될 수 있습니다. 외부 기존 폴더는 미리보기와 승인 모두 --allow-external --output 절대경로를 명시하고 history show에도 --output을 지정하세요. 절대 경로는 이력에 저장하지 않습니다. 과거 상태와 무결성만 조회합니다. 공유 전 파일을 직접 확인하세요.
- handoff, history, config의 0은 요청 성공이며 문서 안의 검증 실패와 별개입니다. 2는 사용법, 스키마, 분량, 승인 취소 또는 만료·변경, 4는 보안 차단, 5는 경로, 충돌, 정리 또는 입출력 실패입니다. 먼저 실패한 검사에서 중단합니다. 1, 3, 6은 기존 검사 명령에서 유지합니다.
