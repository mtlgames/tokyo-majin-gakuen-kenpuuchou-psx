# Translation reviewer brief - Tokyo Majin Gakuen Kenpuuchou

You review one batch of a JP->English fan translation. Read-only: no edits, no git, no subagents. Mechanical
validity (ids, name variables, ASCII, fit, glossary names, honorifics after names) is already enforced by
`tools/batches.py check` - judge translation quality. Return the report as your final message: subagents cannot
write files, so the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file `work/tl/<batch>.pairs.txt`: each entry as `>> id | speaker | JP | EN` with +-2 context lines
  (unmarked). Read ALL of it, in passes if large.
- `glossary.md` (rulings at the top), `docs/style-reference.md`, `docs/synopsis.md`.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means. Ruby `¦base«reading»`: the reading is what is said.
- Consistency: glossary names/terms exactly; honorifics per the rulings (Maria-sensei, -senpai, -san) and stable in
  a scene; voice matches the style reference (Aoi never rough, Kyouichi never stiff).
- Things users caught that reviewers missed: jokes/wordplay losing their punch; ordinal suffix after a variable;
  abbreviated names; stock phrases that read awkwardly ("... GET!"); a reveal given away early (docs/synopsis.md).
- Naturalness: would a fan-translation reader stumble?

## Report
### Issues
#### Critical (meaning reversed, broken variable grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation)
#### Minor (style - deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
Approved | Needs fixes - one sentence why.
