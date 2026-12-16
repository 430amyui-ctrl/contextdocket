# Python SDK

로컬 설치 후 contextdocket.api를 가져옵니다. 기존 프로젝트 디렉터리 경로를 전달하세요. 결과는 Python 딕셔너리입니다. 실패 시 ContextDocketError의 code와 exit_code를 읽으세요. 검증 결과의 1, 3, 6은 반환값으로 확인합니다. 입력·보안·운영 오류는 예외로 반환합니다.

| 함수 | 입력, 반환 및 변경 |
|---|---|
| initialize(project, name=None, language=None) | 작업공간 정보를 반환합니다. 관리 파일을 만들거나 기존 스키마를 백업 후 전환합니다. |
| analyze(project) | 제외 정책을 적용한 분석 결과를 읽습니다. |
| list_tasks(project) | 작업 목록과 현재 유효한 검증 상태를 읽습니다. |
| verify(project, task=None) | 검증 결과와 exit_code를 반환하고 SQLite에 기록합니다. 프로젝트 테스트를 실행하는 옵션은 없습니다. |
| check_constraints(project, task=None) | 규칙과 변경·exit_code를 읽습니다. 보호 기준은 유지합니다. |
| status(project) | 검증·스냅숏·이력 요약을 읽습니다. |
| preview_handoff(project, options=HandoffOptions()) | 검사된 파일과 승인 식별값을 반환합니다. 저장은 발생하지 않습니다. |
| export_handoff(project, approval_digest, options=HandoffOptions()) | 미리보기와 같은 옵션·상태·바이트가 확인되면 문서와 이력을 저장합니다. |
| validate_project_state(data) | JSON 객체 또는 문자열을 오프라인 검사합니다. 성공 시 None을 반환합니다. |

HandoffOptions는 target, scope, task, profile, format, language, max_chars, output, split, external을 지원합니다. 외부 폴더는 명시적 선택과 별도 확인이 필요합니다. 승인 식별값은 30분간 유효합니다. SDK에도 동일한 경로 제한과 최종 검사 정책이 적용됩니다. [보안 제한](../SECURITY.md)

~~~python
from contextdocket import api

state = api.preview_handoff("Demo")
api.validate_project_state(state["files"]["PROJECT_STATE.json"])
~~~

설치 예제는 python examples/python_sdk/check.py --synthetic 또는 --project Demo로 실행합니다. 기존 작업공간 모드는 검증 종료 코드를 전달합니다.
