<!-- 最後更新：2026-12-06 17:45（台北時間） -->
<!-- 誰幫忙的：網站小柏（Claude Code 協助） -->
<!-- 修改摘要：加上圖文新手教學網頁連結、三家 AI 比較表、Google Antigravity 安裝小節與補充 prompt -->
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

如果你完全不懂程式，不需要自己研究安裝指令；照下面的方式，把工作交給 ChatGPT 或 Claude 即可。

## 新手先準備兩樣東西

### 1. AI 服務：推薦 ChatGPT 桌面版

建議先下載並登入 [ChatGPT 桌面版](https://chatgpt.com/download/)，再訂閱目前最便宜的付費方案即可。ChatGPT 會代你操作電腦、安裝 JPComedy 需要的工具，並協助你執行翻譯。

如果想使用 Claude，也可以下載 [Claude Desktop](https://claude.com/download/)；其他資訊請看 [Claude 官方頁面](https://claude.com/pricing)。

Google 的 Antigravity 是第三個選項，但 JPComedy 走 Google 這條路**尚未實測**。三家簡單比較（美國官方價；台灣售價未能確認，以結帳畫面為準。查證日期：2026-12-06）：

| | ChatGPT（Codex） | Claude（Claude Code） | Google（Antigravity） |
| --- | --- | --- | --- |
| 適合誰 | 想最穩的人；JPComedy 程式預設就是用 Codex | 已經有 Claude Pro 的人 | 已有 Google AI 訂閱，或想先免費試的人 |
| 入門價 | Plus US$20／月；Go US$8／月（Codex 用量有限） | Pro 月繳 US$20／月；年繳一次收 US$200（約 US$17／月） | Google AI Pro US$19.99／月，或 US$199.99／年 |
| 免費方案 | 有，含 Codex，用量有限 | 免費方案沒有 Claude Code | 有，每週刷新的額度（官方未公布具體次數） |
| 備註 | 預設推薦，最不容易卡關 | 需要 Pro 才有 Claude Code | 尚未實測；Pro 同價附 5 TB 雲端空間與其他 Google 服務 |

三家個人付費入門價差不多，價格上 Google 並沒有比較便宜；差別是 Google 有免費方案可試，且附贈雲端空間。三家都沒有公布可以互相比較的用量數字，所以無法斷言誰「每部影片最便宜」。想最穩選 ChatGPT；已有 Google AI 訂閱或想先免費試選 Google（等實測）；已有 Claude Pro 選 Claude。

來源：[ChatGPT Plus](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus)、[ChatGPT Go](https://openai.com/index/introducing-chatgpt-go/)、[Codex 與 ChatGPT 方案](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)、[Codex 方案頁](https://chatgpt.com/codex/pricing)、[Claude 價格](https://claude.com/pricing)、[Google AI 方案](https://one.google.com/about/google-ai-plans/)、[Antigravity 方案](https://antigravity.google/docs/plans)、[Antigravity 價格](https://antigravity.google/pricing)。

#### Google Antigravity 安裝步驟（尚未實測）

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
- 誠實提醒：我們還沒有實際用 Antigravity 跑過 JPComedy，不能保證能用。程式裡寫死對應的模型名是 Gemini 3.5 Flash 和 Gemini 3.1 Pro，而官方頁 2026-12-06 列的是 Gemini 4 Hydrogen、Neon、Carbon，模型名可能已過時，可能要先更新程式或設定。

### 2. ElevenLabs API

ElevenLabs 主要負責把影片日文語音轉成「有時間軸的日文字幕」（ASR），之後再由 ChatGPT 或 Claude 協助翻成繁體中文。建議使用 **Pay as you go 按量計費**，不用固定訂閱月方案；目前 Scribe v2 的語音辨識約為 **US$0.22／小時**。

簡單估算：如果一次準備 **US$10** 的使用額度，大約可以處理 **45 小時音訊**。換算成影片大約是：

- 1 小時一部：約 45 部。
- 1.5 小時一部：約 30 部。
- 30 分鐘一部：約 90 部。

依目前 JPComedy 的實際使用經驗，一部常見影片的日文 ASR 約 **NT$8**；實際仍會依影片長度與當時價格變化。請看 [ElevenLabs API 價格](https://elevenlabs.io/pricing/api)。

申請好 API Key 後，不要把 Key 貼到聊天或 GitHub；請讓 AI 引導你在自己的電腦上安全設定。

## 把這段 prompt 貼給 AI

```text
我想在這台電腦安裝並使用 JPComedy，請使用這個 GitHub repository：
https://github.com/allen365apple/JPComedy

請完整幫我完成以下事情，並用繁體中文一步一步引導我：
1. 檢查這台電腦的環境，安裝 JPComedy 及它需要的工具與檔案。
2. 教我如何申請 ElevenLabs 帳號與 API Key，並說明它的用途、方案和可能的費用。請不要要求我把 API Key 貼在這個對話裡，改為引導我在本機安全設定。
3. 安裝完成後，簡單教我怎麼翻譯日文節目：我會提供影片網址或本機影片、節目或人物提示；請先檢查輸入，再告訴我可能使用的 AI 額度或費用，等我確認後才開始。
4. 翻譯時請協助我完成下載或讀取影片、日文語音辨識、繁體中文翻譯、字幕整理，以及輸出字幕或完成影片。
5. 如果遇到錯誤，請先用簡單中文解釋原因，再協助我繼續處理。

每次要執行可能付費、下載檔案、修改設定或要求系統權限的操作，請先說明用途並等我確認。不要把我的 API Key、密碼或 cookies 顯示在對話、寫進 GitHub 或提交到公開檔案。
```

使用 Google Antigravity 時，在上面 prompt 後面再補這一段（作者建議的補充，尚未實測）：

```text
補充：我使用的是 Google Antigravity。請把 JPComedy 的資料夾當作專案（Local 模式）來操作。需要連網、安裝工具或在專案資料夾外執行的指令，請先說明用途，等我同意再執行。安裝完成後，請用 agy models 確認我的帳號有哪些模型可用，並檢查 JPComedy 的 .env 該怎麼設定 AGENT_*_MODEL 才能使用 Antigravity（gemini-agy 後端）；如果程式不支援我帳號上的模型名稱，請先告訴我原因和建議做法，不要自己亂改程式碼。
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

## 相關連結

- [收到網址後的快速翻譯流程](doc/快速翻譯操作流程.md)
- [進階翻譯與字幕操作](doc/使用指南.md)
- [翻譯工作流與實作筆記](doc/漫才翻譯工作流與實作筆記.md)
- [原作者的 Owarai GrillMaster](https://github.com/elishahung/owarai-grillmaster)

## 版權與分享提醒

請尊重影片原作者、演出者與平台的版權。本工具不代表你取得影片、字幕、翻譯或公開散布的權利；請只處理自己有權使用的內容，不要隨意下載、上傳或分享沒有取得授權的影片、字幕與翻譯成品。分享前也請確認所在地法律、平台規範與權利人的許可。

謝謝原作者，也謝謝長期分享日本搞笑翻譯資源的字幕組和前輩。希望這個工具能讓更多台灣夥伴一起看懂、討論、學習日本搞笑。

AI 翻譯結果也請務必人工確認。
