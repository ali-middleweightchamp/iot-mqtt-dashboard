#!/bin/zsh
# Offline demo helper: works in the professor's Wi-Fi (no internet).
# Usage: ./demo-offline.sh probe|test|run|check
cd "$(dirname "$0")"
PY=.venv/bin/python
case "$1" in
  check)  nc -z -G 4 192.168.232.253 1883 && echo "broker OK" || echo "broker NOT reachable (are you on the professor's Wi-Fi?)";;
  probe)  $PY mqtt_probe.py "${2:-30}";;
  test)   $PY -m py_compile *.py && $PY -m pytest -v -p no:cacheprovider;;
  run)    PORT=5002 $PY app.py;;   # dashboard: http://127.0.0.1:5002/
  *) echo "usage: $0 check|probe [sec]|test|run";;
esac
