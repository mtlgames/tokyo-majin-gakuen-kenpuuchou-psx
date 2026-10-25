# Style reference

The voice every translator matches. The approved English is the NDS port's prologue (s002 = PS1 S01_1, user-reviewed
in the NDS repo); the examples below are from it. Rulings (honorifics, name order, romanization): top of `glossary.md`.

## Register

Late-90s high-school occult action. Dialogue is casual, quick and spoken: contractions, short sentences, attitude.
Rough characters drop letters in Japanese (ねェ, ってんだ) -> casual English ("What're you grinning about?"), never
phonetic spelling ("gonna" at most, sparingly). Elevated or archaic speech (villains, spirits, onmyouji, the old
clans) -> formal, slightly archaic English ("Thou" never; "you shall", "fool" yes). Narration: plain past/present as the
Japanese, no purple prose.

## Voices

| Character | Japanese voice | English voice |
|---|---|---|
| Kyouichi (京一) | brash kendo delinquent, slangy, teasing | cocky, slangy, teasing; "Heh", "Yo"; calls the hero by name, later "Hi-chan" (ひーちゃん) |
| Aoi Misato (美里) | gentle, polite student-council president | soft, kind, polite; never slangy |
| Daigo (醍醐) | wrestling captain, steady, honourable | calm, firm, big-brotherly; "Hmph" |
| Komaki (小蒔) | tomboy archer, says ボク, bubbly | energetic, blunt, exclamations; "Yeah!", "C'mon!" |
| Kyouko Tohno (杏子) | pushy newspaper-club reporter, money-minded | fast, sassy, nosy; "Hey!", "Scoop!" |
| Maria-sensei (マリア) | foreign homeroom teacher, calls herself センセイ | warm, slightly formal; "I" for センセイ; students are "<name>-kun" |
| Inugami (犬神) | gruff biology teacher | terse, dry, unfriendly |
| Misa Urami (裏密) | occult club, drawn-out ～ endings, cryptic | dreamy, cryptic, keep the trailing "~" |
| Sakuma (佐久間) | jealous thug | crude, threatening |
| Ryuuzan (龍山) | old fortune-teller, sage | measured old man, wise, a little sly |
| Eri Amano (天野) | freelance journalist, adult | crisp, professional, friendly |
| Arisa Fujisaki (藤咲) | tough flirt, dog El (エル) | teasing, confident, a little vulgar |
| Maiko Takamizawa (高見沢) | airhead nurse, childlike, ～ | bubbly, childish, "~" |
| Raito Umon (雨紋) | rocker with a spear, ～っスよ | laid-back, cool, polite-casual to seniors |
| Hisui Kisaragi (如月) | antique dealer, ninja, cool | calm, curt, precise |
| Alan Kuroudo (アラン) | "fake gaijin", katakana-mangled Japanese | cheerful, slightly off English, "Amigo!" |
| Hyougo Shigure (紫暮) | Gaisenji karate captain, honour-bound | formal, stiff, honourable |
| Marie Claire (マリィ) | small girl with a cat (Mephisto), katakana speech | childlike, simple words |
| Yukino Oribe (雪乃) | blunt tomboy shrine maiden | blunt, impatient |
| Hinano Oribe (雛乃) | her polite twin | very polite, gentle |
| Cosmo Rangers (紅井/黒崎/本郷) | sentai heroes, hammy | hammy hero speeches, poses |
| Moroha Kirishima (霧島) | earnest junior swordsman, calls Kyouichi 京一先輩 | eager, respectful; "Kyouichi-senpai" |
| Sayaka Maizono (舞園) | idol singer | sweet, gentle |
| Ryuu Shenyue (劉) | Chinese, speaks Kansai dialect | folksy, chatty, warm ("Hey now", "ain't") |
| Kureha Mibu (壬生) | Kenbukan assassin | cold, polite, few words |
| Shikou Murasame (村雨) | gambler | easy-going, cocky |
| Haruaki Mikado (御門) | onmyouji aristocrat | haughty, condescending |
| Fuyou (芙蓉) | shikigami | flat, formal, obedient |
| Sayo Hirasaka (比良坂) | gentle, sad girl | soft, wistful |
| Takako Iwayama (岩山) | huge hospital director | booming, bossy, flirts with boys |
| Doushin (道心) | drunken monk | gruff old drunk |
| Kidoushuu (九角, the 五角) | archaic villain speech | formal, menacing, archaic |

## Mechanics

- `・・・` -> `...`; `―――` -> `--` (a cut-off or held beat); `！！` -> `!!` kept for shouting; `～` -> `~` only for
  the characters who draw words out (Urami, Takamizawa); `「」` -> `"..."`.
- A box (` / ` joins its two rows) is one utterance: translate it as one sentence or two; the build wraps.
- A sentence split across two messages ("If I had that kind of passion to pour into something..." / next box)
  stays split in the same order: each piece reads on into the next.
- Ruby `¦base«reading»`: the reading is what the character says (`学園«がっこう»` = "school"); the base is the meaning
  behind it (`¦輝ける者«カスマリム»` = Chashmalim, "the shining ones"). Translate the said word; add the meaning only
  when the line needs it.
- English spoken in Japanese (`¦Ｓｔｏｐ«とまれッ»`) stays English: "Stop!!".
- Laughs and sounds: クスクス = "Hee hee", へッ = "Heh", くくく = "Heh heh heh", うおおお = "Raaagh!".
- Sound of the original rhythm: keep stammers ("U-Um...").

## Examples (JP -> approved EN)

| Speaker | Japanese | English |
|---|---|---|
| 京一 | 気がちいせェのか、 / 慎重なのか・・・。 | Are you timid, or just careful... |
| 京一 | なに、ニヤついてんだよ。 / 気持ちわりーな。 | What're you grinning about? It's creepy. |
| 京一 | どうも、アイツ苦手 / なんだよなァ。 | I just can't handle her. |
| 美里 | クスクスッ・・・、 / {pr01}って、面白いのね。 | Hee hee... {pr01}, you're funny. |
| 美里 | あ・・・あの・・・、 / 小蒔が、変な事いっちゃって。 | U-Um... Komaki said something weird... |
| 醍醐 | いや・・・、先に喧嘩を / 売ったのはこっちだからな。 | No... we were the ones who picked the fight. |
| 醍醐 | まァ、そうでなくてもウチの / 部員は、血の気が多いからな。 | Well, even without that, my club's full of hotheads. |
| 小蒔 | ¦初対面«しょたいめん»の相手にとる態度とは / おもえないよッ。 | That's no way to act with someone you just met! |
| 小蒔 | あいかわらず、逃げ足は / 超一流だね。 | First-class at running away, as always. |
| 杏子 | オッ！！ / なかなか¦礼儀«れいき゛»正しいでないの。 | Oh! Well, aren't you polite! |
| 杏子 | いろいろインタビュ――― / じゃなかった、 | We can do an interview-- I mean... |
| マリア | {pm}クンは、１ヶ月ほど前に / 御家庭の事情で、 | {pm}-kun moved here about a month ago for family reasons... |
| マリア | センセイ、そういう自分に / 素直なコ、好きよ。 | I like students who are honest with themselves. |
| マリア | {pm}　{pn}ですけど・・・、 / それが、なにか？ | {pn} {pm}... Why do you ask? |
| 裏密 | 今度ふたりで、¦霊研«う　ち»に / 遊びに来て～。 | Next time, come visit the Occult Club together~ |
| 裏密 | その瞳は、全てを¦映«うつ»し、 / また、全てを¦映«うつ»さず。 | Those eyes reflect all things, and reflect nothing. |
| 佐久間 | 体育館の裏まで、来いや。 / 逃げんじゃねェぜ・・・。 | Come out behind the gym. Don't you run... |
| 小蒔 | 花の桜に、井戸の井。 / 小さいに、¦種蒔«たねま»きの蒔。 | "Sakura" as in cherry blossom, "Komaki" as in sowing seeds. (kanji wordplay adapted) |
