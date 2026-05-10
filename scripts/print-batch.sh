#!/usr/bin/env bash
# Generate N Grundschule math worksheets and print just the worksheets
# (not the Lösungen) to the HP LaserJet via CUPS.
#
# Usage:  scripts/print-batch.sh [count] [klasse]
#         scripts/print-batch.sh        # 5 sheets, klasse 2
#         scripts/print-batch.sh 10     # 10 sheets, klasse 2
#         scripts/print-batch.sh 5 3    # 5 sheets, klasse 3
#
# Each sheet uses a different seed (1..count) so the problem sets differ.
# The Lösungen PDFs are generated alongside but discarded via tempdir cleanup.

set -euo pipefail

count="${1:-5}"
klasse="${2:-2}"
printer="HP_LaserJet_Pro_MFP_4102_F7786A"
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

for i in $(seq 1 "$count"); do
    out="$tmpdir/sheet-$i"
    schulaufgaben generate \
        -o "$out" \
        --seed "$i" \
        --klasse "$klasse" \
        plus:range=100,count=15 \
        minus:range=100,count=15 \
        einmaleins:rows=2-9,count=15 \
        division:divisor=2-9,count=15 >/dev/null
    lp -d "$printer" "$out.pdf"
    echo "queued sheet $i (seed=$i)"
done

echo "all $count sheets queued on $printer"
