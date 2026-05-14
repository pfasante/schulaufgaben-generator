// Shared layout helpers.

#let font-size-for(klasse) = {
  if klasse == none { 12pt }
  else if klasse <= 1 { 15pt }
  else if klasse <= 2 { 13pt }
  else if klasse <= 3 { 11pt }
  else { 10pt }
}

#let cols-for(klasse) = {
  if klasse == none { 3 }
  else if klasse <= 1 { 4 }
  else if klasse <= 3 { 3 }
  else { 2 }
}

// Width of each operand column inside problem-cell, sized to fit the widest
// operand that the worksheet-wide range admits. Falls back to a generous
// default when range is none (worksheets with only einmaleins/division).
#let operand-width(range) = {
  if range == none { 1.6em }
  else if range <= 10 { 1.0em }     // up to 2 chars: "10"
  else if range <= 100 { 1.5em }    // up to 3 chars: "100"
  else { 2.0em }                    // up to 4 chars: "1000"
}

// Compact one-line metadata row beneath the title: "Klasse N | Name: ___ | Datum: ___".
// Saves two lines compared to a centred Klasse line + separate Name/Datum row.
#let header(title, klasse) = {
  align(center)[#text(weight: "bold", size: 1.15em)[#title]]
  v(0.3em)
  grid(
    columns: (auto, 1fr, 1fr),
    column-gutter: 1.2em,
    align: horizon,
    if klasse != none [Klasse #klasse] else [],
    [Name: #h(0.5em) #box(width: 1fr, repeat[.])],
    [Datum: #h(0.5em) #box(width: 1fr, repeat[.])],
  )
  v(0.6em)
}

#let footer(seed, generated) = {
  align(right)[#text(size: 0.7em, fill: gray)[generated with schulaufgaben-generator · seed=#seed · #generated]]
}

// Each cell is a 5-column sub-grid: right-aligned left operand, centred
// operator, right-aligned right operand, `=`, then the answer / blank.
// Splitting the prompt on its two spaces (canonical "a OP b" format with
// space-padded operator) lets the operator and equals signs line up
// across every row, not just the `=`. Right-aligning both operands gives
// place-value alignment — digits stack by units / tens / hundreds, which
// matches how teachers handwrite practice sets.
//
// The blank answer slot is a box whose explicit `height: 0.75em` keeps its
// bottom edge near the row's text baseline instead of the descender, so the
// stroke aligns with the bottom of the `=` glyph rather than dropping below it.
#let problem-cell(prompt, answer-text, with-answers, range) = {
  // Don't shadow Typst's built-in `left` / `right` alignment keywords —
  // use `lhs` / `rhs` for the operand strings.
  let parts = prompt.split(" ")
  let lhs = parts.at(0)
  let op = parts.at(1)
  let rhs = parts.at(2)
  let w = operand-width(range)
  // The answer column is `1fr` (stretchy), so the writing blank fills the
  // remainder of the parent column's width — making each cell visually use
  // its full slot rather than appearing left-clustered or padded. Cross-row
  // alignment of operator and `=` is preserved because the four leading
  // columns (lhs, op, rhs, =) are fixed-width and identical across cells.
  // For the Lösungen, the answer text sits at the left of the same stretchy
  // column; visually flush with `=`, with empty space to the right.
  let answer-content = if with-answers {
    [#answer-text]
  } else {
    box(width: 100%, height: 0.75em, stroke: (bottom: 0.5pt))
  }
  grid(
    columns: (w, auto, w, auto, 1fr),
    column-gutter: 0.4em,
    align: (
      right + horizon, center + horizon, right + horizon,
      center + horizon, left + horizon,
    ),
    [#lhs],
    [#op],
    [#rhs],
    [=],
    answer-content,
  )
}

#let problem-grid(problems, cols, with-answers, range) = {
  grid(
    columns: cols,
    column-gutter: 1.2em,
    row-gutter: 1.2em,
    ..problems.map(p => problem-cell(p.prompt, p.answer, with-answers, range)),
  )
}
