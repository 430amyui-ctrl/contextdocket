# 빠른 시작

배포 전에는 소스 체크아웃에서 가상환경을 만드세요.

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe examples/demo.py Demo
.\.venv\Scripts\contextdocket.exe --project Demo handoff --scope all --approve-digest REVIEWED_TOKEN
~~~

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python examples/demo.py Demo
.venv/bin/contextdocket --project Demo handoff --scope all --approve-digest REVIEWED_TOKEN
~~~

Demo는 새 경로를 선택하세요. 예제는 초기화, 분석, 작업과 완료 조건 등록, 보호 규칙, 스냅숏, 검증, 미리보기를 실행합니다. export.py 누락은 의도된 합성 실패입니다. 두 출력을 읽은 뒤 REVIEWED_TOKEN을 출력된 값으로 바꾸세요.

로컬 패키지는 아래와 같이 설치할 수도 있습니다.

~~~sh
python -m pip install dist/contextdocket-0.1.0-py3-none-any.whl
~~~

[예제 목록](../examples/README.md)
