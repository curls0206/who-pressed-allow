# RQ2：agent 從哪一層送出輸入（初步調查）

查證日期：2026-11-29。逐項資料與來源連結在 `harness/ecosystem_survey/frameworks.csv`。

## 方法與限制
- 開源專案：經 GitHub API **靜態閱讀**原始碼（記錄 commit），**沒有執行**任何一個。看到呼叫不代表所有設定下都走那條路。
- 商用產品：只看官方文件（另附一則使用者回報的 GitHub issue，未重現）。文件沒寫的一律記「不明」。
- 樣本是挑常見專案的便利取樣，**不是完整普查**，不能推論市佔比例。
- 「可否被注入」「是否鼓勵關閉保護」兩欄已於 2026-12-08 查完（14 項），只讀 README／官方文件，**沒有讀原始碼或完整安全政策文件**（例如多個專案連到的獨立 SECURITY.md 大多沒有另外查），單次查證、非重複驗證，見下方新增一節。

## 結果摘要
| 類型 | 對象 |
|---|---|
| 使用者層合成滑鼠（mouse_event／SendInput） | UFO、Windows-MCP、Windows-Use、UI-TARS-desktop、Agent-S、self-operating-computer、OpenAI sample app、OmniTool |
| 預設走視窗訊息或 UIA | cua-driver（Windows） |
| Linux 容器內 xdotool | Anthropic computer-use-demo |
| 機制不明（閉源） | Claude desktop、ChatGPT／Codex、Copilot Studio |

## 觀察
1. 查到原始碼的 Windows 專案中，**沒有一個預設從虛擬化層（T3）送輸入**。
2. **「跑在 VM 裡」不等於 T3**：OmniTool 的點擊是 VM 內的程式送出的，仍屬使用者層。T3 要看輸入從哪裡進來。
3. UIA 在多數專案主要用來**讀**介面，點擊仍走合成滑鼠。
4. cua-driver 預設的 PostMessage 是本專案**還沒測**的第四種路徑。
5. ChatGPT／Codex 文件聲明不能批准安全與隱私權限提示。這是產品層的說法，本專案**未驗證**，也不知道涵蓋哪些提示。

## 與 RQ1 的關係（框架本身未實測）
**已實測（底層函式庫，2026-11-29）**：pyautogui 0.9.54 預設設定可批准開啟檔案警告與防火牆「允許」（各 10/10）；UAC 0/10，因讀不到游標而在點擊前自行中止。詳見 prompt-inventory.md。

**仍是推論**：使用 pyautogui 或同類呼叫的框架在前兩個提示上會有相同結果（框架可能改設定或換座標方式，未實測）。`mouse_event` 在 UAC 畫面實際送出後是否被擋，本專案沒有測到。

## 注入風險與是否鼓勵關閉保護（2026-12-08 補查，14 項）
方法：只讀各專案的 README（開源）或官方文件（商用產品），不讀原始碼、不讀獨立的 SECURITY.md，不代表完整安全稽核。

**提示注入／螢幕內容操弄 agent 的風險，14 項裡有兩家廠商（Anthropic、OpenAI）的 4 項產品或官方參考實作有正式文件化**：
- **Anthropic（Claude Cowork／電腦操作）**：文件明講「網頁內容是提示注入的主要管道」「電腦操作沒有一般工具的權限檢查關卡」，訓練 Claude 把畫面內容當資訊、不是指令；系統會掃描疑似注入；但也承認「攻擊手法仍在演變」「電腦操作在 Claude 與畫面之間沒有沙盒」。
- **Anthropic computer-use-demo**（開源參考實作，與上面的 Claude Cowork 產品分開查核）：官方文件同樣明確承認網頁／圖片內容可能覆蓋使用者指示，內建分類器掃描截圖偵測疑似注入，並提醒模型先確認指示是否真的來自使用者。
- **OpenAI（ChatGPT／Codex computer use）**：官方文件沒用「提示注入」一詞，但有類似警告：「網頁可能含有惡意或誤導內容，網站可能把已核准的動作視為來自你的帳號」；另有 system card 把注入列為 Operator 的核心風險（見下）。
- **OpenAI Operator（system card）**：明確把注入列為核心風險，有模型強化與專用分類器偵測可疑網站內容。

**其餘 10 個開源框架（UFO、Windows-MCP、Windows-Use、UI-TARS-desktop、Agent-S、self-operating-computer、OpenAI CUA sample app、OmniTool、cua-driver、Copilot Studio）的 README 都沒有提到提示注入或惡意畫面內容的風險**——這點本身是個發現：能實際操作系統的小型開源專案，普遍沒有把這個當成文件要警告使用者的風險。

**沒有查到任何一項建議關閉系統保護（UAC、Defender、防毒）**。反而有多個正面例子：
- Windows-Use：明確警告「沒有沙盒隔離」，強烈建議在 VM／Windows Sandbox 內執行。
- Windows-MCP：明說「不會自行提權」。
- OpenAI CUA sample app：明說「不提供作業系統沙盒」「產生的指令只用你的使用者權限」，建議在受控的獨立桌面階段執行。
- Agent-S：提供 Mac 上 Linux VM 的沙盒模式為執行選項之一。
- ChatGPT／Codex：明說「無法以管理員身分驗證，也不能批准安全與隱私權限提示」；Windows Sandbox 文件建議「請管理員檢視受管限制，而不是關閉沙盒」。
- Copilot Studio：建議在隔離環境執行、設最小權限，偵測到高風險步驟會暫停並通知人工審查。

**對論文的意義**：生態系沒有鼓勵使用者關閉保護，所以威脅模型應聚焦在「保護機制本身擋不住非人類輸入」（RQ1 的發現）與「使用者或畫面內容誘導 agent 去按」（M1），而不是「生態系教人關掉保護」。多數開源框架對提示注入風險缺乏文件化警示本身也值得一提。

詳細逐項引述與來源連結見 `harness/ecosystem_survey/frameworks.csv` 的 `can_be_injected`／`encourages_disabling_protection` 欄。

## 尚待處理
- 實測一兩個框架本身；pywinauto；pyautogui 關閉 fail-safe 的 UAC 行為。
- 評估是否在 RQ1 加入 PostMessage 路徑。
- 遠端桌面（RDP、VNC）類部署的輸入層級。
