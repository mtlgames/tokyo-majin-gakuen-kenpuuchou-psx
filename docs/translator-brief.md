# Translator brief - Tokyo Majin Gakuen Kenpuuchou (PS1, 1998)

You translate part of the Japanese script of Tokyo Majin Gakuen Kenpuuchou into English for a fan patch: a
late-90s high-school occult action RPG/visual novel set in Shinjuku; the silent hero is a transfer student.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before
the next. Do all translation yourself; do not dispatch subagents. Run commands from the repo root.

## Read first (once)
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `glossary.md` - rulings at the top (honorifics, name order), Speakers and Terms tables, Name variables. Binding.
3. `docs/synopsis.md` - who is who and the late reveals. Don't give a reveal away early.
Then per batch: `work/tl/<batch>.terms.txt` - the glossary rows that occur in that batch.

## Input: `work/tl/<batch>.tsv`
`# ctx` lines first: lead-in messages before the batch (speaker, Japanese, English if any), context only.
Then `id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`:
- speaker: the English tag (already decided; don't translate it), `-` for none.
- form: dialog | narration | caption (place/time caption, one short line) | recap (Old School "story so far" line).
- ` / ` separates the rows of one box: translate the box as one utterance.
- limit: letters per row and rows per box. Over one box (2 rows) is allowed: the build continues it in a second or
  third box with the same tag. Aim for one box; two when the Japanese is dense. Captions and recaps: one line, hard.
Lines are in story order: use neighbours for context. Some messages are pieces of one sentence: make them read on.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id exactly once, same order. Plain ASCII: straight quotes, `...`, `--`; no tabs
inside the English, no Japanese or fullwidth characters, no `\uXXXX`. No manual line breaks: the build wraps. (`\n`
forces a row break; almost never needed.)

## Validate
`python -X utf8 tools/batches.py check <batch>`; fix every reported id until it prints OK. It checks ids, ASCII,
name variables, fit, glossary names/terms in the line and honorifics after names. "note: N boxes" lines are not
errors (check those lines are as tight as the meaning allows).

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning. Don't add details the Japanese
  doesn't state; don't summarise or skip. Adapt wordplay so the joke still lands (no translator notes).
- Names and terms exactly as in the glossary, full forms (never abbreviate to fit). A name in the Japanese line
  stays in the English line (the check enforces it).
- Honorifics as in Japanese (glossary rulings): 美里さん = "Misato-san", 京一先輩 = "Kyouichi-senpai", 龍山先生 =
  "Ryuuzan-sensei", マリア先生 = "Maria-sensei"; bare 先生 addressing a teacher = "Sensei". Family words stay
  English (お姉さん = "big sister" unless used as an address term: then "onee-san", see glossary).
- Given name first: `{pm}　{pn}` -> `{pn} {pm}`; 緋勇龍麻 -> Tatsuma Hiyuu.
- Name variables: copy every `{pm}` `{pn}` `{pa}` `{prNN}` exactly. `{prNN}` already includes the honorific the game
  picks: never write `{pr01}-kun`. No letters glued on (`{pn}s`), no a/an right before one. `{pm}-kun` is fine.
- `・・・` -> `...`, `―――` -> `--`, `～` only for characters who draw words out (Urami, Takamizawa).
- Numbers: words below ten in dialogue, digits for 10 and up, years, times and stats (see the notes below); no
  ordinal suffix after a variable.
- Mistakes earlier fan translations made here: "Ms. Maria" (must be Maria-sensei); dropping 先輩 ("the senior");
  surname-first names; summarising a rambling Urami line instead of translating it; one character's slang leaking
  into another's voice (Aoi and Hinano never speak rough).

## Notes from earlier batches (reviewer findings)
- Answers to negative questions: 「行かないのか？」「ええ」 = "No, I'm not." (agrees with the negative), never "Yes".
- American English: "you guys"/"you kids", never "you lot"; spell out small numbers in dialogue ("two months").
- A ruby joke keeps both layers: ¦女の子«よけいなモノ» = "'extras' (girls)", not just "girls".
- Make referents explicit when the Japanese is clear but English "his/her" would point at the wrong person.
- Laughs: へへへ = "Heh heh", ふふふ/うふふ (Misato, Maria) = "Hee hee" or "Fufu"; Urami = "Hee hee~".
- Repeated branch lines (same Japanese in two routes) get the same English.
- Numbers: words below ten in dialogue ("four members", "second-year", "three years"); digits only when the box
  forces it. けッ = "Tch", へッ = "Heh". "~" only for Urami and Takamizawa; nobody else, even when the JP has ～.
- Glossary titles keep their capital in running text ("the Director" for 院長先生); clubs are capitalised.
- Don't add words the Japanese lacks (gender, "pair", "rivals"); a ruby reading that replaces a pronoun is said as
  the reading (お前ら = "you guys", not "you two", unless only two are there).

## Consistency
Never edit `glossary.md`, other batches or any tool. For a recurring name or term not in the glossary, pick a form,
use it consistently, and report it.

## Report (reply with only this)
Batches done and entry counts; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
