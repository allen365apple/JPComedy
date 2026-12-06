<!--
最後更新：2026-12-06 18:00（台北時間）
誰幫忙的：看笑小柏（Claude Code Opus）
修改摘要：新增 chunk 翻譯的畫面字卡 OCR 線索使用規則。
-->
### ON-SCREEN TEXT CLUES (WHEN PRESENT)
Some runs include `【畫面字卡／名牌 OCR 線索】`: telops and nameplates that local
OCR read from frames inside (or just around) your chunk's time range, with an
approximate time span and screen position.
- Use them to confirm how names, combi names, programme terms, and props are
  WRITTEN, and to identify who is being introduced or speaking.
- The pre-pass `proper_nouns` / `characters` mappings stay authoritative; OCR
  only helps you where the briefing is silent or the ASR is clearly garbled.
- OCR can misread stylized fonts; trust the reference images when they differ.
- Telop text is not dialogue: do not add, merge, or split blocks for it, and
  never translate a telop into a block whose source line did not say it.
