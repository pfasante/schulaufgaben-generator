#!/usr/bin/env bash
# Generate N Grundschule math worksheets and print just the worksheets
# (not the Lösungen) to the HP LaserJet via CUPS.
#
# Usage:  scripts/print-batch.sh [count] [klasse] [start-seed]
#         scripts/print-batch.sh              # 5 sheets, klasse 2, seeds 1..5
#         scripts/print-batch.sh 10           # 10 sheets, klasse 2, seeds 1..10
#         scripts/print-batch.sh 5 3          # 5 sheets, klasse 3, seeds 1..5
#         scripts/print-batch.sh 5 2 100      # 5 sheets, klasse 2, seeds 100..104
#
# Re-running with the same start-seed reproduces the same sheets (the
# generator is fully deterministic per seed). Bump start-seed to avoid
# matching previously-printed sets. The Lösungen PDFs are generated
# alongside but discarded via tempdir cleanup.

set -euo pipefail

count="${1:-5}"
klasse="${2:-2}"
start_seed="${3:-1}"
end_seed=$((start_seed + count - 1))
printer="HP_LaserJet_Pro_MFP_4102_F7786A"
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

for seed in $(seq "$start_seed" "$end_seed"); do
    out="$tmpdir/sheet-$seed"
    schulaufgaben generate \
        -o "$out" \
        --seed "$seed" \
        --klasse "$klasse" \
        plus:range=100,count=15 \
        minus:range=100,count=15 \
        einmaleins:rows=2-9,count=15 \
        division:divisor=2-9,count=15 >/dev/null
    lp -d "$printer" "$out.pdf"
    echo "queued sheet (seed=$seed)"
done

echo "all $count sheets queued on $printer (seeds $start_seed..$end_seed)"
