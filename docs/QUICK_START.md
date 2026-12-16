# Quick start

Create a virtual environment in a source checkout before publication.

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

Choose a new Demo path. The example initializes, scans, registers tasks and acceptance conditions, records a rule and baseline, verifies and previews both formats. The missing export.py is the intentional synthetic failure. Review both files and replace REVIEWED_TOKEN with the printed value.

You can also install the local distribution.

~~~sh
python -m pip install dist/contextdocket-0.1.0-py3-none-any.whl
~~~

[Example index](../examples/README.md)
