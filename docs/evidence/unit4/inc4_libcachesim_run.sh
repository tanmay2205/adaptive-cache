#!/bin/bash
set -e
cd /x
B=/src/_build/bin
$B/cachesim W1_zipf_a0.6.csv csv sieve,s3fifov0,wtinyLFU 7349,73482,293926 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W1_zipf_a0.8.csv csv sieve,s3fifov0,wtinyLFU 5841,58401,233604 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W1_zipf_a1.0.csv csv sieve,s3fifov0,wtinyLFU 3425,34241,136962 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W1_zipf_a1.2.csv csv sieve,s3fifov0,wtinyLFU 1288,12878,51512 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W2_uniform.csv csv sieve,s3fifov0,wtinyLFU 8647,86461,345843 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W3_loop.csv csv sieve,s3fifov0,wtinyLFU 2248,22472,89888 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W4_scan.csv csv sieve,s3fifov0,wtinyLFU 4200,42000,168000 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W5_shift.csv csv sieve,s3fifov0,wtinyLFU 4917,49170,196678 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W6_burst.csv csv sieve,s3fifov0,wtinyLFU 5628,56276,225104 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W7_session.csv csv sieve,s3fifov0,wtinyLFU 2766,27655,110618 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W8_sizecost.csv csv sieve,s3fifov0,wtinyLFU 5842,58420,233680 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
$B/cachesim W9_session_sizecost.csv csv sieve,s3fifov0,wtinyLFU 2766,27655,110618 --ignore-obj-size 1 -t 'time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, delimiter=,, has-header=true' 2>/dev/null
