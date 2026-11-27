#!/usr/bin/env bash
# AI Inventory Assistant helper - Odoo 19 Community
#
#   export ODOO_BIN=/path/to/odoo-bin ODOO_CONF=/path/to/odoo.conf   (addons_path must include this folder)
#
#   ./run_masterclass.sh install   create the database and install the module
#   ./run_masterclass.sh start     run the server
#   ./run_masterclass.sh upgrade   reload python/xml/js changes into the database
#   ./run_masterclass.sh test      run the unit tests and the browser tour
#   ./run_masterclass.sh shell     open an Odoo shell on the database
#   ./run_masterclass.sh reset     DROP the database and reinstall from scratch
set -euo pipefail

DB=${DB:-ntech_mclass_19}
CONF=${ODOO_CONF:?Set ODOO_CONF to your Odoo config file (its addons_path must include this folder)}
ODOO=${ODOO_BIN:?Set ODOO_BIN to the odoo-bin of your Odoo 19}
PYTHON=${PYTHON:-python3.10}
MODULE=ntech_ai_inventory_assistant

cd "$(dirname "$ODOO")"

case "${1:-start}" in
  install)
    "$PYTHON" "$ODOO" -c "$CONF" -d "$DB" -i "$MODULE" --stop-after-init
    echo "Database $DB ready. Now run: $0 start"
    ;;
  start)
    echo "Odoo starting on http://localhost:8020  (login admin / password admin)"
    "$PYTHON" "$ODOO" -c "$CONF" -d "$DB"
    ;;
  upgrade)
    "$PYTHON" "$ODOO" -c "$CONF" -d "$DB" -u "$MODULE" --stop-after-init
    echo "Module $MODULE upgraded in $DB."
    ;;
  test)
    "$PYTHON" "$ODOO" -c "$CONF" -d "$DB" -u "$MODULE" \
        --test-enable --test-tags "/$MODULE" --stop-after-init \
        --http-port=8079 --log-level=test
    ;;
  shell)
    "$PYTHON" "$ODOO" shell -c "$CONF" -d "$DB" --no-http
    ;;
  reset)
    echo "This DELETES the database '$DB' and everything in it."
    read -r -p "Type the database name to confirm: " answer
    if [ "$answer" != "$DB" ]; then
      echo "Aborted."; exit 1
    fi
    dropdb -U odoo --if-exists "$DB"
    "$PYTHON" "$ODOO" -c "$CONF" -d "$DB" -i "$MODULE" --stop-after-init
    echo "Database $DB recreated."
    ;;
  *)
    echo "Usage: $0 {install|start|upgrade|test|shell|reset}"; exit 1
    ;;
esac
