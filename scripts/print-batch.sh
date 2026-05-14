#!/usr/bin/env bash
# Generate N Grundschule math worksheets and print just the worksheets
# (not the Lösungen) to the HP LaserJet via CUPS. Run with -h for usage.

set -euo pipefail

usage() {
    cat <<'EOF'
Usage: scripts/print-batch.sh [--duplex] [-h|--help] [count] [klasse] [start-seed]

Generate N Grundschule math worksheets and print just the worksheets
(not the Lösungen) to the HP LaserJet via CUPS.

Re-running with the same start-seed reproduces the same sheets (the
generator is fully deterministic per seed). Bump start-seed to avoid
matching previously-printed sets. The Lösungen PDFs are generated
alongside but discarded via tempdir cleanup.

Options:
  -h, --help    show this help and exit
  --duplex      combine all rendered worksheets into one PDF (via
                pdfunite) and send a single duplex print job
                (sides=two-sided-long-edge). Result: two different
                worksheets per physical sheet of paper, halving paper
                usage. Without --duplex each worksheet is printed as
                its own single-sided job.

Positional args (defaults in brackets):
  count       [5]   number of worksheets to generate
  klasse      [2]   grade level 1..4 (controls font size and column count)
  start-seed  [1]   seed for the first worksheet; subsequent worksheets
                    use start-seed+1, start-seed+2, ...

Examples:
  scripts/print-batch.sh                  # 5 sheets, klasse 2, seeds 1..5
  scripts/print-batch.sh 10               # 10 sheets, klasse 2, seeds 1..10
  scripts/print-batch.sh 5 3              # 5 sheets, klasse 3, seeds 1..5
  scripts/print-batch.sh 5 2 100          # 5 sheets, klasse 2, seeds 100..104
  scripts/print-batch.sh --duplex 10      # 10 sheets on 5 physical sheets, two-sided
EOF
}

duplex=false
while [ $# -gt 0 ]; do
    case "$1" in
        -h|--help)
            usage
            exit 0
            ;;
        --duplex)
            duplex=true
            shift
            ;;
        *)
            break
            ;;
    esac
done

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
