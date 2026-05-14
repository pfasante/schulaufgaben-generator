#!/usr/bin/env bash
# Generate N Grundschule math worksheets and print just the worksheets
# (not the Lösungen) to the HP LaserJet via CUPS.
#
# Usage:  scripts/print-batch.sh [--duplex] [count] [klasse] [start-seed]
#         scripts/print-batch.sh                  # 5 sheets, klasse 2, seeds 1..5
#         scripts/print-batch.sh 10               # 10 sheets, klasse 2, seeds 1..10
#         scripts/print-batch.sh 5 3              # 5 sheets, klasse 3, seeds 1..5
#         scripts/print-batch.sh 5 2 100          # 5 sheets, klasse 2, seeds 100..104
#         scripts/print-batch.sh --duplex 10      # 10 sheets on 5 physical sheets, two-sided
#
# Re-running with the same start-seed reproduces the same sheets (the
# generator is fully deterministic per seed). Bump start-seed to avoid
# matching previously-printed sets. The Lösungen PDFs are generated
# alongside but discarded via tempdir cleanup.
#
# --duplex combines all rendered worksheets into one PDF via pdfunite and
# sends a single duplex print job (sides=two-sided-long-edge). Result: two
# different worksheets per physical sheet of paper, halving paper usage at
# the cost of one combined print job. Without --duplex each worksheet is
# printed as its own single-sided job (the original behaviour).

set -euo pipefail

duplex=false
if [ "${1:-}" = "--duplex" ]; then
    duplex=true
    shift
fi

count="${1:-5}"
klasse="${2:-2}"
start_seed="${3:-1}"
end_seed=$((start_seed + count - 1))
printer="HP_LaserJet_Pro_MFP_4102_F7786A"
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

pdfs=()
for seed in $(seq "$start_seed" "$end_seed"); do
    out="$tmpdir/sheet-$seed"
    schulaufgaben generate \
        -o "$out" \
        --seed "$seed" \
        --klasse "$klasse" \
        --range 100 \
        plus:count=15 \
        minus:count=15 \
        einmaleins:factors=2-9,count=15 \
        division:factors=2-9,count=15 >/dev/null
    pdfs+=("$out.pdf")
    echo "rendered sheet (seed=$seed)"
done

if [ "$duplex" = true ]; then
    combined="$tmpdir/combined.pdf"
    if [ "$count" -eq 1 ]; then
        cp "${pdfs[0]}" "$combined"
    else
        pdfunite "${pdfs[@]}" "$combined"
    fi
    lp -d "$printer" -o sides=two-sided-long-edge "$combined"
    echo "queued $count sheets duplex on $printer (seeds $start_seed..$end_seed)"
else
    for pdf in "${pdfs[@]}"; do
        lp -d "$printer" "$pdf"
    done
    echo "queued $count sheets single-sided on $printer (seeds $start_seed..$end_seed)"
fi
