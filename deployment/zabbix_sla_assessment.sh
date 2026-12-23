#!/bin/bash

# ========================================
# ZABBIX SLA ASSESSMENT
# ========================================

BASE_DIR="/opt/zabbix/zabbix-sla-assessment"
PYTHON="/usr/bin/python3"

exec "${PYTHON}" "${BASE_DIR}/main.py" --json "$@"

#EOF