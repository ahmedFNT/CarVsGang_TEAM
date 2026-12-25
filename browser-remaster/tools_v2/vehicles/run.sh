#!/bin/sh
# run.sh car... : full-quality build of the cars given
cd "$(dirname "$0")"; for c in "$@"; do case $c in sedan|taxi|van) python3 build_traffic.py $c;; *) python3 build_cars.py $c;; esac; done 2>&1 | grep -v "Info:"
