# 프로젝트 상태 JSON

[Draft 2020-12 스키마](../schemas/project-state.schema.json)는 [실제 예제 출력](../examples/PROJECT_STATE.json)의 필수·선택 필드, 설명, 타입과 열거형을 제공합니다. SDK는 설치본에 포함된 사본을 사용하고 원격 참조를 가져오지 않습니다. 입력값은 오류에 표시하지 않습니다.

schema_version은 데이터 버전, generator는 도구 버전입니다. generated_at과 검증 시각은 시간대가 명시된 ISO 8601입니다. tasks의 status는 작업 진행이며 verification은 verified, partial, failed, unverified, stale 중 하나입니다. 근거 출처는 observed, user_reported, human, imported, not_run 등으로 구분합니다. historical_only가 참이면 최근 기록도 과거 근거입니다.

null은 값을 확인할 수 없음을 뜻합니다. 선택 항목은 프로필이나 분량에 따라 누락될 수 있습니다. 0.0.5에서 데이터 버전 1을 도입했고 0.0.6부터 공개 스키마를 제공하며 0.1.0도 같은 형식을 사용합니다. 소비자는 알 수 없는 선택 필드를 무시하세요. 필수 필드나 의미가 달라지면 버전을 올립니다. 미지원 버전은 unsupported_schema_version 오류를 반환합니다. 기존 이력은 유지됩니다.
