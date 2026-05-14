#import "lib.typ": cols-for, font-size-for, footer, header, problem-grid

#let data = json(sys.inputs.data)

#set page(paper: "a4", margin: 1.4cm, footer: footer(data.seed, data.generated))
#set text(font: "DejaVu Sans", size: font-size-for(data.klasse))

#header([#data.title — Lösungen], data.klasse)

#for section in data.sections {
  if data.sections.len() > 1 {
    v(0.2em)
    text(weight: "bold", size: 1.1em)[#section.title]
    v(0.1em)
  }
  problem-grid(section.problems, cols-for(data.klasse), true, data.at("range_", default: none))
  v(0.4em)
}
