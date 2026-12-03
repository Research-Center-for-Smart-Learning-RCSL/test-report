# Coders' Testing Report 分析報告

分析日期:2026-12-03

本報告整理測試文件「Coders' testing report」(最後更新 2026/11/30 22:05)所列的問題,並對照 Kebbi 聊天平台後端與 agent.rcsl.online 前端、實體機器人 Android 應用程式(DigitalRobot、DigitalTablet)、正式環境後端日誌,以及 school 平台(school.rcsl.online)後端的唯讀檢查結果。每個問題都依固定欄位撰寫:問題描述、影響(含修或不修的建議)、預期行為、建議修法、待確認項目。閱讀本報告不需要再開原文件,原文逐字收在附錄 A,截圖原圖放在 images/2026-12-03-coders-testing-report-analysis 資料夾並嵌入各問題,內容也以文字轉錄在問題描述中。

本報告以三個名詞標示問題影響的對象,並在每個問題的開頭以「受影響對象」欄位逐項註明。「agent.rcsl.online」指 Kebbi 聊天網站,包含其後端(Kebbi 聊天後端)與前端。「實體機器人」指 Kebbi 機器人與平板上的 Android 應用程式(DigitalRobot 與 DigitalTablet)。「school」指 school.rcsl.online 平台本身(其後端、資料庫與 school 自己的網頁介面)。本報告不單獨使用「agent.rcsl.online」一詞,凡提到網站一律標明是 agent.rcsl.online 還是 school。另外,代理人依來源分為兩類:「school 代理人」指代理人來源選 school 的代理人,模型與工具由 school 平台執行,agent.rcsl.online 與實體機器人只是呼叫它的客戶端,並不是在 school 裡執行;「Response API 代理人」由 Agent Studio 管理提示,由 agent.rcsl.online 後端或機器人直接呼叫 OpenAI 執行。同一個問題在這兩類代理人上的表現常不同,所以欄位中會一併註明。

## 1. 摘要

測試文件列出 18 項問題,另有 3 項是分析過程在日誌中發現、文件未提及但影響同一批使用者的問題,共 21 項。問題可歸為六個根本原因。

第一,school 平台的介面能力足夠,但機器人應用程式只用了其中一部分。school 的事件協定支援使用者訊息帶圖片與檔案、支援代理人發出內建與自訂工具呼叫並接受工具結果回傳;機器人 main(2026-12-01)送出時仍只帶文字(圖片與檔案以「The student sent an image: 網址」的文字代替),讀取時已開始轉換少數內建工具,並對等待中的工具一律回覆 done 以免工作階段被鎖住,但沒有真的執行上傳等動作;agent.rcsl.online 則完全沒有接上工具事件。圖片與檔案無法辨識、school 代理人不輸出標籤(平台設計,改用內建工具表達動作與流程),都出於這一點。

第二,school 工作階段一旦有未被回答的工具呼叫,後續訊息會被拒絕,使用者看到的是卡住或無回應。school 資料庫中自 11/25 起有 7 筆工具呼叫從未得到結果。

第三,school 上游錯誤(模型額度用盡、代理人指向不存在的模型、沙箱無法連線)在客戶端完全不可見,也沒有重試,使用者只看到沒有回應。

第四,機器人應用程式自己解析標籤,與 agent.rcsl.online 後端不共用:全形標籤在實體版不生效,中文檔名在上傳時被改成底線。

第五,多人共用同一台機器人時沒有「全員完成再一起前進」的同步機制,事件依各平板的工作階段分別投遞。

第六,兩個與測試文件無直接對應的後端問題:OpenAI 對提示內容的偶發誤判,以及某個 Agent 的儲存流程超過單回合工具呼叫上限。另外 school 的網頁介面有一個資料表缺失造成的 500 錯誤。

標示約定:「已確認」表示在原始碼或日誌中直接看到證據,「推論」表示與證據一致但未在設備上重現,「未分析」表示本次沒有可對照的資料。

## 2. 問題索引

| 編號 | 受影響對象 | 問題 | 判斷 | 建議 |
|---|---|---|---|---|
| S1 | agent.rcsl.online(截圖已證實)與實體機器人(程式碼已證實,部分已轉換)(school 代理人) | 來源選 school 時 TAG 效果完全無作用(改用內建工具,客戶端沒接) | 已確認 | 修(需先決定協定) |
| S2 | school(school 代理人,school 自己的介面) | upload_file 停在「Waiting for an answer」 | 已確認 | 修 |
| S3 | 實體機器人(school 代理人) | 無法辨識圖片、無法分析檔案內容 | 已確認 | 修 |
| S4 | 實體機器人 | 沒有回應、沒有重試(school 與 Response API 路徑都有) | 已確認 | 修 |
| S5 | 實體機器人(school 模式) | 一次沒 API、兩次沒配對到 agent | 錯誤來源已確認,觸發為推論 | 修 |
| K1 | 實體機器人(平板應用程式,代理人來源選 school 時) | 按房子返回後 Project 反黑,需清除資料 | 程式碼推論 | 修 |
| K2 | 實體機器人(平板應用程式) | 點平板左側圖片容易閃退 | 程式碼推論 | 修,高優先 |
| K3 | 實體機器人 | TAG 不 work | agent.rcsl.online 後端已排除,實體版待釐清 | 先比對 |
| K4 | 實體機器人 | tag 要能接受全形 | 已確認 | 修 |
| K5 | 實體機器人 | NEXT STEP 講完台詞後平板沒字 | 程式碼推論 | 修 |
| K6 | 實體機器人 | 中文檔案名稱無法顯示 | 已確認 | 修 |
| K7 | 實體機器人 | 要能顯示 Image Generation 的圖 | 已確認 | 修 |
| K8 | 實體機器人 | 圈選圖片、圖片上傳要能直接顯示 | 程式碼推論 | 修 |
| M1 | 實體機器人 | 同一個 agent 出現多則 conversation | 推論 | 修(測試者標星) |
| M2 | 實體機器人 | MQTT 沒同步,B 的結果只有 A 收到 | 推論 | 修,需設計(測試者標星) |
| M3 | 實體機器人 | 流程中穿插非流程的對話 | 未分析 | 先取證 |
| M4 | 實體機器人 | 大部分時間沒有 TTS | 未分析 | 先取證 |
| M5 | 實體機器人 | 後加入者看到先加入者的設定提示 | 推論 | 修 |
| X1 | agent.rcsl.online 的後端與前端 | OpenAI 偶發錯誤沒有重試,自動回合失敗會讓流程卡死 | 已確認 | 修(小) |
| X2 | agent.rcsl.online 後端 | 單回合工具呼叫超過 10 次上限 | 已確認 | 視情況修 |
| X3 | school 網頁介面 | school 網頁介面 /api/projects 回 500 | 已確認 | 修(確認是否為進行中的遷移) |

## 3. school 相容性問題

### S1 來源選 school 時,TAG 的效果(動作、表情、STT、NEXT STEP 等)完全沒有作用

**受影響對象。** agent.rcsl.online(代理人來源選 school 時)與實體機器人(代理人來源選 school 時)。school 平台本身不受影響。Response API 代理人不受影響。

**問題描述。** 測試者在 school 代理人(目前代理人為「全自然語言(RCSL水果)測試」)上輸入一段指令,要求用 Markdown 顯示一張圖片與一支影片,對學生說一段水果問答的台詞,並倒數 20 秒、做 hello 動作(完整指令見附錄 A)。截圖是 agent.rcsl.online 的執行頁面(標題 Universal AI Agent Platform,除錯模式為 TAG 與 CODE),顯示台詞與倒數數字,下方的 Tool trace 為 `rcsl:tool_use · play_robot_animation · completed · iteration 0`,輸入 `{"motion": "HELLO"}`,輸出 `(none)`;頁面左側有六個身體部位按鈕,右側有水果圖片格,底部顯示 MQTT 已連線。也就是說代理人確實呼叫了動作工具,但頁面只是把它列在除錯用的追蹤記錄裡,沒有任何效果。測試者的結論是 school 不支援 tag,代理人改用自然語言呼叫工具。

![S1 agent.rcsl.online 執行頁面:school 代理人以 rcsl:tool_use 呼叫 play_robot_animation](../images/2026-12-03-coders-testing-report-analysis/s1-web-tool-trace.png)

這個結論成立,且原因已查清楚,可分成四個事實。第一,school 代理人不輸出標籤是平台設計:school 資料庫自 11/25 起有 566 則代理人文字回覆,其中 0 則含舊式標籤;同期代理人的動作與流程控制全部改用內建工具呼叫,例如 play_robot_animation 423 次、set_voice_input 208 次、show_media 102 次、set_scan_input 101 次、next_step 88 次。第二,這些內建工具由 school 端執行並回傳 Done,不需要客戶端回答,但客戶端必須自己讀取這些工具呼叫,才能讓實體機器人或 agent.rcsl.online 的畫面做出對應效果。第三,實體機器人只做了一部分:DigitalRobot 的 main(2026-12-01 的「1129 ver」)已經在 `SchoolAgentClient` 讀取 `agent.tool_use` 與 `agent.custom_tool_use` 事件,並轉成標籤文字交給既有的標籤處理,但只轉換了一小部分。有對應的是:set_voice_input(轉成 [AUTO STT] 或 [STT OFF])、set_tts 的 speed 欄位、show_media(轉成 Markdown 圖片),以及名稱含 draw、canvas 或 touch 的工具(一律轉成 [INPUT TOUCH])。沒有對應的是:play_robot_animation、next_step、set_timeout、set_scan_input、set_text_bubble、close_media。這張清單解釋了實體機器人上「動作與表情沒有出現」、「NEXT STEP 與逾時不生效」。此外有兩個誤轉:school 的 set_voice_input 參數是 `mode`(auto 或 manual),機器人只把 off、closed、false、disabled 視為關閉,所以 manual 會被轉成 [AUTO STT](應為 [MANUAL STT]);set_robot_touch_input(機器人身體觸控)因名稱含 touch,被轉成螢幕圈選用的 [INPUT TOUCH],且不看 enabled 是 true 還是 false。

第四,agent.rcsl.online 也沒有處理:agent.rcsl.online 後端對 school 代理人只送出代理人識別碼,由 school 執行模型與工具,school 把內建工具呼叫以 `rcsl:tool_use` 項目回傳,agent.rcsl.online 後端的程式中沒有任何地方把這個項目轉成效果,agent.rcsl.online 後端的標籤處理只作用在回傳的文字上。上述截圖正好佐證:`rcsl:tool_use` 項目有到達 agent.rcsl.online(顯示在 Tool trace),但只被當作除錯資訊列出。

因此結論是:來源選 school 時,在 agent.rcsl.online 上標籤類的效果完全不會發生;在實體機器人上只有少數幾種(麥克風模式、語速、圖片顯示、螢幕圈選)有作用,動作、表情、NEXT STEP、逾時、掃描、文字顯示開關都沒有作用。school 自己的網頁介面有處理這些工具,所以在 school 平台上看起來正常,問題只在 agent.rcsl.online 與機器人這兩個客戶端沒有完整接上。此結論來自原始碼與資料庫統計,沒有在 agent.rcsl.online 或機器人上實際執行 school 代理人驗證。

**影響。** 依賴標籤的教材(動作、表情、麥克風模式、觸控與掃描輸入、TTS 與文字顯示開關、NEXT STEP、TIMEOUT、圖片與影片顯示)在 school 模式下,於 agent.rcsl.online 全部不會生效,於實體機器人大部分不會生效(前述幾種除外),且 manual 麥克風與機器人身體觸控還會被誤轉成別的標籤。不修則 school 代理人只能當作純文字對話,無法驅動機器人,也無法與既有 Response API 教材對等。判斷:修,而且應列為 school 相容的第一優先,因為 S3 與 K3 的一部分都建立在它之上。

**預期行為。** 不論代理人用標籤(Response API 路徑)或內建工具(school 路徑)表達,機器人與 agent.rcsl.online 呈現的效果一致:動作與表情播出、麥克風與輸入模式依設定切換、文字與語音開關生效、NEXT STEP 與逾時依設計運作。

**建議修法。** 兩個客戶端各自加一層「school 工具呼叫轉成既有效果」的對應,建議重用既有的標籤執行層,而不是另寫一套。對應關係如下(依 school 指令編輯器內建的舊式標籤對照表)。

| school 內建工具 | 等同的舊式標籤 |
|---|---|
| play_robot_animation(expression, motion) | 表情標籤與動作標籤,例如 EXCITED 加 HELLO |
| set_voice_input("auto" 或 "manual") | AUTO STT 與 MANUAL STT(STT OFF 在 school 同為 manual) |
| set_robot_touch_input(true, 部位清單) | INPUT SENSOR 加各部位 TOUCHED |
| set_screen_touch_input(true) | INPUT TOUCH |
| set_scan_input(true) | INPUT SCAN |
| set_tts(true 或 false) | TTS ON 與 TTS OFF |
| set_text_bubble(true 或 false) | DISPLAY ON 與 DISPLAY OFF |
| next_step() | NEXT STEP |
| set_timeout(秒數) | TIMEOUT 秒數 |
| show_media(網址或路徑)、close_media() | 圖片與影片顯示,KEEP_CONTENT OFF |

實體機器人端:轉換層已經存在(`SchoolAgentClient.directivesFor`),只需把對應表補齊(play_robot_animation、next_step、set_timeout、set_scan_input、set_text_bubble、close_media),並修正兩個誤轉(manual 應轉成 [MANUAL STT];set_robot_touch_input 應轉成 [INPUT SENSOR] 加各部位 TOUCHED,不是 [INPUT TOUCH])。與其用工具名稱子字串(touch、draw)猜測,建議改成依確切工具名稱的對應表,並對未知工具記錄警告。agent.rcsl.online 端:agent.rcsl.online 後端在處理 school 代理人回覆時讀取 `rcsl:tool_use` 項目,依上表轉成等價的標籤文字,再交給既有的 `handle_labels` 處理,動作發送、MQTT 與前端狀態都不需要另寫。轉換時需注意兩點,一是 school 的動作與表情只作用於「呼叫它的那則回覆」,轉成標籤時要附在同一則回覆上;二是 `play_robot_animation` 省略 expression 時表情會重設為 SMILE,轉換不能漏掉這個語意。

**待確認項目。**

第一,school 的指令編輯器提供「把舊式標籤改寫成工具呼叫指示」的功能,但部署的程式中執行時的自動改寫函式沒有被呼叫,目前只有「依標籤自動啟用對應工具」生效。需向 school 負責人確認這是否為預期,以及沿用舊提示詞(內含標籤)的代理人,模型是否會穩定改用工具,而不是把標籤當文字輸出(school 資料庫中 0 則含標籤,顯示目前沒有發生)。

第二,測試者使用的機器人版本。文件的截圖來自 agent.rcsl.online,機器人端是由程式碼推論;DigitalRobot 的 main 是 2026-12-01 的「1129 ver」,測試文件更新於 11/30 22:05,測試用的建置是否已包含上述工具轉換層需要向測試者確認(圖片通知文字「The student sent an image」與現行程式一致,可作為測試版本接近 main 的旁證)。

### S2 school 的 upload_file 一直等待

**受影響對象。** school(代理人來源選 school 時,現象出現在 school 自己的介面)。agent.rcsl.online 不受影響。實體機器人端另有一個相關但獨立的缺口,寫在建議修法的最後。

**問題描述。** school 介面出現深色卡片,左上為警告圖示與「Waiting for an answer…」,下方為 `upload_file({"type":"audio"})`,右下為 Stop 按鈕。school 內建的 `upload_file` 工具有三種來源:image(最近一次使用者提供的圖片)、audio(最近一次使用者錄的 STT 錄音)、path(沙箱內的檔案)。此例要求上傳 audio,但 school 自己的介面沒有可提供「使用者 STT 錄音」的來源,因此推論沒有任何一方能回答這次呼叫,工作階段停在等待狀態。

![S2 upload_file 等待回答](../images/2026-12-03-coders-testing-report-analysis/s2-upload-file-waiting.png)

**影響。** 該工作階段停在等待工具結果的狀態。school 的規則是工作階段有未回答的工具呼叫時,新訊息會被拒絕,錯誤文字為「This conversation is waiting for the program that runs one of its tools. Press Stop to give up on it, then send your message again.」;school 資料庫中這個錯誤自 11/25 起出現 2 次(11/29 17:51 與 18:13,UTC)。同期共有 7 筆自訂工具呼叫從未得到結果:upload_file 1 筆、upload_image 1 筆、workspace_download 1 筆、workspace_list 2 筆、workspace_upload 2 筆。不修則凡使用這些工具的代理人在實體機器人上都會卡死,使用者只能按 Stop。判斷:修。

**預期行為。** 代理人呼叫 `upload_file` 時,school 在有對應來源時完成上傳並回傳檔案網址;沒有對應來源(例如沒有錄音)時立即回傳錯誤結果,讓代理人改走別的做法,而不是讓工作階段一直等到使用者按 Stop。

**建議修法。** school 端:呼叫的資料來源不存在時,自動送出 `is_error` 的工具結果;對尚未回答的自訂工具呼叫設定逾時,逾時後自動以錯誤結果結案;代理人提示詞避免在沒有錄音來源的環境呼叫 audio 類型的上傳。另外有一個與機器人有關、但獨立的缺口:機器人 main 的 `SchoolAgentClient.answerWaitingTools` 會對停在 requires_action 的自訂工具一律回覆文字 done,內建工具則回覆 allow,所以機器人不會卡住,但 upload_file 這類呼叫實際上沒有被執行,代理人拿到的是沒有網址的 done,可能誤以為上傳成功。機器人若要真正支援,需依工具名稱執行(upload_file 的 type 為 audio、image 或 path)並回傳檔案網址,無法執行時應回傳 `is_error` 而不是 done。

**待確認項目。** 截圖所屬的代理人與 school 介面頁面;在 school 自己的介面中,upload_file 這類呼叫原本預期由誰回答(school 網頁端還是 school 後端自動執行);上述 7 筆從未得到結果的呼叫(upload_file 1 筆、upload_image 1 筆、workspace_download 1 筆、workspace_list 2 筆、workspace_upload 2 筆)發生在 school 介面還是機器人。

### S3 school 無法辨識圖片、無法分析檔案內容

**受影響對象。** 實體機器人(代理人來源選 school 時)。agent.rcsl.online 代理人來源選 school 時是否能傳圖片與檔案給 school,本次未檢查。school 平台的協定本身支援圖片與檔案。

**問題描述。** 凱比飲料店情境中,學生以圈選方式選了飲料,學生訊息在日誌中顯示為「The student sent an image:」加上一個上傳圖片網址,代理人回覆「我看不清楚你選了哪一種飲料」。另一個情境中,學生傳送 PDF,訊息顯示為「The student sent a file」加檔名與網址,代理人回覆已收到連結但無法開啟檔案內容。

![S3 圖片:學生訊息只有圖片網址,代理人看不清楚](../images/2026-12-03-coders-testing-report-analysis/s3-image-not-recognized.png)

![S3 檔案:代理人先前的回覆](../images/2026-12-03-coders-testing-report-analysis/s3-file-agent-context.png)

![S3 檔案:學生訊息只有檔案網址,代理人無法開啟內容](../images/2026-12-03-coders-testing-report-analysis/s3-file-not-readable.png)

**影響。** 所有需要看圖或讀檔的 school 教材都無法運作,包含圈選答題與作業批改。不修則 school 只能做純文字對話。判斷:修。

**預期行為。** 代理人應直接看到圖片本身,或能讀到檔案內容,而不是一串網址。

**建議修法。** 已確認機器人 main 送出的訊息仍只含一個文字區塊,圖片與檔案以一句英文加網址代替(RobotViewModel 的 useSchoolApi 分支)。school 的協定其實支援三種做法:`image` 區塊以 base64 或網址提供圖片、`image` 區塊以檔案識別碼引用已上傳檔案、`document` 區塊以檔案識別碼引用文件。建議機器人在送出圖片時直接用 base64 或網址形式的圖片區塊,檔案則先上傳到 school 的檔案服務再以文件區塊引用。Response API 路徑已有「下載後上傳再引用」的實作可以參考。

**待確認項目。** 圖片網址形式是否需要 school 端可公開存取(上傳網址若位於內網或需要登入,school 端取不到);文件區塊支援的檔案類型與大小上限(school 資料庫中自 11/25 起已有 6 則文件區塊與 45 則圖片區塊,代表 school 的其他客戶端,例如 school 自己的網頁介面,已在使用)。

### S4 沒有回應、沒有重試(school 路徑與 Response API 路徑都有)

**受影響對象。** 實體機器人(school 代理人路徑的 90 秒逾時與訊息被丟棄);文件截圖那一筆則是實體機器人使用 Response API 代理人的路徑,不是 school。agent.rcsl.online 不受 school 90 秒逾時影響(agent.rcsl.online 後端另有自己的等待設定,本次未檢查)。school 平台本身會產生上游錯誤,但這些錯誤是在客戶端不可見。

**問題描述。** 測試者回報 API 沒回應、沒有重試,但日誌中其實有回應。文件附的截圖是 Agent Studio 對話日誌,代理人為「AI家教老師 - 幫助你完成作業」,第 2 則訊息顯示為「無回應」。

![S4 logs manager 對話日誌:第 2 則為無回應](../images/2026-12-03-coders-testing-report-analysis/s4-no-response-log.png)

**影響。** 使用者看到機器人沉默,不知道要等待、重試還是放棄。不修則每次上游或網路出現短暫問題,都會變成使用者端的卡死。判斷:修。

**預期行為。** 短暫失敗自動重試;持續失敗時畫面明確顯示原因與重送按鈕;school 稍後才產生的回覆仍要能被取回並顯示。

**建議修法。** 機器人端有三個無回應來源,皆已確認。其一,送出後每秒輪詢工作階段狀態,最多 90 秒,逾時丟出 `School API timeout`,沒有續讀。其二,若同一工作階段仍在處理上一則訊息,新訊息被記錄警告後直接丟棄。其三,對 school 回報的失敗沒有處理:school 資料庫中自 11/25 起,有 164 個工作階段出現過 idle 狀態,其中 10 個最後一次 idle 的原因是 `retries_exhausted`(school 自己重試用盡),機器人看不到這個原因。school 端記錄到的具體原因包含:代理人設定的模型 gpt-4 不存在(404,7 次)、模型帳戶額度用盡(gpt-6.2-sol 3 次於 11/25,o3-pro 1 次於 12/1)、沙箱服務無法連線(12/2、12/3 各 1 次)。建議逾時改為續讀最新事件而非放棄,被丟棄的訊息改為排隊,idle 原因為 `retries_exhausted` 或出現 `session.error` 事件時在畫面顯示錯誤文字與重送按鈕。

**待確認項目。** 文件截圖來自 logs manager 的對話日誌,不是 school 的工作階段:該對話發生在 2026-11-30 03:22(台灣時間),對應 11/29 19:22 UTC,school 資料庫在 19:00 至 19:45(UTC)之間沒有任何工作階段。該對話已用 logs manager 資料庫驗證(只讀訊息的角色、時間與長度,未讀內容):使用者第 2 則訊息記錄於 19:22:23,助理的下一則回覆記錄於 19:24:05,相隔約 102 秒,所以回覆其實有產生,只是比「無回應」判定的時間晚到。機器人在這段期間沒有發布任何語音或畫面事件,直到 19:24:05 才發布。因此該案例是「回覆晚到而被判定為無回應」,與本節 school 的 90 秒逾時屬同一類問題;該路徑(Response API)是否也有類似的等待上限,本次未讀程式碼確認,需要檢查 Response API 送出流程的逾時設定。另需向各代理人作者確認 gpt-4 這個不存在的模型是否為遺留設定。

### S5 一次沒 API、兩次沒配對到 agent

**受影響對象。** 實體機器人(平板應用程式,school 模式)。agent.rcsl.online 與 school 平台不受影響。

**問題描述。** 平板畫面下方出現紅色橫幅「School API: School API key or agent is missing」,測試者描述為一次沒有 API、兩次沒有配對到(不對的 agent)。

![S5 平板畫面:School API key or agent is missing](../images/2026-12-03-coders-testing-report-analysis/s5-school-key-missing.png)

**影響。** 平板無法開始 school 對話。不修則多平板或重複配對時有機率無法使用,且訊息不指出缺哪一項,難以排查。判斷:修。

**預期行為。** 配對後 school 金鑰與代理人識別碼都應就緒;缺任何一項時應明確指出缺哪一項。

**建議修法。** 已確認訊息由 `ensureSchoolSession` 在金鑰與建置預設金鑰都為空、或代理人識別碼為空時丟出。代理人識別碼會在收到非 school 的 `ASST_ID` 時被清空,多平板環境下各平板各自送出 `ASST_ID`,機器人以最後收到的為準,因此另一台平板的設定可能覆蓋目前的 school 代理人。建議把「缺金鑰」與「缺代理人」分成兩則錯誤,並讓 school 代理人設定不被其他平板的非 school 設定覆蓋(例如以工作階段為單位保存,而不是全域一份)。

**待確認項目。** 兩台平板送出 `ASST_ID` 與金鑰的實際順序,以及發生當時的 MQTT 訊息紀錄。

### X3 school 網頁介面 /api/projects 回 500(分析中發現)

**受影響對象。** school(school 網頁介面,專案清單與已發布應用清單)。實體機器人與 agent.rcsl.online 不受影響,因為它們不呼叫這兩個介面。

**問題描述。** 檢查 school 後端日誌時,近 72 小時有 34 次錯誤:`GET /api/projects` 21 次與 `GET /api/published-apps` 13 次,皆回 500,訊息為「relation "project_members" does not exist」,即資料庫缺少 `project_members` 資料表。

**影響。** school 網頁介面的專案清單與已發布應用清單無法載入。機器人走的是 sessions 介面,不受此影響,但使用 school 網頁管理代理人的人會看到錯誤。判斷:修。

**預期行為。** 專案與已發布應用清單正常載入。

**建議修法。** 在 school 資料庫套用缺少的資料表遷移,並檢查部署流程是否有未套用的遷移。

**待確認項目。** school 部署目錄中有遷移檔在 12/3 被修改,可能是進行中的遷移,需向 school 負責人確認是否已知。本次沒有對 school 做任何寫入。

## 4. 實體機器人(Android 應用程式)問題

### K1 按房子返回後 Project 反黑,需清除資料

**受影響對象。** 實體機器人的平板應用程式(DigitalTablet),代理人來源為 school(程式內稱 rcsl)時。agent.rcsl.online 與 school 平台本身不受影響。

**問題描述。** school 模式下很常在按房子返回後 Project 清單反黑、無法選擇,無法完成 Done,需要清除應用程式資料才能恢復。

**影響。** 使用者被迫清除資料,流程中斷,且會遺失本機設定。判斷:修。原因已能從程式碼定位到最可能的位置。

**預期行為。** 返回後 Project 清單仍可選擇,不需清除資料。

**建議修法。** 房子按鈕的流程是:先送 NavigateUp(清掉 API 金鑰與代理人識別碼、延遲 400 毫秒後斷開 MQTT),再返回啟動頁。返回時啟動頁會同時啟動兩件工作:一是讀取偏好設定,school 模式下接著載入 school 的專案目錄(`loadRcslCatalog`);二是 `initOpenAiInfo`,向 Agent Studio 取組織與專案資料。後者在 school 模式下組織名稱是空的,算出的專案清單是空的,卻無條件寫回狀態,而且開頭還把「載入中」旗標與已載入的代理人快取清掉。若 Studio 的回應比 school 目錄晚到,就會把剛載入的 school 專案清單覆蓋成空,Project 選單的啟用條件(專案清單非空)不成立而反黑,專案金鑰也被覆蓋成空字串,Done 因此也按不了。清除應用程式資料會把函式庫偏好重設成 studio,所以能恢復,與測試者的描述吻合。建議修法:`initOpenAiInfo` 在 school 模式下直接略過,或寫回前確認目前的函式庫仍是 Studio;school 目錄載入失敗時保留舊的專案清單並提供重試;`initOpenAiInfo` 補上 try/catch 並在 finally 重設載入旗標。

另外有一條次要路徑:取 Studio 資料的呼叫失敗時會把例外重新拋出而沒有人接,載入旗標會永遠停在載入中,Done 同樣永遠不能按,且會觸發全域錯誤對話框。

**待確認項目。** 上述競態是由程式碼推論,未在實機重現。需要發生當下的平板 log(關鍵字 `RCSL catalog projects=` 與 `RCSL catalog failed`)、網路狀態,並確認當時確實是 school 模式。近期把函式庫名稱改成 studio 的三個提交(2026-11-30 至 12-01)只改了名稱與顯示文字,與此問題無直接關係;這個結構來自較早加入 school 目錄的提交。

### K2 點選平板左側圖片容易閃退

**受影響對象。** 實體機器人的平板應用程式(DigitalTablet)。agent.rcsl.online 與 school 平台本身不受影響。

**問題描述。** 點選平板左側圖示列(首頁、圖片、相機、鍵盤、迴紋針、QR code)中的圖片,很容易閃退。

**影響。** 應用程式崩潰或凍結,使用者可能遺失流程。判斷:修,崩潰類問題優先度高。

**預期行為。** 點選圖片按鈕後可選圖並上傳,選到無法讀取的圖片時顯示錯誤提示而不是崩潰。

**建議修法。** 圖片按鈕會開啟系統的圖片選擇器,選完後在主執行緒的回呼中呼叫 `Uri.toFile`:查詢檔名、以顯示名稱當檔名建立暫存檔、再把整個檔案複製過來,全程沒有 try/catch,也不在背景執行緒。最可能的崩潰原因是這段:選到雲端圖片(例如 Google 相簿)時開啟輸入串流會丟出檔案不存在或權限例外;顯示名稱含斜線等字元時建立檔案會失敗;大圖在主執行緒複製可能造成無回應。App 另外安裝了全域例外處理器,只會跳出對話框,不呼叫原本的處理器,所以主執行緒例外之後畫面會像凍結。次要候選是系統沒有圖片選擇器時 `launch` 丟出 ActivityNotFoundException(沒有保護),以及本機圖片解碼沒有降採樣、且只攔截 Exception 攔不到 OutOfMemoryError(但選圖流程不直接顯示本機圖,只有機器人回傳本機位址時才會觸發)。建議修法:把 `launch` 與 `toFile` 包進 try/catch 並移到背景執行緒,失敗時顯示提示;檔名先過濾掉路徑字元;本機圖解碼加降採樣並攔截 OutOfMemoryError。

**待確認項目。** 崩潰當下的 logcat 堆疊或應用程式彈出的「Unexpected Error」對話框截圖、平板機型與 Android 版本、測試時選的是本機圖片還是雲端圖片。上述原因排序是推論,堆疊到手之前無法確認哪一個才是實際原因。

### K3 TAG 不 work(MANUAL STT、KEEP_CONTENT ON、NEXT STEP)

**受影響對象。** 實體機器人。代理人來源選 school 時原因是 S1(機器人只轉換了少數 school 工具事件);使用 Response API 代理人時,agent.rcsl.online 後端已排除問題,實體機器人端待釐清。agent.rcsl.online 在 Response API 代理人上不受影響。

**問題描述。** school 下 MANUAL STT、KEEP_CONTENT ON、NEXT STEP 等標籤不生效,測試者不確定是哪邊的問題。

**影響。** 實體機器人上的流程控制失效,教材無法依設計進行。判斷:先釐清是 school 代理人(S1)還是 Response API 代理人的機器人端解析問題再修。

**預期行為。** 標籤在實體版與 agent.rcsl.online 行為一致。

**建議修法。** agent.rcsl.online 後端沒有問題,有日誌證據:2026-12-01 05:00 至 11:00(UTC)的日誌中,MANUAL STT、KEEP_CONTENT ON、NEXT_STEP、SCAN、DISPLAY ON/OFF 與 FINISH 都被後端正確偵測(統計見第 6 節)。機器人應用程式不經過後端的標籤處理,而是自行用正規表示式取出中括號內容。對 school 代理人,依 S1,代理人可能根本沒有輸出標籤。建議用同一個 Response API 代理人分別在 agent.rcsl.online 與實體版跑同一段流程:agent.rcsl.online 正常而實體版異常,為機器人解析或狀態機問題;兩者都正常,則問題在 school 路徑,回到 S1。

**待確認項目。** 失敗當下代理人實際輸出的文字(日誌不保留回覆原文,需實機記錄)。另外,若看到的是「NEXT STEP 之後流程沒有往下走」,先檢查該回合是否因 OpenAI 偶發錯誤而失敗(見 X1 第二個案例),那種情況標籤本身是正常的,只是自動回合失敗後沒有重試。

### K4 tag 要能接受全形

**受影響對象。** 實體機器人(Response API 代理人的文字標籤)。agent.rcsl.online 已支援全形,不受影響。school 代理人不輸出標籤,與此項無關。

**問題描述。** 代理人輸出全形標籤(例如全形中括號)時,實體版不生效。

**影響。** 提示詞作者以中文輸入法撰寫時常產生全形括號,實體版會靜默失效。判斷:修,改動很小。

**預期行為。** 全形與半形標籤在實體版與 agent.rcsl.online 行為一致。

**建議修法。** 已確認 agent.rcsl.online 後端在處理前先把全形的 `［］｛｝＿` 轉成半形,並接受括號內的全形空白與全形冒號(後端文件與測試都有)。機器人的標籤解析只匹配半形 `[` 與 `]`。建議在解析前做同一套正規化,並加入單元測試,規則與後端對齊。

**待確認項目。** 無,可直接進行。

### K5 [NEXT STEP] 講完台詞,平板沒字,機器人才做表情動作

**受影響對象。** 實體機器人(Response API 代理人,測試代理人為「Chinese language - Review 3_U1-U6複習」)。agent.rcsl.online 是否有相同現象本次未驗證。

**問題描述。** 以 `[NEXT STEP]` 分段的回覆,台詞講完時平板上沒有文字,機器人才接著做表情與動作,看起來像進入下一步。測試代理人為「Chinese language - Review 3_U1-U6複習」。

**影響。** 學生看不到與台詞對應的文字,體驗不連貫。判斷:先重現。

**預期行為。** 每一段的文字、台詞與動作依序對應顯示。

**建議修法。** 機器人端有本地步驟佇列,依 `[NEXT STEP]` 把回覆切成多段,先播第一段,其餘等前一段的語音結束並再等 3 秒後才播,所以第 N 段與第 N+1 段的先後順序不會顛倒。每一段各自解析標籤,同一段內的流程是:先送 `DISPLAY OFF` 給平板,再送字幕,最後才啟動語音並帶上表情與動作;平板收到 `DISPLAY OFF` 後把字幕設為隱藏(字串仍保留)。因此「文字被隱藏、表情與動作照做」在同一段內是會發生的。兩個容易造成現象的設計:一是 `DISPLAY ON/OFF` 與 `KEEP_CONTENT` 的狀態會跨段延續,不會每段重設,前一段留下的 `DISPLAY OFF` 會讓後面所有沒有 `[DISPLAY ON]` 的段落都沒有字;表情則每段重設,沒帶標籤就回預設,兩者規則不一致。二是只含 `[DISPLAY OFF][HAPPY]` 這類標籤、沒有文字的區段會變成獨立的空文字步驟,表情只作用在這個空步驟上。以上為程式碼閱讀與推論,未在實機重現。建議修法:讓顯示狀態與表情的規則一致(每段明確設定,或兩者都延續),並避免產生沒有文字的獨立步驟(併入前一段或下一段)。

**待確認項目。** 該代理人的提示詞中 DISPLAY 標籤與 NEXT STEP 的排列(是否有 `[DISPLAY OFF]` 後沒有 `[DISPLAY ON]`),以及重現時機器人日誌中的 `Local step[n]` 紀錄;平板上字幕與語音兩個 MQTT 主題實際到達的先後順序。

### K6 中文檔案名稱無法顯示

**受影響對象。** 實體機器人(Response API 代理人的檔案上傳)。agent.rcsl.online 與 school 的檔名處理本次未檢查。

**問題描述。** Response API 代理人下,上傳中文檔名的檔案後,OpenAI 日誌中使用者訊息為「The student uploaded this file (_____.txt)」,中文檔名全變成底線。

![K6 OpenAI 日誌:檔名變成底線](../images/2026-12-03-coders-testing-report-analysis/k6-chinese-filename-underscores.png)

**影響。** 模型與教師都看不到原檔名,無法依檔名判斷內容或回報給學生。判斷:修,改動最小、效果最直接。

**預期行為。** 保留原始檔名(含中文)傳給模型,本機暫存檔則可使用安全檔名。

**建議修法。** 已確認 `safeUploadFileName` 以 `[^A-Za-z0-9._-]` 把其他字元全換成底線(整個名稱都是中文時變成 `upload.bin`,副檔名也會遺失),且清理後的名稱同時用於本機下載路徑、傳給模型的那句「The student uploaded this file/image」,以及上傳到 OpenAI 時的檔名。建議只對本機路徑使用清理後的名稱;傳給模型的文字與上傳 OpenAI 的檔名改用原始檔名,並單獨保留副檔名。判斷圖片或檔案的程式已經用原始檔名,不需要改。

**待確認項目。** 無,可直接進行。

### K7 要能顯示 Image Generation 生成的圖

**受影響對象。** 實體機器人。agent.rcsl.online 後端已支援 Image Generation 的圖片,不受影響。

**問題描述。** 要求實體版能顯示 Image Generation 工具生成的圖片(測試專案為 Testing agents 的 Image generation test)。

**影響。** 使用圖片生成工具的教材在實體版看不到結果。判斷:修。

**預期行為。** 生成的圖片在實體機器人上與在 agent.rcsl.online 一樣顯示在平板或機器人畫面。

**建議修法。** agent.rcsl.online 後端有處理 `image_generation_call` 的程式與測試;機器人應用程式全專案搜尋不到 `image_generation`。機器人的回覆解析只處理 `message` 項目,其他項目一律忽略,所以現象分兩種:回覆同時含文字時,文字照常使用、圖片被丟棄;回覆只有圖片生成項目時,機器人判定為空回覆,當作伺服器忙碌重試 3 次,最後顯示 API 沒有回應。未知項目本身不會造成解析錯誤或崩潰。建議在回覆解析加入 `image_generation_call`,把 base64 解碼成圖檔後走既有的圖片傳送路徑顯示。

**待確認項目。** 以該代理人在實機驗證現況,確認是「只有圖片時顯示 API 沒有回應」還是「圖片被靜默丟棄」(取決於代理人回覆是否同時含文字)。

### K8 [INPUT TOUCH] 圈選圖片與圖片上傳要能直接顯示

**受影響對象。** 實體機器人(Response API 代理人的圈選圖片)。agent.rcsl.online 不涉及機器人圈選。school 代理人的同類問題見 S3。

**問題描述。** Response API 代理人下,代理人要求「請把你要選的選項圈起來」後,OpenAI 日誌中使用者訊息是一串圈選結果圖檔的上傳網址文字,而不是圖片。

![K8 OpenAI 日誌:圈選結果以網址文字送出](../images/2026-12-03-coders-testing-report-analysis/k8-input-touch-url-text.png)

**影響。** 模型看不到圈選結果,無法判斷學生選了什麼,與 S3 同類。判斷:修。

**預期行為。** 圈選結果以圖片輸入送給模型,並在對話畫面直接顯示圖片。

**建議修法。** 路徑已追蹤清楚:平板把圈選結果存成 `canvas_output_<時間>.png`,先上傳 RCSL 取得網址,再上傳 OpenAI 取得 file_id,最後發出同時帶 file_id 與網址的訊息;機器人收到後分三支處理:代理人來源選 school 時,以文字「The student sent an image: 網址」送出;Response API 時,以 `input_image` 送出(有網址用網址,否則用 file_id,網址優先);其他(Assistants)用 `image_file`。截圖中只有網址文字,與第一支(school 分支)吻合。推論的原因是兩個旗標可以同時為 true:收到 `oak_` 開頭的 API 金鑰時只設 `useSchoolApi=true`,收到 Response API 代理人的設定時只設 `useResponseApi=true`,兩處都沒有清除另一個旗標,而圖片與一般訊息的分流都是先判斷 school,所以同一台機器人先接過 school 設定、再切到 Response API 代理人時,圖片會被當成文字。另有兩個獨立缺口:送出圖片時沒有「網址無法被 OpenAI 公開抓取」的退路(不會下載後重傳,也不會改用 file_id),OpenAI 回 400 時只提示錯誤、不重試,而同為檔案的 `SEND_FILE` 路徑有「先下載再上傳」的處理;圈選圖片送出後不會顯示在機器人或平板的對話畫面,平板只有原本的畫布背景。建議修法:設定其中一個旗標時同時清除另一個;Response API 的圖片分支優先使用 file_id,失敗時改為下載後重傳;在對話畫面加上圖片預覽。

**待確認項目。** 發生當下機器人 log 中 `route=` 與 `SEND_IMAGE` 的那幾行(可直接確認走了哪一支);該代理人的 API 金鑰是否為 `oak_` 開頭;OpenAI 對 `api.rcsl.online` 圖片網址的回應碼;畫面「直接顯示」指的是機器人螢幕、平板還是 agent.rcsl.online。

## 5. 多人共用同一台機器人

測試者說明的期望:多人學習時透過 MQTT 同步 IoT 事件與流程進度,但各使用者的學習內容與對話紀錄應獨立保留。例如某步驟需要 A、B 兩位使用者都完成後才能繼續,A 先完成、B 後完成,當 B 完成並於下一步觸發 BELLY TOUCHED 時,系統可透過 MQTT 讓 A、B 同時收到該事件並一起進入下一步。

機器人應用程式的設計方向與此大致一致:每個平板有各自的工作階段與對話,回覆以 `turnAudience` 決定投遞對象,感測事件另有共享主題。以下五項是實際行為與期望的落差。

### M1 同一個 agent 出現多則 conversation(測試者標星)

**受影響對象。** 實體機器人(多平板共用同一台機器人)。agent.rcsl.online 與 school 不受影響,但多餘的對話會出現在 logs manager 的紀錄中。

**問題描述。** 同一個 agent 在同一分鐘建立了兩則對話,日誌列表顯示一則 8 個回合、一則只有 1 個回合(Start)。

![M1 對話列表:同一時間兩則對話](../images/2026-12-03-coders-testing-report-analysis/m1-duplicate-conversations.png)

**影響。** 對話紀錄被拆散,分析與計費歸屬混亂,也可能造成流程接錯對話。判斷:修。

**預期行為。** 每位使用者在同一個流程中只有一則對話;後加入者沿用或建立自己的對話,不重複建立。

**建議修法。** 機器人在開始時依已配對的平板各建立一則對話,沒有平板時建立機器人自己的對話;若平板加入前後各觸發一次開始流程,就會多建一則。建議讓「建立對話」對每個平板工作階段只發生一次,並在平板後加入時沿用既有對話。

**待確認項目。** 兩則對話建立的精確時間與觸發來源(誰先送了 Start)。

### M2 MQTT 沒同步,B 送出的結果只有 A 收到(測試者標星)

**受影響對象。** 實體機器人(機器人與多平板之間的 MQTT 投遞)。agent.rcsl.online 與 school 不受影響。

**問題描述。** B 完成步驟並觸發事件後,只有 A 收到結果,沒有同時進入下一步。

**影響。** 多人協作的核心情境(全員完成後一起前進)無法運作。判斷:修,但需新增設計,不是單點錯誤。

**預期行為。** 事件廣播給所有相關使用者,全員完成後再一起進入下一步,各自的對話內容與紀錄仍然獨立。

**建議修法。** `publishToLearners` 依指定工作階段、當回合受眾或已配對平板決定發布主題;當回合受眾只有一台平板時,結果只發給它。在檢視過的程式中沒有找到「等全員完成」的同步邏輯。建議定義哪些步驟需要全員完成,記錄每位使用者的完成狀態,全員完成時再向所有平板發出下一步。測試者給的 BELLY TOUCHED 例子可直接作為驗收案例。

**待確認項目。** 規則由誰定義(提示詞標籤、後端或機器人)、人數上限、有人離線或逾時時的處理。

### M3 流程中穿插非流程的對話

**受影響對象。** 實體機器人(多人情境),原因未確定,也可能來自多餘對話(M1)。

**問題描述。** 流程進行中出現不屬於流程的對話(非正常的 conversation)。

**影響。** 干擾學習流程。判斷:先取證。

**預期行為。** 只有流程內的輸入與回覆進入對話。

**建議修法。** 缺少日誌,未分析。可能與 M1 的多餘對話,或使用者在流程外的輸入有關,需要樣本。

**待確認項目。** 出現時的對話內容、時間與當時的觸發來源。

### M4 大部分時間沒有 TTS

**受影響對象。** 實體機器人(多人情境)。agent.rcsl.online 的 TTS 路徑日誌正常,不受影響。

**問題描述。** 大部分時間機器人沒有語音。

**影響。** 語音是主要互動方式,沒有 TTS 流程幾乎不可用。判斷:先取證。

**預期行為。** 每個需要朗讀的回覆都有語音。

**建議修法。** agent.rcsl.online 後端日誌中 `/tts/openai` 呼叫皆回 200,所以 agent.rcsl.online 路徑正常。實體版的 TTS 在機器人端播放,需要機器人端日誌。機器人有「個人回合是否由機器人朗讀」的判斷(`playRobotTtsForPersonalTurn`),多人情境下受眾與朗讀判斷的組合值得優先檢查。

**待確認項目。** 單人與多人情境下是否都沒有 TTS,以及機器人端 TTS 日誌。

### M5 後加入者看到先加入者的設定提示,訊息互相收到

**受影響對象。** 實體機器人(平板應用程式與機器人之間的 MQTT 主題)。agent.rcsl.online 與 school 不受影響。

**問題描述。** 兩位使用者選到同一台機器人時,後加入者設定時也會看到前加入者已設定的提示;後加入者傳送訊息後,先進入的使用者也會收到相同訊息。

**影響。** 使用者之間資料互相洩漏,與「各自獨立的對話」期望衝突。判斷:修。

**預期行為。** 設定提示與訊息只送給對應的使用者。

**建議修法。** 機器人收到 `ASST_ID` 時以全體已配對平板共用設定並顯示提示,訊息以受眾投遞。若平板沒有依自己的工作階段篩選主題,就會收到別人的訊息。建議確認平板訂閱的主題是否包含自己的工作階段編號,並讓設定提示只送給對應平板。

**待確認項目。** 平板實際訂閱的主題清單與兩台平板的 MQTT 訊息紀錄。

## 6. 日誌證據與分析中發現的後端問題

### 6.1 agent.rcsl.online 後端的標籤處理沒有退化

後端在每次處理回覆時印出偵測到的標籤。下表統計各小時(UTC)的聊天請求數與含特定標籤的次數,台灣時間 12/1 19:00 對應 11:00 UTC。

| 時間(UTC) | 聊天請求 | 含 FINISH | 含 NEXT_STEP | 含 SCAN |
|---|---|---|---|---|
| 12/01 05 | 1342 | 22 | 0 | 0 |
| 12/01 07 | 18 | 0 | 2 | 0 |
| 12/01 08 | 918 | 5 | 1 | 12 |
| 12/01 09 | 83 | 0 | 50 | 9 |
| 12/01 10 | 136 | 1 | 48 | 6 |
| 12/01 11 | 142 | 0 | 71 | 7 |
| 12/02 14 | 20 | 0 | 1 | 3 |
| 12/02 18 | 26 | 0 | 2 | 3 |
| 12/03 01 | 37 | 1 | 5 | 3 |
| 12/03 07 | 24 | 1 | 3 | 0 |

含 DISPLAY ON 或 OFF 的回覆在 12/01 08 到 11 點分別為 22、16、19、21 次,12/02 14 與 18 點為 16 與 18 次,12/03 各小時為 4 到 8 次。偵測次數在 12/1 19:00(台灣時間)前後沒有下降,且與聊天請求數量吻合。後端容器自 2026-11-30 14:53(台灣時間)啟動後未重啟,映像檔建立於 2026-11-30 14:50,前端映像檔建立於 2026-11-30 08:51。結論是後端標籤處理在報告期間沒有退化。

### X1 OpenAI 偶發錯誤(invalid_prompt 誤判、500 server_error)沒有重試,自動回合失敗會讓流程卡死

**受影響對象。** agent.rcsl.online 後端與前端(/chat/v2,Response API 代理人,模型 gpt-6-luna 與 gpt-6.1-terra)。實體機器人與 school 是否受影響本次未驗證:school 代理人不經過 OpenAI 提示審查的同一路徑,但 school 自己的上游錯誤見 S4。

**問題描述。** 一段越南語教材測試對話(共 26 則)的第 8 則,使用者輸入 `BELLY TOUCHED` 後約 6 秒失敗,沒有助理回覆。後端日誌對應一行 400,錯誤碼 `invalid_prompt`,訊息為提示可能違反使用政策,模型 gpt-6-luna。78 秒後送出完全相同的輸入就成功,且前後 25 則成功回覆使用同一份教材,判斷為 OpenAI 端偶發誤判。其餘 25 則成功回覆的標籤都正確執行。

**第二個案例。** 另一段對話「[MAIN] 部件組字_自我調整學習與型態分析」(Chinese Radicals and Creativity 專案,來源標示為「網頁」,即 agent.rcsl.online,共 45 則)的第 44 則,於 2026-11-30 16:39:20(台灣時間)失敗,耗時 4.6 秒,使用者欄位為 `NEXT STEP`,也就是前一則回覆帶 `[NEXT_STEP]` 標籤後系統自動送出的回合。錯誤為 OpenAI 500 `server_error`(模型 gpt-6.1-terra),錯誤訊息自己建議重試。後端日誌在同一秒有對應的「Responses API rejected the request: status=500」,該請求回 502,前後數十個 `/chat/v2` 請求都是 200。第 45 則發生在 16:45:19,比失敗晚了約 6 分鐘,使用者自己輸入「啥」才繼續,代理人回覆「還有別的字嗎?慢慢想沒關係~」。因為失敗的是自動送出的回合,沒有人可以按重試,流程就停在原處,看起來像「NEXT STEP 沒有往下走」。

**影響。** 該回合失敗後畫面沒有任何提示,看起來像是「標籤沒作用」或卡住。invalid_prompt 在約 3,000 次聊天請求中只出現一次,自 11/30 起的 500 server_error 也只有一次,頻率低,但發生時體驗差;自動回合(NEXT STEP、TIMEOUT 等)失敗時使用者沒有可重試的動作,流程會停到使用者自己想辦法為止(第二個案例停了約 6 分鐘)。判斷:修,成本小。

**預期行為。** 偶發錯誤自動重試一次;重試仍失敗時畫面顯示明確訊息與重試按鈕;自動回合失敗時,前端應自動重送或提供明顯的重試入口,不讓流程靜默停住。

**建議修法。** 後端遇到 `invalid_prompt` 或 OpenAI 的 5xx(500 `server_error`、逾時)時自動重試一次(真正違規的內容不會因此無限迴圈,重試仍失敗再回錯誤),前端在回合失敗時顯示失敗訊息與重試按鈕;自動送出的回合(NEXT STEP、逾時)失敗時,前端應重送同一則內容,而不是等使用者輸入。

**待確認項目。** 測試者回報的「12/1 19:00 後 TAG 不正常」是否就是第一個案例(時間吻合,但需要測試者確認代理人名稱)。第二個案例發生在 11/30,早於該回報時間,兩者是各自獨立的事件。實體機器人使用 Response API 代理人時,遇到相同錯誤是否同樣沒有重試,本次未驗證。

### X2 單回合工具呼叫超過 10 次上限

**受影響對象。** agent.rcsl.online 後端(Response API 代理人的單回合工具呼叫上限)。實體機器人是否經過同一個迴圈本次未驗證。school 代理人另有 school 自己的工具迴圈,不受此上限影響。

**問題描述。** 另一個 Agent(AI老師指令設計討論)在 2026-12-01 16:59(UTC)於第 11 則使用者訊息失敗,錯誤為「The agent reached the function call limit」。第 10 則的助理回覆說兩份檔案已上傳,但活動與對話紀錄尚未儲存完成;第 11 則是要它繼續儲存。

**影響。** 該 Agent 的最後儲存步驟無法完成,使用者白費整段討論。後端把單一回合的工具往返次數限制為 10 次(程式中的 `max_iterations`,並有測試固定此行為)。該 Agent 的儲存流程需要先上傳檔案、建立活動、寫入討論紀錄並查回編號、寫入兩份成果並查核,順利進行也很可能超過 10 次。Agent 版本自 11/25 起沒有改動,所以與 12/1 19:00 的變化無關。判斷:視情況修。

**預期行為。** 合理的儲存流程能在一個回合內完成,或失敗時能從中斷處續跑。

**建議修法。** 有三個方向:提高上限(例如 25,代價是失控迴圈時耗時與費用增加)、改寫提示詞減少往返(例如合併寫入與查核,需先確認資料庫端是否接受一次多條語句)、把儲存拆到兩個回合。資料庫工具另有 10 秒讀取逾時,失敗時回傳錯誤字串給模型,模型重試會消耗更多次數。

**待確認項目。** 後端日誌沒有記錄每次呼叫的工具名稱與結果,無法確認這 11 次呼叫的內容與是否有 SQL 失敗重試。需要讀取該對話在 OpenAI 端的原始項目,或由 Agent 作者決定採用哪個方向。

## 7. 建議處理順序

第一批是修改小而影響廣、不需要跨團隊協調的項目:K6(保留中文檔名)、K4(實體版接受全形標籤)、S4 中機器人端的部分(逾時續讀、訊息排隊、顯示 school 錯誤與重送)、X1(invalid_prompt 重試)、S5 中把錯誤訊息分成缺金鑰與缺代理人兩種。

第二批是需要取證或釐清後再修的項目:K2(取得崩潰堆疊,崩潰類問題優先)、K1、K3(用同一代理人比對 agent.rcsl.online 與實體版)、K5、K8、M3、M4、X3(確認 school 遷移)。

第三批是需要設計決定的項目:S1 與 S3 是同一個工程:agent.rcsl.online 與機器人讀取 school 的內建工具事件(S1),機器人另外送出圖片與檔案區塊(S3);school 的協定已支援,不需要 school 端改動,建議作為一個里程碑一次完成。S2 是 school 端的問題,由 school 負責人處理,機器人端是否一併支援自訂工具回覆可排在同一里程碑。M1、M2、M5 需要定義多人同步規則與受眾模型,測試者已將 M1、M2 標為重點,建議儘早啟動設計。K7 與 X2 視教材需求排入。

## 8. 分析範圍與限制

agent.rcsl.online 的後端與前端、機器人與平板應用程式為本機原始碼;平板應用程式(K1、K2、M5)只做關鍵字搜尋,沒有逐段閱讀。沒有操作實機,標示為推論的判斷都未在設備上重現。

school 平台的檢查在授權範圍內只做唯讀:讀取 API 事件協定與內建工具定義、後端日誌的錯誤統計,以及對 school 資料庫執行彙總查詢(只回傳計數與錯誤類型,不讀取對話內容)。統計範圍為 2026-11-25 至 2026-12-03。school 的資料中沒有可區分「來自機器人」與「來自 agent.rcsl.online 或 school 網頁介面」的欄位(使用者訊息的輸入通道欄位全為空),所以機器人專屬的失敗率無法單獨計算,第 3 節的數字是整體數字。logs manager 資料庫(只讀)只用於驗證 S4 截圖對應對話的訊息角色、時間與長度,沒有讀取對話內容,其中 OpenAI 請求紀錄表是空的,因此無法取得該回合的請求狀態與耗時。

測試文件在 11/30 22:05 更新,之後哪些問題已被修正需要向測試者與開發者確認。正式環境日誌只保留容器啟動以來的內容,且不記錄回覆原文與工具呼叫細節,無法回溯單次回覆中標籤的實際文字。截圖原圖已放入 images 下以本報告檔名命名的子資料夾,依使用者決定維持倉庫公開,原圖中包含上傳檔案網址、機器人名稱、學生訊息內容與一張反映拍攝者的平板照片,未做遮蔽。報告正文本身已省略對話識別碼、使用者與工作階段識別碼、金鑰與內部主機資訊。

## 附錄 A:測試文件原文

以下為「Coders' testing report」的逐字內容。原文以星形符號標示優先項目,此處改寫為「(星)」。圖片位置以「[圖]」標示,其內容見對應問題的問題描述。

報告最後更新:2026/11/30 22:05

測試網址:https://agent.rcsl.online/

*待解決問題

(1) school不支援tag,會用自然語言去呼叫tool_use

Step 1:

請用 Markdown 語法直接顯示以下網址的圖片和影片:https://i.postimg.cc/R0dyL8B5/27.png
https://www.youtube.com/watch?v=rH7Q9zMDhfI
然後跟學生說:「這裡有好多水果喔!
What kind of fruit did you eat yesterday?
請把那個水果放到我前面的盒子上,如果你昨天沒吃水果,可以直接跟我說你最喜歡的水果是甚麼?」
學生可以用圈選圖片、感應水果模型、和摸肚子的方式回答,請幫我倒數20秒,並顯示hello的動作。

[圖](見 S1)

(2) school的upload function尚未實作成功

[圖](見 S2)

(原文此處為分隔線)

kotlin

1. school:
(1) 很常按房子返回後 Project會反黑無法選擇,沒辦法Done,需清除資料
(2) 無法辨識圖片回答
[圖](見 S3)
(3) TAG不work,如MANUAL STT、KEEP_CONTENT ON、NEXT STEP,不確定是哪邊的問題
(4) 無法找/分析檔案的內容
[圖][圖](見 S3)
(5) 一次沒API,兩次沒配對到(不對的agent)
[圖](見 S5)

2. 兩位使用者選到同一台機器人時,後加入者設定時,也會看到前加入者有設定的toast。後加入者傳送訊息後,先進入的使用者也會收到相同訊息(目前多人學習是希望透過 MQTT 同步 IoT 事件與流程進度,但兩位使用者各自的學習內容與對話紀錄應獨立保留。例如:若某一步驟需要 A、B 兩位使用者都完成後才能繼續,A 先完成、B 後完成,當 B 完成並於下一步觸發 BELLY TOUCHED 時,系統可以透過 MQTT 讓 A、B 同時收到 BELLY TOUCHED 事件,並一起進入下一個步驟)
(星)(1) 同一則agent會有多則conversation
[圖](見 M1)
(星)(2) MQTT沒同步,B送出結果只有A收到
(3) 中間會穿插非流程的對話(非正常的conversation)
(4) 大部分時間都沒TTS

3. API沒回應沒有 retry <logs有回應>
[圖](見 S4)

4. 點選平板左側的圖片,很容易導致閃退

5. 能顯示Image Generation生成的圖(Testing agents-Image generation test)

6. tag能接受全形

7. [NEXT STEP]步驟講完台詞,平板沒字,機器人才會做表情動作(下一步的感覺)<Chinese language- Review 3_U1-U6複習>

8. response API的Agent(AI_Based Research-Functionality Demonstration of R&T Learning Systems (V7.21.1_pre-alpha))
(1) [INPUT TOUCH]圈選的圖片、圖片上傳能直接顯示圖片[圖]
(2) 中文檔案名稱能顯示
[圖](見 K6)
