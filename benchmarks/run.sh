#!/bin/sh
set -eu

export LC_ALL=C
nginx_url=${NGINX_URL:-http://127.0.0.1}
wsgi_url=${WSGI_URL:-http://127.0.0.1:8081}
wrk_bin=${WRK_BIN:-wrk}
duration=${BENCH_DURATION:-5s}
connections=${BENCH_CONNECTIONS:-8}

body_size() {
    curl -fsS "$1" | wc -c | tr -d '[:space:]'
}
sample_size=$(body_size "$nginx_url/sample.html")
test "$sample_size" -gt 0

measure() {
    printf '\n=== %s ===\n' "$1"
    bytes=$(body_size "$2")
    test "$bytes" -eq "$sample_size"
    printf 'Document Length: %s bytes\n' "$bytes"
    "$wrk_bin" -t2 -c"$connections" -d1s --timeout 5s "$2" >/dev/null
    "$wrk_bin" -t2 -c"$connections" -d"$duration" --timeout 5s --latency "$2"
}

measure 'Static directly via nginx' "$nginx_url/sample.html"
measure 'Static directly via Gunicorn' "$wsgi_url/sample.html"
measure 'Dynamic directly via Gunicorn' "$wsgi_url/benchmark/dynamic/"
measure 'Dynamic via nginx without cache' "$nginx_url/benchmark/dynamic/"
measure 'Dynamic via nginx with a warm cache' "$nginx_url/benchmark/dynamic-cached/"
