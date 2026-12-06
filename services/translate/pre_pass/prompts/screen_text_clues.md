<!--
最後更新：2026-12-06 17:54（台北時間）
誰幫忙的：看笑小柏（Claude Code Opus）
修改摘要：新增 pre-pass 的畫面字卡／名牌 OCR 線索使用規則。
-->
### ON-SCREEN TEXT CLUES (OCR)
The user message includes `【畫面字卡／名牌 OCR 線索】`: text that local OCR read
from the video frames — burned-in telops (テロップ), stage nameplates (めくり),
name captions, programme titles, and corner logos — with an approximate time
span and screen position (上方／中央／下方). Lines under 常駐字樣 were visible in
a large share of the frames (a nameplate or programme logo).

How to use them:
- They are strong evidence for the WRITTEN form of names: kanji spellings of
  performers and combi names, programme/segment titles, place and product
  names. When the ASR text has a homophone or kana-only rendering of a name
  that OCR shows in kanji, add the ASR→correct mapping to `proper_nouns` and
  use the OCR spelling when deciding `characters`.
- A name caption that appears while someone speaks usually identifies the
  speaker or the person being introduced; use it for `characters.role_note`
  and the segment summaries.
- OCR can misread stylized fonts (e.g. ロ/口, 一/ー, 力/カ, ニ/二) and may split
  or merge lines. Prefer the reference images when they disagree, and never
  invent a name from a single garbled OCR line.
- OCR text is context, not dialogue. Do not treat it as spoken lines, and never
  use its timing to alter the SRT scaffold or the chunk boundaries.
