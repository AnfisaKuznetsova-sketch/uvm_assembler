#!/bin/sh
python_command=python3
if [ "${OS:-}" = Windows_NT ]; then
    python_command=python
fi
exec "$python_command" "$(dirname "$0")/src/main.py" "$@"
