<!--
最後更新：2026-12-21 10:15（台北時間）
誰幫忙的：Meta Muse（Muse Spark；Apify API、GitHub 連接器、npm）
修改摘要：記錄 2026-12-21 每週查核無新文與 M-1 2026 決賽成績更新。
-->

# 藝人資料補齊總名冊

## 2026-12-21｜每週查核與 M-1 2026 決賽成績

《每週漫才》查核（起點 2026-12-12）只回傳已知しんみ貼文（ID 122175713210713591，全文 SHA-256 與存檔一致），無新文、無修訂；273 藝人頁、已知待補 0 組不變。M-1グランプリ2026 決賽（2026-12-20）成績已寫入既有 9 組決賽組合頁：豪快キャプテン冠軍、真空ジェシカ亞軍、アインシュタイン第4、ヤーレンズ第5、ミキ第6、空前メテオ第7、ダンビラムーチョ第8、ジョックロック第9、しんみ第10。敗者復活晉級並獲第3名的ちゃんぴおんず尚無藝人頁與詞庫條目，列為後續待補（不計入原來源名單待補數）。




> 這份名冊是藝人頁補充工作的唯一總追蹤表。每次新增或加強資料後，請同步更新本文件的狀態、統計與「更新紀錄」；舊紀錄只追加、不覆蓋。

最後盤點：2026-12-02  ｜  詞庫快照：2026-12-02

## 目前進度

2026-10-18追加正式詞庫核對：最新六組及12位成員早已同步；歷史缺口為60個單位加1筆組合名稱欄位，另補相關別名、歷史成員與5筆節目／頻道詞。新檢查工具逐項檢查名稱與成員，不以總筆數代替覆蓋率；保留雲端人工譯名差異。詳細紀錄見`ARTIST_BACKLOG.md`的2026-10-18項目，正式發布後再驗證讀取端。

| 盤點範圍 | 名單數 | 已有藝人頁 | 尚無藝人頁 |
|---|---:|---:|---:|
| 本機共用詞庫／網站快照 | 273 | 273 | 0 |
| 簡報《日本漫才組合整理 by AI》 | 133 | 133 | 0 |
| 去重後的來源總名單（含新FB合輯提及） | 273 | 273 | 0 |

- 目前有 **273 個藝人頁**，其中 76 頁附《每週漫才》原文（70 篇專篇、6 組合輯段落），196 頁使用詳細介紹，over-spec 為基本資料頁。
- 原先 37 篇詳細介紹已完成本輪補強：先前 10 位、本輪 27 位。原待加強清單剩餘 0 位，後續仍可依新作品與訪談持續維護。
- 去重方式：同一藝人以日文名稱、詞庫別名及改名前後名稱合併；簡報中有、詞庫中沒有的項目另外列入。簡報共 133 頁，其中 20 項不在詞庫，所以去重後來源總名單為 265 項。

## 已建立藝人頁（原有 221 位）

### 2026-10-14｜新FB資料整合

**最新修訂：**使用者已明示向《每週漫才》取得全文刊載授權，改用`weekly-authorized-2026-10-14.json`。蛙亭與七曲呈現完整專篇，合輯六組保留各組完整原文段落、連回整篇；不改寫原文誤字或作者語氣，官方校正僅放上方基本資料。這八頁不再顯示本站詳細介紹或人物專訪作品條目，先前摘要與研究資料只留作歷史備份，不供公開版載入。舊64篇仍保留；總名單與待補1組不變。

Apify查核涵蓋2026-09-19起的貼文，找到3篇新文章（9/27蛙亭、10/4一回戰合輯、10/11七曲），以及9/20既有貼文作為邊界。這是本次抓取範圍的結果，不宣稱涵蓋非公開或未被平台提供的貼文。

| 藝人 | 日文名稱 | 網站 ID | 本次狀態 |
|---|---|---|---|
| 回憶財閥 | おもいで財閥 | `omoide-zaibatsu` | 新增頁、官方合照與詞庫；校正原文日文誤字 |
| 路邊音樂會 | みちばたコンサート | `michibata-concert` | 新增頁、官方合照與詞庫；現行成員藝名らむ太郎 |
| 女 | 女 | `onna` | 新增頁、雙人照與詞庫；結成日核對為2026-05-07 |
| 吻仔魚的攻擊！ | しらすのこうげき！ | `shirasu-no-kougeki` | 新增頁、官方合照、本人專訪與詞庫 |
| Miracle ST計畫 | ミラクルST計画 | `miracle-st-keikaku` | 新增頁、雙人照、自主持音訊節目與詞庫；本名字形衝突採藝名 |
| Werner | ヴェルナー | `werner` | 新增頁、雙人照、官方頻道與新所屬資料 |
| Nanamagari／七曲 | ななまがり | `nanamagari` | 既有頁新增10/11摘要及七曲搜尋別名；保留原介紹 |
| 蛙亭 | 蛙亭 | `kaerutei` | 既有頁新增9/27摘要；保留原介紹 |
| over-spec | おーばーすぺっく | 已建立 | M-1 官方成員資料與舞台合照 |

資料：`weekly-update-2026-10-14.json`；原始抓取保存在網站repo外的`manzaiweek-archive/apify-check-2026-10-14.json`，不隨網站公開完整貼文。合輯各組只整理相關段落摘要並連回同一篇原文；舊64篇存檔不修改。新組合基本資料查核日期為10/14，不把全站舊資料標成重新查核。**這批剩餘1組：over-spec。**

正式雲端詞庫本次更新前為205筆，與本機既有265筆的落差屬先前待同步項目。本次只新增六組，不覆蓋正式既有資料；正式清單與網站快照的完整對齊需另行比較，不應宣稱兩者已全部同步。

以下只表示網站已有個人／組合頁，不代表每篇都已達到同樣的詳細程度。

| 網站／詞庫譯名或別名 | 日文名稱 | 網站 ID |
|---|---|---|
| 拓郎／拓朗／Takuro | たくろう | `takuro` |
| DonDecollete | ドンデコルテ | `don-decollete` |
| Evers | エバース | `evers` |
| 真空潔西卡／真空Jessica／Shinku Jessica | 真空ジェシカ | `shinku-jessica` |
| Yarens／Yarlens | ヤーレンズ | `yarens` |
| 豪快Captain／豪快隊長／Gokai Captain | 豪快キャプテン | `gokai-captain` |
| Kaname Stone／要石 | カナメストーン | `kaname-stone` |
| Yoneda 2000／米田2000 | ヨネダ2000 | `yoneda-2000` |
| 媽媽塔／Mamatart／Mama Tart | ママタルト | `mama-tart` |
| Maison | めぞん | `maison` |
| 令和浪漫／令和羅曼／Reiwa Roman | 令和ロマン | `reiwa-roman` |
| Batterys／Batteries | バッテリィズ | `batterys` |
| Jock Rock | ジョックロック | `jock-rock` |
| 大拓／Daitaku | ダイタク | `daitaku` |
| Mayurika | マユリカ | `mayurika` |
| Tom Brown／トムブラウン | トム・ブラウン | `tom-brown` |
| Long Coat Daddy | ロングコートダディ | `long-coat-daddy` |
| Sayaka／SAYA香 | さや香 | `sayaka` |
| New York | ニューヨーク | `new-york` |
| Oswald／奧斯華爾德 | オズワルド | `oswald` |
| Miki | ミキ | `miki` |
| 牆壁海報／Cave Poster | カベポスター | `cave-poster` |
| 男性鞦韆／Male Branco | 男性ブランコ | `male-branco` |
| Danbira Mucho | ダンビラムーチョ | `danbira-mucho` |
| 水母／Kurage | くらげ | `kurage` |
| 髷髻拉麵／インディアンス／Indians | ちょんまげラーメン | `chonmage-ramen` |
| 芥末蓮藕／Karashi Renkon | からし蓮根 | `karashi-renkon` |
| Universe | ゆにばーす | `universe` |
| Q | キュウ | `q` |
| 日本社長／Nippon no Shacho | ニッポンの社長 | `nippon-no-shacho` |
| 笨蛋節奏／Bakarhythm／升野英知 | バカリズム | `bakarhythm` |
| 金屬球棒／Kinzoku Bat | 金属バット | `kinzoku-bat` |
| Fusoya／福索亞 | フースーヤ | `fusoya` |
| Korokoro Chikichiki Peppers／コロチキ | コロコロチキチキペッパーズ | `korochiki` |
| 空前Meteor／Kumae Meteor | 空前メテオ | `kumae-meteor` |
| Zero Karan／Zerokaran | ゼロカラン | `zero-karan` |
| 瀧音／Takion | 滝音 | `takion` |
| 豆鐵砲／Mamedeppou | 豆鉄砲 | `mamedeppou` |
| Sentinel | センチネル | `sentinel` |
| 大王／Daio | 大王 | `daio` |
| Totto | トット | `totto` |
| 例如炎／Tatoeba Honoo | 例えば炎 | `tatoeba-honoo` |
| 生薑貓／Ginger Cat | 生姜猫 | `ginger-cat` |
| 草莓／Ichigo | イチゴ | `ichigo` |
| LALANDE | ラランド | `lalande` |
| 東京布袋尊／Tokyo Hoteison | 東京ホテイソン | `tokyo-hoteison` |
| Member／メンバー | メンバー | `member` |
| 黑帶／Kuroobi | 黒帯 | `kuroobi` |
| 今夜星星也很美／Konya mo Hoshi ga Kirei | 今夜も星が綺麗 | `konya-mo-hoshi-ga-kirei` |
| 那由他／Nayuta | ナユタ | `nayuta` |
| 天才鋼琴家／Tensai Pianist | 天才ピアニスト | `tensai-pianist` |
| Rainbow／雷恩波 | レインボー | `rainbow` |
| 貓咪鈴鐺／貓與鈴／Nekonisuzu | ネコニスズ | `nekonisu` |
| LaParfait／拉帕菲特 | ラパルフェ | `laparfait` |
| Dennis／丹尼斯 | デニス | `dennis` |
| 獅子頭／Shishigashira | シシガシラ | `shishigashira` |
| 羊礻入／Hitsujineiri | ひつじねいり | `hitsujineiri` |
| 末廣子／Suehirogarizu | すゑひろがりず | `suehirogarizu` |
| 家族炒飯／Kazoku Chahan | 家族チャーハン | `kazoku-chahan` |
| 金魚番長／Kingyo Bancho | 金魚番長 | `kingyo-bancho` |
| 十九人／Nineteen | 十九人 | `nineteen` |
| 同步性／Synchronicity | シンクロニシティ | `synchronicity` |
| 精力麵包／Stamina Pan | スタミナパン | `stamina-pan` |
| 枸橘／Karatachi | カラタチ | `karatachi` |
| Nightingale Dance／夜鶯舞步 | ナイチンゲールダンス | `nightingale-dance` |
| 中川家／Nakagawa-ke | 中川家 | `nakagawa-family` |
| 增田岡田／Masuda Okada | ますだおかだ | `masuda-okada` |
| 足球時間／Football Hour | フットボールアワー | `football-hour` |
| 黑色美乃滋／Black Mayonnaise | ブラックマヨネーズ | `black-mayonnaise` |
| Tutorial／德井福田 | チュートリアル | `tutorial` |
| 三明治人／Sandwichman | サンドウィッチマン | `sandwichman` |
| NON STYLE／NONSTYLE／ノンスタイル | NON STYLE | `non-style` |
| 笑飯／Warai Meshi | 笑い飯 | `warai-meshi` |
| 潮流天使／Trendy Angel | トレンディエンジェル | `trendy-angel` |
| 牛奶男孩／Milk Boy | ミルクボーイ | `milk-boy` |
| 錦鯉／Nishikigoi／錦鯉漫才 | 錦鯉 | `nishikigoi` |
| 麒麟／Kirin／麒麟漫才 | 麒麟 | `kirin` |
| 騎士／Knights／ナイツ漫才 | ナイツ | `knights` |
| Total Tenbos／トータルテンボス | トータルテンボス | `total-tenbosh` |
| 超級馬拉度納／Super Maradona | スーパーマラドーナ | `super-maradona` |
| Akina／秋名 | アキナ | `akina` |
| PUNK BOO BOO／Punk Boo Boo／パンブー | パンクブーブー | `punk-boo-boo` |
| 銀舍利／Gin Shari | 銀シャリ | `gin-shari` |
| Toro Salmon／托羅鮭魚 | とろサーモン | `toro-salmon` |
| 霜降明星／Shimofuri Myojo | 霜降り明星 | `shimofuri-myojo` |
| Westland／ウエストランド井口 | ウエストランド | `westland` |
| 魔法可愛／Magical Lovely／マヂラブ | マヂカルラブリー | `magical-lovely` |
| Untouchable／不可接觸 | アンタッチャブル | `untouchable` |
| 千鳥／Chidori | 千鳥 | `chidori` |
| 奧黛麗／Audrey／オードリー漫才 | オードリー | `audrey` |
| U字工事／Uji Koji／U字工事漫才 | U字工事 | `uji-koji` |
| 東京炸藥／Tokyo Dynamite | 東京ダイナマイト | `tokyo-dynamite` |
| 南海甜心／Nankai Candies | 南海キャンディーズ | `nankai-candies` |
| 針千本／Harisenbon | ハリセンボン | `harisenbon` |
| 毒藥女孩樂團／PGB | POISON GIRL BAND | `poison-girl-band` |
| 雙槍／2丁拳銃 | ２丁拳銃 | `2cho-kenju` |
| Speed Wagon／スピワ | スピードワゴン | `speed-wagon` |
| 美洲螯蝦／Amezari | アメリカザリガニ | `america-zarigani` |
| 小木矢作／Ogiyahagi | おぎやはぎ | `ogiyahagi` |
| Dainoji／大之字 | ダイノジ | `dainoji` |
| Tetsu & Tomo／Tetsu and Tomo／哲＆智／なんでだろう | テツandトモ | `tetsu-and-tomo` |
| 3點女主角 | 3時のヒロイン | `3ji-no-heroine` |
| Alco & Peace | アルコ&ピース | `alco-and-peace` |
| Ungirls | アンガールズ | `ungirls` |
| Unjash | アンジャッシュ | `unjash` |
| Elf | エルフ | `elf` |
| Kakaroni | カカロニ | `kakaroni` |
| 鎌鼬／Kamaitachi | かまいたち | `kamaitachi` |
| 雷／Kaminari | カミナリ | `kaminari` |
| 岸高野／Kishitakano | きしたかの | `kishitakano` |
| Kyaeen | キャイ〜ン | `kyaeen` |
| 金剛／King Kong | キングコング | `kingkong` |
| 奶油濃湯／Cream Stew | くりぃむしちゅー | `cream-stew` |
| The Mommy | ザ・マミィ | `the-mommy` |
| Savanna | サバンナ | `savanna` |
| SUMMERS | さまぁ〜ず | `summers` |
| 再見吧青春之光 | さらば青春の光 | `saraba-seishun-no-hikari` |
| 喜送奴／Sissonne | シソンヌ | `sissonne` |
| JARUJARU | ジャルジャル | `jarujaru` |
| Jungle Pocket | ジャングルポケット | `jungle-pocket` |
| 橘皮Spa／Cellulite Spa | セルライトスパ | `cellulite-spa` |
| 130R | 130R | `130r` |
| 第九街Retro | 9番街レトロ | `9ban-gai-retro` |
| cacao | cacao | `cacao` |
| CITY | CITY | `city` |
| EXIT | EXIT | `exit` |
| TC Klaxon | TCクラクション | `tc-klaxon` |
| 愛因斯坦／Einstein | アインシュタイン | `einstein` |
| Impulse | インパルス | `impulse` |
| Impossible | インポッシブル | `impossible` |
| Oideyasukoga | おいでやすこが | `oideyasukoga` |
| 小菜俱樂部 | おかずクラブ | `okazu-club` |
| 小田植田 | オダウエダ | `oda-ueda` |
| 送別藝人晉一 | お見送り芸人しんいち | `omiokuri-geinin-shinichi` |
| 康乃馨 | カーネーション | `carnation` |
| 加賀屋 | かが屋 | `kagaya` |
| 學天則 | ガクテンソク | `gakutensoku` |
| 私奔 | かけおち | `kakeochi` |
| 海鷗Mental | かもめんたる | `kamomental` |
| 狐狸 | きつね | `kitsune` |
| 行部 | ぎょうぶ | `gyobu` |
| 桑波田小原 | クワバタオハラ | `kuwabata-ohara` |
| Kevins | ケビンス | `kevins` |
| 小林劍道 | ケンドーコバヤシ | `kendo-kobayashi` |
| Kōtei | コウテイ | `kotei` |
| Cocorico | ココリコ | `cocorico` |
| 小竹正義感 | こたけ正義感 | `kotake-seigikan` |
| Cotton | コットン | `cotton` |
| The Touch | ザ・たっち | `the-tacchi` |
| The Punch | ザ・パンチ | `the-punch` |
| Zabungle | ザブングル | `zabungle` |
| Sarugorilla | サルゴリラ | `sarugorilla` |
| Sandal | さんだる | `sandal` |
| Gerardon | ジェラードン | `gerardon` |
| Zigzag Ziggy | ジグザグジギー | `zigzag-ziggy` |
| Shizuru | しずる | `shizuru` |
| ShimoRyu | シモリュウ | `shimoryu` |
| Shampoo Hat | シャンプーハット | `shampoo-hat` |
| School Zone | スクールゾーン | `school-zone` |
| 苗條俱樂部 | スリムクラブ | `slim-club` |
| Zun | ずん | `zun` |
| Soitsu Doitsu | そいつどいつ | `soitsu-doitsu` |
| Diane | ダイアン | `diane` |
| Time Machine 3號 | タイムマシーン3号 | `time-machine-3` |
| Daw90000 | ダウ90000 | `dow90000` |
| Downtown | ダウンタウン | `downtown` |
| 小崇小敏 | タカアンドトシ | `taka-and-toshi` |
| 鴕鳥俱樂部 | ダチョウ倶楽部 | `dachou-club` |
| Double東 | ダブルヒガシ | `double-higashi` |
| Tamons | タモンズ | `tamons` |
| Chance大城 | チャンス大城 | `chance-ooshiro` |
| 巧克力星球 | チョコレートプラネット | `chocolate-planet` |
| Two Tribe | ツートライブ | `two-tribe` |
| 總之很開朗的安村 | とにかく明るい安村 | `tonikaku-yasumura` |
| Tommy's | トミーズ | `tommies` |
| Drunk Dragon | ドランクドラゴン | `drunk-dragon` |
| Tontsukatan | トンツカタン | `tontsukatan` |
| Do櫻 | ド桜 | `dozakura` |
| Ninety-nine | ナインティナイン | `ninety-nine` |
| 中山筋肉君 | なかやまきんに君 | `nakayama-kinnikun` |
| Nanamagari | ななまがり | `nanamagari` |
| Nicche | ニッチェ | `nicche` |
| 海王星／Neptune | ネプチューン | `neptune` |
| Nelsons | ネルソンズ | `nelsons` |
| Party醬 | ぱーてぃーちゃん | `party-chan` |
| Parpar | パーパー | `parpar` |
| High Heel | ハイヒール | `high-heel` |
| 花子／Hanako | ハナコ | `hanako` |
| 香蕉人／Bananaman | バナナマン | `bananaman` |
| 原市／Haraichi | ハライチ | `haraichi` |
| 好萊塢雜魚師匠 | ハリウッドザコシショウ | `hollywood-zakoshisho` |
| 春菜愛 | はるな愛 | `haruna-ai` |
| ParoParo | ぱろぱろ | `paroparo` |
| Panther | パンサー | `panther` |
| Pumpkin Potato Fry | パンプキンポテトフライ | `pumpkin-potato-fry` |
| Peace | ピース | `peace` |
| Hiccorohee | ヒコロヒー | `hikorohee` |
| 餅乾兄弟／Biscuit Brothers | ビスケットブラザーズ | `biscuit-brothers` |
| Pyuto | ピュート | `pyuto` |
| 兵六 | ひょうろく | `hyouroku` |
| Fall in Love | フォーリンラブ | `fall-in-love` |
| FukuraP | ふくらP | `fukura-p` |
| Pekopa | ぺこぱ | `pekopa` |
| Henderson | ヘンダーソン | `henderson` |
| Borujuku | ぼる塾 | `borujuku` |
| 松本克拉布 | マツモトクラブ | `matsumoto-club` |
| 馬賽 | マルセイユ | `marseille` |
| Mikabo | ミカボ | `mikabo` |
| 南川 | みなみかわ | `minamikawa` |
| 楓葉超合金 | メイプル超合金 | `maple-chogokin` |
| 已是中學生 | もう中学生 | `mou-chugakusei` |
| 鼴鼠騎士 | モグライダー | `mogurider` |
| Momo | もも | `momo` |
| Monster Engine | モンスターエンジン | `monster-engine` |
| Yasuko | やす子 | `yasuko` |
| Young | ヤング | `young` |
| Ya團 | や団 | `yadan` |
| Yuchami | ゆうちゃみ | `yuchami` |
| Yoiko | よゐこ | `yoiko` |
| Rice | ライス | `rice` |
| License | ライセンス | `license` |

## 最後一批已建立藝人頁（44）

以下是原先尚缺的最後 44 位，現已全部建立藝人頁、補入詞庫對照與照片來源；此表保留原始來源標記，方便回查名單。

| 日文名稱／別名 | 詞庫譯名或簡報名稱 | 原始來源 | 網站 ID |
|---|---|---|---|
| ラバーガール | Rubber Girl | 共用詞庫 | `rubber-girl` |
| ランジャタイ | 蘭奢待 | 共用詞庫＋簡報（第 91 頁） | `ranjyatai` |
| リニア | Linear | 共用詞庫 | `linear` |
| リンダカラー∞ | Linda Color∞ | 共用詞庫 | `linda-color-infinity` |
| ルシファー吉岡 | Lucifer吉岡 | 共用詞庫 | `lucifer-yoshioka` |
| ロザン | Rozan | 簡報（第 66 頁） | `rozan` |
| ロッチ | Lotch | 簡報（第 118 頁） | `lotch` |
| ロバート | Robert | 簡報（第 102 頁） | `robert` |
| ワタリ119 | Watari 119 | 共用詞庫 | `watari-119` |
| 安田大サーカス | 安田大馬戲團 | 共用詞庫 | `yasuda-dai-circus` |
| 囲碁将棋 | 圍棋將棋 | 共用詞庫＋簡報（第 98 頁） | `igo-shogi` |
| 雨上がり決死隊 | 雨後敢死隊 | 簡報（第 64 頁） | `ameagari-kesshitai` |
| 横山やすし／西川きよし | 橫山泰史／西川清 | 共用詞庫 | `yasukiyo` |
| 蛙亭 | 蛙亭 | 共用詞庫＋簡報（第 114 頁） | `kaerutei` |
| 丸亀じゃんご | 丸龜Django | 共用詞庫 | `marugame-jango` |
| 鬼越トマホーク | 鬼越戰斧 | 共用詞庫 | `onigoe-tomahawk` |
| 金の国 | 金之國 | 共用詞庫 | `kin-no-kuni` |
| 空気階段 | 空氣階梯 | 共用詞庫＋簡報（第 122 頁） | `kuuki-kaidan` |
| 劇団ひとり | 劇團一人 | 共用詞庫 | `gekidan-hitori` |
| 月亭方正 | 月亭方正 | 共用詞庫 | `tsukitei-hosei` |
| 見取り図 | 示意圖 | 共用詞庫＋簡報（第 32 頁） | `mitorizu` |
| 元祖いちごちゃん | 元祖草莓醬 | 共用詞庫 | `ganso-ichigo-chan` |
| 紅しょうが | 紅生姜 | 共用詞庫 | `benishoga` |
| 今井らいぱち | 今井Raipachi | 共用詞庫 | `imai-raipachi` |
| 紺野ぶるま | 紺野Buruma | 共用詞庫 | `konno-buruma` |
| 三四郎 | Sanshiro | 簡報（第 111 頁） | `sanshiro` |
| 三日月マンハッタン | 三日月曼哈頓 | 共用詞庫 | `mikazuki-manhattan` |
| 三遊間 | 三遊間 | 共用詞庫 | `sanyuukan` |
| 次長課長 | 次長課長 | 簡報（第 67 頁） | `jicho-kacho` |
| 春とヒコーキ | 春與飛機 | 共用詞庫＋簡報（第 126 頁） | `haru-to-hikoki` |
| 森三中 | 森三中 | 共用詞庫＋簡報（第 119 頁） | `morisanchu` |
| 千原兄弟 | 千原兄弟 | 共用詞庫 | `chihara-bros` |
| 浅草キッド | 淺草小子 | 共用詞庫 | `asakusa-kid` |
| 素敵じゃないか | 這不是很棒嗎 | 共用詞庫 | `suteki-janai-ka` |
| 相席スタート | 相席Start | 共用詞庫＋簡報（第 120 頁） | `aiseki-start` |
| 天竺鼠 | Tenjikunezumi | 簡報（第 104 頁） | `tenjikunezumi` |
| 博多華丸・大吉 | 博多華丸・大吉 | 簡報（第 68 頁） | `hakata-hanamaru-daikichi` |
| 白桃ピーチよぴぴ／思わず触れたくなるよぴぴ | 白桃Peach Yopipi／現行藝名 | 共用詞庫 | `hakuto-peach-yopipi` |
| 爆笑問題 | 爆笑問題 | 簡報（第 62 頁） | `bakusho-mondai` |
| 品川庄司 | Shinagawa Shoji | 簡報（第 57 頁） | `shinagawa-shoji` |
| 平成ノブシコブシ | 平成野武士拳 | 共用詞庫＋簡報（第 110 頁） | `heisei-nobushi-kobushi` |
| 明石家さんま | 明石家秋刀魚 | 共用詞庫 | `akashiya-sanma` |
| 野性爆弾 | 野性爆彈 | 共用詞庫 | `yasei-bakudan` |
| 和牛 | 和牛 | 共用詞庫＋簡報（第 29 頁） | `wagyu` |

## 本輪完成詳細介紹補強（27；剩餘 0）

2026-10-02 完成下列 27 位的增補，保留既有定位與風格，加入具體節目機制、個人作品、訪談及歷史／已結束節目標示。增補紀錄見 detail-enrichment-2026-10-02.json。

笨蛋節奏、中川家、增田岡田、足球時間、黑色美乃滋、Tutorial、三明治人、PUNK BOO BOO、銀舍利、Toro Salmon、霜降明星、Westland、魔法可愛、Untouchable、千鳥、奧黛麗、U字工事、東京炸藥、南海甜心、針千本、毒藥女孩樂團、雙槍、Speed Wagon、美洲螯蝦、小木矢作、Dainoji、Tetsu & Tomo。

### 最近一批已加強（10）

笑飯、NON STYLE、Total Tenbos、潮流天使、錦鯉、Knights、Akina、麒麟、牛奶男孩、超級馬拉度納。

## 維護方式

1. 新增藝人頁後，將藝人由「尚未建立藝人頁」移至「已建立藝人頁」，填入網站 ID、日文名稱與詞庫譯名／別名。
2. 每批更新後重新核對詞庫、簡報與網站頁面，更新總數、兩份來源的覆蓋數，以及去重後待補名單。
3. 新發現需要加強的頁面另建待辦，記錄缺少的內容；每次更新剩餘數量、姓名、來源及日期。
4. 來源名稱或日文藝名有改名／別名時，先確認是否同一藝人，再合併到既有列，避免重複建頁。
5. 研究與寫作規範見 [ARTIST_ENRICHMENT_WORKFLOW.md](ARTIST_ENRICHMENT_WORKFLOW.md)；只追蹤詳細介紹深度的舊清單見 [ARTIST_BACKLOG.md](ARTIST_BACKLOG.md)。

## 更新紀錄

- 2026-12-02 新增 over-spec 基本資料頁，既有待補藝人剩 0 組。

- 2026-11-23 補入や団、ジェラードン兩篇已授權專篇。沿用已核對的既有藝人頁、官方合照與詞庫條目。

- **2026-10-14｜資深代表深度增補 8 頁：**DOWNTOWN（含松本人志與濱田雅功）、明石家秋刀魚、Ninety-nine、奶油濃湯、SUMMERS、海王星、香蕉人、橫山泰史・西川清。DOWNTOWN 約 900 字重點版，其他 7 頁約 1,000–1,600 字，加入具體影響、表演分析、日文訪談與節目內容；區分現行、歷史與復活版本。增補有效資料源為 `senior-enrichment-2026-10-14.json`，查核日期 2026-10-14；本次選定清單剩餘 0，其他短篇仍可逐批深化。265 頁、64 篇每週漫才原文不變。

- **2026-10-02｜補強既有 27 位：**完成上列名單的節目內容、個人作品與創作訪談增補，原待加強清單剩餘 0。網站維持 265 頁，64 篇每週漫才原文保留；詳細介紹共 201 篇。另擴充 M-1、R-1、IPPON、月曜夜未央的資源入口與分類。

- **2026-10-02｜完成最後 44 位來源名單：**建立ラバーガール至和牛等 44 位的藝人頁，完成共用詞庫與簡報總名單對照；網站共 265 頁，詞庫未建 0、簡報未建 0、去重後未建 0。64 位保留《每週漫才》原文，詳細介紹共 201 篇。照片逐張核對人數、成員與左右位置，並修正雨上がり決死隊、春とヒコーキ、浅草キッド、千原兄弟的照片標示；補入思わず触れたくなるよぴぴ改名前後搜尋對照。首頁以「顯示更多」連續追加卡片，不使用分頁。
- **2026-10-02｜新增藝人頁第 6 批（20 位）：**ふくらP、ぺこぱ、ヘンダーソン、ぼる塾、マツモトクラブ、マルセイユ、ミカボ、みなみかわ、メイプル超合金、もう中学生、モグライダー、もも、モンスターエンジン、やす子、ヤング、や団、ゆうちゃみ、よゐこ、ライス、ライセンス。網站頁數 221；共用詞庫待建 34；簡報待建 17；去重後待建 44。64 篇《每週漫才》原文保留，詳細介紹增至 157 篇。以日文官方資料、專訪與比賽頁核對定位、風格、代表節目和成員照片位置；逐張檢查照片的人數與成員，並校正やす子《THE W》為 2023 年決賽。將簡報中原本只有簡報記錄的ぼる塾、もも、モンスターエンジン、よゐこ補入共用詞庫；核對並更正モグライダー官方 YouTube 頻道直連。
- **2026-10-01｜新增藝人頁第 5 批（20 位）：**ニッチェ、ネプチューン、ネルソンズ、ぱーてぃーちゃん、パーパー、ハイヒール、ハナコ、バナナマン、ハライチ、ハリウッドザコシショウ、はるな愛、ぱろぱろ、パンサー、パンプキンポテトフライ、ピース、ヒコロヒー、ビスケットブラザーズ、ピュート、ひょうろく、フォーリンラブ。網站頁數 201；共用詞庫待建 50；簡報待建 24；去重後待建 64。64 篇《每週漫才》原文保留，詳細介紹增至 137 篇。補入 Peace 詞庫對照；以日文官方藝人頁與專訪核對資料，校正照片成員數／左右位置、藝名／出身、節目翻譯與已結束節目的狀態。
- **2026-09-30｜新增藝人頁第 4 批（20 位）：**そいつどいつ、ダイアン、タイムマシーン3号、ダウ90000、ダウンタウン、タカアンドトシ、ダチョウ倶楽部、ダブルヒガシ、タモンズ、チャンス大城、チョコレートプラネット、ツートライブ、とにかく明るい安村、トミーズ、ドランクドラゴン、トンツカタン、ド桜、ナインティナイン、なかやまきんに君、ななまがり。網站頁數 181；共用詞庫待建 69；簡報待建 29；去重後待建 84。64 篇《每週漫才》原文保留，詳細介紹增至 117 篇。以日文官方資料與專訪補上日本搞笑界定位、作品風格、節目內容和引用來源；逐張核對 20 張照片的人數與成員位置，並修正ダウ90000八人照的列位及トミーズ主圖，確認為健左、雅右的雙人照片。三人組另標記經典／已解散狀態，ダウ90000新增喜劇團體分類。
- **2026-09-30｜新增藝人頁第 3 批（20 位）：**クワバタオハラ、ケビンス、ケンドーコバヤシ、コウテイ、ココリコ、こたけ正義感、コットン、ザ・たっち、ザ・パンチ、ザブングル、サルゴリラ、さんだる、ジェラードン、ジグザグジギー、しずる、シモリュウ、シャンプーハット、スクールゾーン、スリムクラブ、ずん。網站頁數 161；共用詞庫待建 86；簡報待建 37；去重後待建 104。64 篇《每週漫才》原文保留，詳細介紹增至 97 篇。先逐張確認 20 張照片皆對應正確藝人與成員數，再加入日文來源、產業定位、風格、代表節目／作品與成員照片左右資訊；同時將簡報中的コウテイ、ザブングル、ずん補入共用詞庫與翻譯工具詞庫。
- **2026-09-29｜新增藝人頁第 2 批（20 位）：**130R、9番街レトロ、cacao、CITY、EXIT、TCクラクション、アインシュタイン、インパルス、インポッシブル、おいでやすこが、おかずクラブ、オダウエダ、お見送り芸人しんいち、カーネーション、かが屋、ガクテンソク、かけおち、かもめんたる、きつね、ぎょうぶ。網站頁數 141；詞庫待建 103；簡報待建 40；去重後待建 124。64 篇《每週漫才》原文保留；詳細介紹增至 77 篇。照片已逐張核對人數與畫面左右，補入日本語來源、代表經歷／作品及節目內容。
- **2026-09-29｜新增藝人頁第 1 批（20 位）：**3時のヒロイン、アルコ&ピース、アンガールズ、アンジャッシュ、エルフ、カカロニ、かまいたち、カミナリ、きしたかの、キャイ〜ン、キングコング、くりぃむしちゅー、ザ・マミィ、サバンナ、さまぁ〜ず、さらば青春の光、シソンヌ、ジャルジャル、ジャングルポケット、セルライトスパ。網站頁數 121；詞庫待建 121；簡報待建 42；去重後待建 144。每頁已加入日文來源的定位、風格與代表節目／作品，並核對組合照成員。
- **2026-09-29｜建立總名冊並完成來源盤點：**網站 101 頁；共用詞庫尚有 141 筆未建頁；簡報尚有 62 組未建頁；去重後共 164 位／組待建頁。詳細介紹另有 27 頁待加強。
- **2026-09-28｜詳細介紹加強：**完成笑飯、NON STYLE、Total Tenbos、潮流天使、錦鯉、Knights、Akina、麒麟、牛奶男孩、超級馬拉度納 10 位。

## 盤點依據

- 網站藝人資料：`owarai-grillmaster/web/content/profiles.json`（合併 `profiles` 與 `profilesSupplement`）。
- 共用詞庫快照：`owarai-grillmaster/web/public/glossary-snapshot.json`。
- 簡報來源：[日本漫才組合整理 by AI.pptx](../../../日本漫才組合整理%20by%20AI.pptx)（共 133 頁）。

## 2026-12-15 更新

新增 Shinmi，更新愛因斯坦，兩篇每週漫才原文逐字刊載。網站273頁、76頁每週漫才原文、196頁詳細介紹與1頁基本資料。已知來源名單待補0組。新增詞庫藝人1組、2位成員，既有森本條目補現行藝名。此修改紀錄適用 profiles.json、weekly-authorized-2026-10-14.json、public-allowlist.json、public-data.json 及本機產物。
