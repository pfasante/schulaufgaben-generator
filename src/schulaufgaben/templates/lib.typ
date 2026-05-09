// Shared layout helpers.

#let font-size-for(klasse) = {
  if klasse == none { 14pt }
  else if klasse <= 1 { 18pt }
  else if klasse <= 2 { 16pt }
  else if klasse <= 3 { 14pt }
  else { 12pt }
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

#let footer(seed) = {
  align(right)[#text(size: 0.7em, fill: gray)[seed=#seed · #datetime.today().display()]]
}

#let problem-cell(prompt, answer-text, with-answers) = {
  if with-answers {
    [#prompt = #answer-text]
  } else {
    [#prompt = #box(width: 3em, stroke: (bottom: 0.5pt))[#h(1pt)]]
  }
}

#let problem-grid(problems, cols, with-answers) = {
  grid(
    columns: cols,
    gutter: 1.2em,
    ..problems.map(p => problem-cell(p.prompt, p.answer, with-answers)),
  )
}
