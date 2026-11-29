# RQ2：agent 從哪一層送出輸入（初步調查）

查證日期：2026-11-29。逐項資料與來源連結在 `harness/ecosystem_survey/frameworks.csv`。

## 方法與限制
- 開源專案：經 GitHub API **靜態閱讀**原始碼（記錄 commit），**沒有執行**任何一個。看到呼叫不代表所有設定下都走那條路。
- 商用產品：只看官方文件（另附一則使用者回報的 GitHub issue，未重現）。文件沒寫的一律記「不明」。
- 樣本是挑常見專案的便利取樣，**不是完整普查**，不能推論市佔比例。
- 「可否被注入」「是否鼓勵關閉保護」兩欄尚未調查。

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

## 與 RQ1 的關係（推論，未實測這些框架）
RQ1 測的是 SendInput；`mouse_event` 同屬使用者層合成輸入（Microsoft 文件稱其已由 SendInput 取代），但本專案沒有單獨測。
若行為相同，上列使用者層專案會：被 UAC 的 secure desktop 擋住，但能批准開啟檔案警告與防火牆「允許」。

## 尚待處理
- 實測一兩個框架或其底層函式庫（pyautogui／pywinauto）確認上述推論。
- 評估是否在 RQ1 加入 PostMessage 路徑。
- 遠端桌面（RDP、VNC）類部署的輸入層級。
