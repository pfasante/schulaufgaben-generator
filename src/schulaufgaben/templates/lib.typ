// Shared layout helpers.

#let font-size-for(klasse) = {
  if klasse == none { 11pt }
  else if klasse <= 1 { 13pt }
  else if klasse <= 2 { 11pt }
  else if klasse <= 3 { 10pt }
  else { 9pt }
}

#let cols-for(klasse) = {
  if klasse == none { 3 }
  else if klasse <= 1 { 4 }
  else if klasse <= 3 { 3 }
  else { 2 }
}

#let header(title, klasse) = {
  align(center)[#text(weight: "bold", size: 1.4em)[#title]]
  if klasse != none {
    align(center)[Klasse #klasse]
  }
  v(0.6em)
  grid(
    columns: (1fr, 1fr),
    [Name: #h(0.5em) #box(width: 1fr, repeat[.])],
    [Datum: #h(0.5em) #box(width: 1fr, repeat[.])],
  )
  v(1em)
}

#let footer(seed, generated) = {
  align(right)[#text(size: 0.7em, fill: gray)[seed=#seed · #generated]]
}

// Each cell is a (1fr, auto, 1fr) sub-grid: the prompt is right-aligned to its
// column's right edge, the `=` sits in a tight middle column, and the answer
// space is left-aligned. Because the parent problem-grid uses equal-width
// columns, identical sub-grids in every cell make the `=` line up across rows
// and across sections sharing the same klasse.
#let problem-cell(prompt, answer-text, with-answers) = {
  let answer-content = if with-answers {
    [#answer-text]
  } else {
    box(width: 3em, stroke: (bottom: 0.5pt))[#h(1pt)]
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
    row-gutter: 0.6em,
    ..problems.map(p => problem-cell(p.prompt, p.answer, with-answers)),
  )
}
