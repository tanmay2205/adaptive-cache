#!/bin/bash
set -e
cd /x
B=/src/_build/bin
$B/cachesim W1_zipf_a0.6.csv csv fifo,lru,lfu,clock 7349,73482,293926 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W1_zipf_a0.6.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W1_zipf_a0.6.oracleGeneral >/dev/null 2>&1
$B/cachesim W1_zipf_a0.6.oracleGeneral oracleGeneral belady 7349,73482,293926 --ignore-obj-size 1 2>/dev/null
$B/cachesim W1_zipf_a0.8.csv csv fifo,lru,lfu,clock 5841,58401,233604 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W1_zipf_a0.8.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W1_zipf_a0.8.oracleGeneral >/dev/null 2>&1
$B/cachesim W1_zipf_a0.8.oracleGeneral oracleGeneral belady 5841,58401,233604 --ignore-obj-size 1 2>/dev/null
$B/cachesim W1_zipf_a1.0.csv csv fifo,lru,lfu,clock 3425,34241,136962 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W1_zipf_a1.0.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W1_zipf_a1.0.oracleGeneral >/dev/null 2>&1
$B/cachesim W1_zipf_a1.0.oracleGeneral oracleGeneral belady 3425,34241,136962 --ignore-obj-size 1 2>/dev/null
$B/cachesim W1_zipf_a1.2.csv csv fifo,lru,lfu,clock 1288,12878,51512 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W1_zipf_a1.2.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W1_zipf_a1.2.oracleGeneral >/dev/null 2>&1
$B/cachesim W1_zipf_a1.2.oracleGeneral oracleGeneral belady 1288,12878,51512 --ignore-obj-size 1 2>/dev/null
$B/cachesim W2_uniform.csv csv fifo,lru,lfu,clock 8647,86461,345843 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W2_uniform.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W2_uniform.oracleGeneral >/dev/null 2>&1
$B/cachesim W2_uniform.oracleGeneral oracleGeneral belady 8647,86461,345843 --ignore-obj-size 1 2>/dev/null
$B/cachesim W3_loop.csv csv fifo,lru,lfu,clock 2248,22472,89888 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W3_loop.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W3_loop.oracleGeneral >/dev/null 2>&1
$B/cachesim W3_loop.oracleGeneral oracleGeneral belady 2248,22472,89888 --ignore-obj-size 1 2>/dev/null
$B/cachesim W4_scan.csv csv fifo,lru,lfu,clock 4200,42000,168000 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W4_scan.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W4_scan.oracleGeneral >/dev/null 2>&1
$B/cachesim W4_scan.oracleGeneral oracleGeneral belady 4200,42000,168000 --ignore-obj-size 1 2>/dev/null
$B/cachesim W5_shift.csv csv fifo,lru,lfu,clock 4917,49170,196678 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W5_shift.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W5_shift.oracleGeneral >/dev/null 2>&1
$B/cachesim W5_shift.oracleGeneral oracleGeneral belady 4917,49170,196678 --ignore-obj-size 1 2>/dev/null
$B/cachesim W6_burst.csv csv fifo,lru,lfu,clock 5628,56276,225104 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W6_burst.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W6_burst.oracleGeneral >/dev/null 2>&1
$B/cachesim W6_burst.oracleGeneral oracleGeneral belady 5628,56276,225104 --ignore-obj-size 1 2>/dev/null
$B/cachesim W7_session.csv csv fifo,lru,lfu,clock 2766,27655,110618 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W7_session.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W7_session.oracleGeneral >/dev/null 2>&1
$B/cachesim W7_session.oracleGeneral oracleGeneral belady 2766,27655,110618 --ignore-obj-size 1 2>/dev/null
$B/cachesim W8_sizecost.csv csv fifo,lru,lfu,clock 5842,58420,233680 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W8_sizecost.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W8_sizecost.oracleGeneral >/dev/null 2>&1
$B/cachesim W8_sizecost.oracleGeneral oracleGeneral belady 5842,58420,233680 --ignore-obj-size 1 2>/dev/null
$B/cachesim W9_session_sizecost.csv csv fifo,lru,lfu,clock 2766,27655,110618 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/traceConv W9_session_sizecost.csv csv -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' --output-format=oracleGeneral -o W9_session_sizecost.oracleGeneral >/dev/null 2>&1
$B/cachesim W9_session_sizecost.oracleGeneral oracleGeneral belady 2766,27655,110618 --ignore-obj-size 1 2>/dev/null
