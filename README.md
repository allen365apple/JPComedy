<!--
最後更新：2026-12-06 18:51（台北時間）
誰幫忙的：看笑小柏（Claude Code Opus）；先前：網站小柏（Claude Code Opus 5.5 協助）
修改摘要：在「新功能與進階選項」補一句 setup 可選三家 AI 與雙語／譯註，以及 Claude／Codex 新預設模型。
-->
# JPComedy｜把日本搞笑影片翻成繁體中文字幕

圖文新手教學網頁：https://allen365apple.github.io/JPComedy/guide/

嗨，我是「看我笑話工作室」的柏文。

我看到 [elishahung 的 Owarai GrillMaster](https://github.com/elishahung/owarai-grillmaster) 後，覺得這個工具很棒，所以把它 fork 下來，再加上我自己翻譯日本綜藝、漫才和 Podcast 時需要的功能。

以前因為資源落差，日本搞笑那邊有很多內容，但台灣的我們不一定有辦法接觸。現在希望透過這個工具，讓台灣漫才圈的大家更容易一起取得、攝取更多日本搞笑資源，在觀看、翻譯與討論中一起進步，也讓更多人認識日本搞笑。

這個工具可以幫你：

- 把日文影片轉成繁體中文字幕。
- 把字幕直接燒進影片，使用白字、實心黑底、正常字重的版型。
- 中文字幕固定使用實心黑底並置底；不自動辨識或避開畫面上的日文大字卡。
- 使用共用漫才詞庫，統一藝人、組合、節目和術語的譯名。
- 重新執行時沿用已完成的步驟，減少重做和額外消耗。

如果你完全不懂程式，不需要自己研究安裝指令；照下面的方式，把工作交給 ChatGPT、Claude 或 Google（Gemini／Antigravity）即可。

## 新手先準備兩樣東西

### 1. AI 服務：ChatGPT、Claude 或 Google 選一個

AI 會代你操作電腦、安裝 JPComedy 需要的工具，並協助你執行翻譯。三家選一家即可：

- ChatGPT：下載並登入 [ChatGPT 桌面版](https://chatgpt.com/download/)（含 Codex）。
- Claude：下載 [Claude Desktop](https://claude.com/download/)；其他資訊請看 [Claude 官方頁面](https://claude.com/pricing)。
- Google：下載 [Google Antigravity](https://antigravity.google/download)，安裝步驟見下方。

| | ChatGPT（Codex） | Claude（Claude Code） | Google（Antigravity） |
| --- | --- | --- | --- |
| 價格 | Plus 約 NT$660／月（US$20）；Go 約 NT$265／月（US$8，美國價；部分市場有在地定價） | Pro 月繳約 NT$660／月（US$20）；年繳一次約 NT$6,610（US$200，約等於每月 NT$550／US$17） | Google AI Pro 約 NT$660／月（US$19.99）；年繳約 NT$6,610（US$199.99） |
| 適合誰 | 想用 ChatGPT 桌面版（含 Codex）的人 | 已經有 Claude Pro 的人 | 已有 Google AI 訂閱，或想先免費試的人 |
| 免費方案 | 有，含 Codex，用量有限 | 有，但沒有 Claude Code（要 Pro 以上） | 有，每週刷新的額度（官方未公布具體次數） |

<sub>新台幣為美國官方價估算，匯率 1 USD ≈ NT$33.07（[臺灣銀行](https://rate.bot.com.tw/xrt/)牌告即期賣出，2026-12-06）。實際售價、信用卡匯率與手續費可能不同，以結帳畫面為準。</sub>

來源（查證日期 2026-12-06）：[ChatGPT Plus](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus)、[ChatGPT Go](https://openai.com/index/introducing-chatgpt-go/)、[Codex 與 ChatGPT 方案](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)、[Codex 方案頁](https://chatgpt.com/codex/pricing)、[Claude 價格](https://claude.com/pricing)、[Google AI 方案](https://one.google.com/about/google-ai-plans/)、[Antigravity 方案](https://antigravity.google/docs/plans)、[Antigravity 價格](https://antigravity.google/pricing)。

#### Google Antigravity 安裝步驟

官方來源：[下載頁](https://antigravity.google/download)、[開始使用](https://antigravity.google/docs/getting-started)、[權限說明](https://antigravity.google/docs/permissions)、[FAQ](https://antigravity.google/docs/faq)、[Gemini CLI 個人帳號停用公告](https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals)。查證日期：2026-12-06。

1. 到 [官方下載頁](https://antigravity.google/download) 下載安裝檔（macOS 13 以上、Windows 10 64 位元以上、Linux）。
2. 安裝：macOS 打開 .dmg，拖進 Applications；Windows 執行 .exe，跟著安裝精靈走。
3. 啟動後，用個人 Google 帳號從瀏覽器登入（需滿 18 歲、在支援地區；2026-12-06 查官方 FAQ，台灣在名單內）。
4. 在左側按 New Project，再按 Add Folder 選資料夾，最後按 Create。
5. 模式選 Local，然後在輸入框下指令。

也可以用 CLI：macOS／Linux 執行 `curl -fsSL https://antigravity.google/cli/install.sh | bash`，Windows PowerShell 執行 `irm https://antigravity.google/cli/install.ps1 | iex`；用 `agy --version` 確認，再進到資料夾執行 `agy`。

- 預設模式下，指令在隔離沙盒裡跑，沒有網路；需要連網或超出沙盒時會停下來請你同意。安裝 JPComedy 要下載、裝工具，所以會跳出很多次，看清楚用途再按同意。Turbo 模式不會問，但官方列為完整檔案系統存取，不建議新手使用。
- Gemini CLI 對個人帳號已在 2026-06-18 停用，個人帳號請改用 Antigravity。
- Gemini 網頁和手機聊天 App 是聊天與上傳檔案用的；官方頁沒有說它能在你的電腦上安裝並執行指令，不適合拿來裝 JPComedy。

### 2. ElevenLabs API

ElevenLabs 主要負責把影片日文語音轉成「有時間軸的日文字幕」（ASR），之後再由你選的 AI 協助翻成繁體中文。建議使用 **Pay as you go 按量計費**，不用固定訂閱月方案；目前 Scribe v2 批次語音辨識約 **NT$6.6／小時（US$0.20）**（[ElevenLabs API 價格](https://elevenlabs.io/pricing/api)，2026-12-06）。

簡單估算：如果一次準備 **NT$330（US$10）** 的使用額度，大約可以處理 **50 小時音訊**。換算成影片大約是：

- 1 小時一部：約 50 部。
- 1.5 小時一部：約 33 部。
- 30 分鐘一部：約 100 部。

依目前 JPComedy 的實際使用經驗，一部常見影片的日文 ASR 約 **NT$8**；實際仍會依影片長度與當時價格變化。

註冊與取得 API Key（官方步驟，查證日期 2026-12-06）：

1. 到 [ElevenLabs](https://elevenlabs.io/) 建立帳號並登入。
2. 左側欄點 Developers，選 API Keys 分頁，建立一把 Key（可以取名）。
3. Key 預設是受限制的，要勾選開放「語音轉文字」（Speech to Text）；也可以替每把 Key 設定額度上限。
4. 完整的 Key 只會在剛建立時顯示一次，之後只看得到名稱和最後四碼。
5. 在 Developers settings 的 Top Up 預付儲值，最低 US$5（約 NT$165）；沒有付款方式會先要求新增。餘額用完（且沒開自動儲值）時服務會立刻暫停。

來源：[API Key 說明](https://elevenlabs.io/docs/help-center/technical/how-do-i-authorize-myself-using-an-api-key)、[預付額度說明](https://elevenlabs.io/docs/overview/administration/pay-as-you-go)。

申請好 API Key 後，不要把 Key 貼到聊天或 GitHub；請讓 AI 引導你在自己的電腦上安全設定。

## 把這段 prompt 貼給 AI

把下面整段貼給你選的 AI，它會先確認自己是哪一種 AI，再照對應的方式做。

```text
我想在這台電腦安裝並使用 JPComedy，請使用這個 GitHub repository：
https://github.com/allen365apple/JPComedy

請先確認你現在是哪一種 AI 與使用模式，再照對應的方式做事（如果不確定，請先問我）：
- ChatGPT／Codex：直接在 Codex 裡操作。
- Claude／Claude Code：直接在 Claude Code 裡操作。
- Gemini／Google Antigravity：請把 JPComedy 的資料夾當作專案（Local 模式）來操作；需要連網、安裝工具或在專案資料夾外執行的指令，請先說明用途，等我同意再執行；裝好後可用 agy models 確認我的帳號有哪些模型可用。

請完整幫我完成以下事情，並用繁體中文一步一步引導我：
1. 檢查這台電腦的環境，安裝 JPComedy 及它需要的工具與檔案。
2. 教我如何申請 ElevenLabs 帳號與 API Key，並說明它的用途、方案和可能的費用。請不要要求我把 API Key 貼在這個對話裡，改為引導我在本機安全設定。
3. 請先上你所屬廠商的官方網站（ChatGPT／Codex 看 OpenAI、Claude／Claude Code 看 Anthropic、Gemini／Antigravity 看 Google），查目前最新的模型清單與價格，不要憑記憶回答。然後推薦一個「夠新、適合翻譯日文節目、而且划算」的模型給我，說明大概費用（盡量換算成新台幣）、額度和取捨。等我同意後，才檢查 JPComedy 的 .env 該怎麼設定 AGENT_*_MODEL 並完成設定；如果 JPComedy 不支援那個模型或後端，請先告訴我原因和建議做法，不要自己亂改程式碼。
4. 安裝完成後，簡單教我怎麼翻譯日文節目：我會提供影片網址或本機影片、節目或人物提示；請先檢查輸入，再告訴我可能使用的 AI 額度或費用，等我確認後才開始。
5. 翻譯時請協助我完成下載或讀取影片、日文語音辨識、繁體中文翻譯、字幕整理，以及輸出字幕或完成影片。
6. 如果遇到錯誤，請先用簡單中文解釋原因，再協助我繼續處理。

每次要執行可能付費、下載檔案、修改設定或要求系統權限的操作，請先說明用途並等我確認。不要把我的 API Key、密碼或 cookies 顯示在對話、寫進 GitHub 或提交到公開檔案。
```

之後照著 AI 的指示操作即可。第一次建議先用短片測試；ElevenLabs 的語音辨識和其他 AI 翻譯可能會消耗額度。

## 開始翻譯

安裝完成後，回到同一個 ChatGPT 或 Claude 對話，直接提供影片網址或本機影片，並補充節目、人物、固定譯名等提示。

YouTube、Bilibili、AcFun 等網站是否能下載，取決於影片權限與 `yt-dlp` 支援。如果下載失敗，可以先用你有權取得的本機影片。

## 完成後的檔案在哪裡？

新完成的影片會放在 `projects/中文片名__影片ID/`。中文片名由翻譯前的 AI 分析產生，後面的影片 ID 用來避免同名影片互相覆蓋；如果 AI 無法判斷片名，才會保留原本的影片 ID 資料夾。已經完成的舊專案不會被自動改名：

| 檔案 | 用途 |
| --- | --- |
| `video.mp4` | 原始影片 |
| `video.cht.finalized.srt` | 繁體中文字幕，可拖進 VLC |
| `video.cht.ass` | 帶樣式的字幕 |
| `.burnin/.../video.cht.blackbox.mp4` | 字幕已經直接燒進去的影片 |
| `.glossary/snapshot.json` | 這部影片實際採用的詞庫版本 |

中途失敗時，回到原本的 ChatGPT 或 Claude 對話，請它檢查狀態並繼續處理。已完成的階段會沿用；還沒完成的付費請求可能會重新執行，所以不要一直重試不明錯誤。

## 漫才詞庫

請開啟 [漫才詞庫網頁](https://allen365apple.github.io/JPComedy/)。網頁內已有操作方式；如果要新增或修改資料，請向柏文索取共用編輯密碼。

## 預設字幕樣式

設定放在 [preferences.json](preferences.json)：

- 白字、實心黑底、不加粗。
- 正常字幕放在畫面下方。
- 不自動分析日文大字卡時段或移動中文字幕。
- 字級與邊界以 GitHub 上的 [preferences.json](https://github.com/allen365apple/JPComedy/blob/main/preferences.json) 為準（目前字級 110）。
- Podcast 影片左側 1/3 放封面，右側 2/3 放大字幕。

API Key、密碼、cookies 和私人影片不要貼進 AI 對話，也不要提交到 GitHub。

## 新功能與進階選項

以下功能都可以用 `.env` 設定開關；括號內是預設值。要只在某一次執行開啟，也可以加在指令後面（例如 `--bilingual`、`--annotate`）。

模型名稱集中在 `services/inference/model_catalog.py`：Gemini 預設是 `gemini-4-neon`，帳號或方案沒有 Neon 時，`.env` 沒指定模型的階段會自動改用 `gemini-4-hydrogen` 並在紀錄說明原因；你在 `.env` 的 `AGENT_*_MODEL` 寫明的模型一律照用，不會被替換。Claude 預設 `claude-opus-5-5`、Codex 預設 `gpt-6.2-sol`（需 Codex CLI 0.166.0 以上）。`jpcomedy.py --setup` 會讓你選 ChatGPT、Claude 或 Google，並詢問要不要開雙語字幕與文化哏譯註（直接按 Enter＝都不開）；選 Google 時預設寫入 `gemini-4-neon`，帳號沒有 Neon 請把 `.env` 裡的 neon 改成 `gemini-4-hydrogen`。

### 中日雙語字幕（預設：關，`SUBTITLE_LAYOUT=mono`）

- 設 `SUBTITLE_LAYOUT=bilingual`，或執行時加 `--bilingual`。
- 中文維持原本的大小與樣式；日文原文用約中文 50% 的小字放在中文正下方。日文字級比例可在 `preferences.json` 的 `ja_font_scale` 調整。
- 日文來自同一句的 ASR 原文（`video.ja.srt`，用時間碼對齊），不另外花 AI 額度。另外會輸出 `video.cht-ja.srt`（中日對照 SRT）。

### 文化哏譯註（預設：關，`ENABLE_CULTURAL_ANNOTATIONS=false`）

- 設 `ENABLE_CULTURAL_ANNOTATIONS=true`，或執行時加 `--annotate`。
- AI 會挑出台灣觀眾不一定懂的哏（日本藝人、節目、地名、時事、流行語、雙關等），寫 25 字內的中文註解，顯示在畫面上方（「註：…」）。顯示時段由程式決定：跟著那句台詞出現、不提早破梗、至少停留 2.5 秒、譯註之間不重疊。
- 單語、雙語都能用，不會影響下方字幕或黑底大字版面的 Above／Bottom 避讓。
- SRT 怎麼呈現由 `ANNOTATION_SRT_MODE` 決定：`separate`（預設，另存 `video.notes.srt`，主字幕不變）、`inline`（在該句下方加一行「（註：…）」）、`skip`（只放在 ASS）。
- 預設關閉的原因：會多一次 AI 呼叫、多花時間，而且譯註會直接燒進影片，建議先在短片確認品質再常態開啟。

### 畫面字卡／名牌 OCR 當翻譯線索（預設：自動，`SCREEN_OCR=auto`）

- 翻譯前會每隔幾秒（`SCREEN_OCR_INTERVAL_SECONDS`，預設 4 秒）抽一張畫面，辨識字卡（テロップ）、舞台名牌（めくり）、人名字卡，去掉重複與台標雜訊後，交給事前分析與每一段翻譯當參考，幫助人名漢字和節目用語寫對。
- `auto`：Mac 上用內建的 Apple Vision（需要 Xcode Command Line Tools，第一次會自動編譯一個小工具）；其他電腦沒有可用引擎時會自動略過並記在紀錄中，翻譯照常進行。
- 也可以設 `SCREEN_OCR=tesseract`（需自行安裝 Tesseract 和日文語言包，較慢）或 `off`。
- 本機辨識，不花 AI 額度。結果在 `.ocr/ocr_clues.json`；想重做就刪掉 `.ocr/` 資料夾。
- 黑底大字燒字幕工具可加 `--ocr-ranges`，用辨識到的下方字卡時段自動把字幕抬高。

### 審校後自動整理本地詞庫候選（預設：開，`ENABLE_GLOSSARY_CANDIDATES=true`）

- 翻譯完成後，把本集用到、但詞庫還沒有的人名／用語，以及譯法和詞庫不同的詞，整理到 `projects/<影片>/glossary_candidates.md`（另有 `.json`）。
- **只是候選，不會自動寫進共用詞庫 jpcomedy-glossary。** 請人工確認後，再用「開啟漫才詞庫管理」或漫才詞庫網頁的既有流程新增。

### QA 審校報告（預設：開，`ENABLE_QA_REPORT=true`）

- 完成後產生 `projects/<影片>/qa_report.md`：字幕數、過長行、顯示過短／過長、閱讀速度、譯註列表、詞庫候選、OCR 線索摘要、被過濾的 ASR 片段等，方便人工檢查。

### ASR 幻覺／重複字過濾（預設：開，`ENABLE_ASR_HALLUCINATION_FILTER=true`）

- 自動清掉只有音符或「（拍手）」的字幕、收斂「あああああ…」這類失控重複；Whisper 專有的片尾幻覺（例如「ご視聴ありがとうございました」）只在使用 Whisper 時過濾。
- 規則表在 `services/asr_cleanup/rules.py`，被清掉的內容記在 `.asr/filtered_segments.json` 與 QA 報告。

### 本機 Whisper 語音辨識備援（預設：不用，`ASR_BACKEND=elevenlabs`）

- Apple 晶片 Mac 可設 `ASR_BACKEND=mlx-whisper`，不花 ElevenLabs 額度。需要自己另外安裝：`uv pip install mlx-whisper`（沒有裝會出現清楚的提示）。模型由 `WHISPER_MODEL` 指定。
- 品質通常不如 ElevenLabs Scribe，建議當作沒有網路或額度時的備案。Whisper 模式會用「漫才停頓防破梗」切句：在停頓和吐槽詞處切開，吐槽字幕不會提早出現。

### 已完成的影片換字幕版面

不用重跑 AI，就能重新產生字幕檔：

```bash
python main.py restyle projects/<影片資料夾> --bilingual   # 或 --mono、--no-notes
```

## 相關連結

- [收到網址後的快速翻譯流程](doc/快速翻譯操作流程.md)
- [進階翻譯與字幕操作](doc/使用指南.md)
- [翻譯工作流與實作筆記](doc/漫才翻譯工作流與實作筆記.md)
- [原作者的 Owarai GrillMaster](https://github.com/elishahung/owarai-grillmaster)

## 版權與分享提醒

請尊重影片原作者、演出者與平台的版權。本工具不代表你取得影片、字幕、翻譯或公開散布的權利；請只處理自己有權使用的內容，不要隨意下載、上傳或分享沒有取得授權的影片、字幕與翻譯成品。分享前也請確認所在地法律、平台規範與權利人的許可。

謝謝原作者，也謝謝長期分享日本搞笑翻譯資源的字幕組和前輩。希望這個工具能讓更多台灣夥伴一起看懂、討論、學習日本搞笑。

AI 翻譯結果也請務必人工確認。
