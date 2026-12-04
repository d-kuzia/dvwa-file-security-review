#!/bin/bash
# Launch in a fresh network namespace on Linux. Input is a pinned DVWA checkout.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
source_tree=$(realpath "$1")
phase=${2:-after}
[[ "$phase" == before || "$phase" == after ]]
[[ $(git -c safe.directory="$source_tree" -C "$source_tree" rev-parse HEAD) == 502ac150ce37c20ca6e04cab7c5ca959f315f2d0 ]]
if [[ ${LAB_ISOLATED:-0} != 1 ]]; then
    exec unshare --net -- env LAB_ISOLATED=1 bash "$0" "$source_tree" "$phase" "${3:-test}"
fi
[[ $(ip -o link show | wc -l) == 1 ]] || { echo 'Expected loopback only' >&2; exit 2; }
ip link set lo up
[[ -z $(ip route show default) && -z $(ip -6 route show default) ]]
echo "Interfaces: $(ip -o link show | cut -d: -f2); default routes: 0" >&2
temp=$(mktemp -d)
dbpid= webpid=
cleanup() {
    if [[ -n $webpid ]]; then kill "$webpid" 2>/dev/null || true; wait "$webpid" 2>/dev/null || true; fi
    if [[ -n $dbpid ]]; then kill "$dbpid" 2>/dev/null || true; wait "$dbpid" 2>/dev/null || true; fi
    rm -rf -- "$temp"
}
trap cleanup EXIT
mkdir "$temp/site" "$temp/sessions"
git -c safe.directory="$source_tree" -C "$source_tree" archive HEAD | tar -x -C "$temp/site"
if [[ $phase == after ]]; then cp -r "$repo/fix/." "$temp/site/"; fi
cp "$temp/site/config/config.inc.php.dist" "$temp/site/config/config.inc.php"
mariadb-install-db --no-defaults --datadir="$temp/db" --user=root >"$temp/init.log" 2>&1
mariadbd --no-defaults --user=root --datadir="$temp/db" --socket="$temp/mysql.sock" --pid-file="$temp/db.pid" --bind-address=127.0.0.1 --port=3306 >"$temp/db.log" 2>&1 &
dbpid=$!
export DB_PASSWORD=$(openssl rand -hex 24)
for i in {1..100}; do mariadb --socket="$temp/mysql.sock" -e 'SELECT 1' >/dev/null 2>&1 && break; sleep .1; done
mariadb --socket="$temp/mysql.sock" -e "CREATE DATABASE dvwa; CREATE USER 'dvwa'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD'; GRANT ALL ON dvwa.* TO 'dvwa'@'127.0.0.1';"
export LAB_SESSION=$(openssl rand -hex 16)
php -d session.save_path="$temp/sessions" -r 'session_id(getenv("LAB_SESSION")); session_start(); $_SESSION["dvwa"]["username"]="reviewer"; session_write_close();'
chmod 0711 "$temp"
chown -R nobody:nogroup "$temp/sessions" "$temp/site/hackable/uploads"
chmod 0700 "$temp/sessions"
runuser -u nobody --preserve-environment -- php -d display_errors=0 -d session.save_path="$temp/sessions" -S 127.0.0.1:8080 -t "$temp/site" >"$temp/http.log" 2>&1 &
webpid=$!
for i in {1..50}; do curl -fsS http://127.0.0.1:8080/favicon.ico >/dev/null 2>&1 && break; sleep .1; done
printf 'LAB-NOTE-08' > "$temp/site/vulnerabilities/fi/lab-note.txt"
python3 "$repo/tests/contracts.py" "$temp/site" "${3:-test}"
