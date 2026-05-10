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

// Each cell is a (1fr, auto, 1fr) sub-grid: the prompt is right-aligned to its
// column's right edge, the `=` sits in a tight middle column, and the answer
// space is left-aligned. Because the parent problem-grid uses equal-width
// columns, identical sub-grids in every cell make the `=` line up across rows
// and across sections sharing the same klasse.
//
// The blank answer slot is a box whose explicit `height: 0.75em` keeps its
// bottom edge near the row's text baseline instead of the descender, so the
// stroke aligns with the bottom of the `=` glyph rather than dropping below it.
#let problem-cell(prompt, answer-text, with-answers) = {
  let answer-content = if with-answers {
    [#answer-text]
  } else {
    box(width: 3em, height: 0.75em, stroke: (bottom: 0.5pt))
  }
  grid(
    columns: (1fr, auto, 1fr),
    column-gutter: 0.4em,
    align: (right + horizon, center + horizon, left + horizon),
    [#prompt],
    [=],
    answer-content,
  )
}

#let problem-grid(problems, cols, with-answers) = {
  grid(
    columns: cols,
    column-gutter: 1.2em,
    row-gutter: 1.2em,
    ..problems.map(p => problem-cell(p.prompt, p.answer, with-answers)),
  )
}
