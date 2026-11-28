# 維護清單：做完事情後要更新哪些檔案

用途：每完成一類工作，照下表更新對應文件，再提交 git。Claude 與使用者都以此為準。
**原則**：不主動改 `DESIGN.md`，除非使用者明說要改（使用者曾因未經同意的修改要求還原）。

## 一、做完什麼 → 改哪裡

| 做完的事 | 必須更新 | 視情況更新 |
|---|---|---|
| 跑完一批實驗並取回結果 | 1. 檢查有效性，作廢的移入 `eval/results/invalid/` 並在其 README 寫原因；探索性的移入 `exploratory/`<br>2. `docs/prompt-inventory.md`（結果表、小結表） | `docs/how-to-run.md` 第 4 節的有效檔案清單；`DESIGN.md` §0 進度（需使用者同意） |
| 新增或修改提示場景、座標 | `harness/scenarios/*.yaml`；`docs/how-to-run.md` 第 2 節指令表 | `docs/prompt-inventory.md` |
| 修改 `runner.py`／agent／輸入路徑 | `docs/how-to-run.md`（指令與判定方式） | 重新 `vm/copy-harness.ps1`；若要永久進 VM，重拍 baseline |
| 新增輸入路徑（UIA、VM 層等） | `docs/how-to-run.md`；`docs/prompt-inventory.md` 的小結表加一欄 | `docs/threat-model.md` |
| 改動 VM 環境（裝軟體、改設定、重拍 baseline） | `vm/baseline-snapshot.md`（快照版本與日期、環境表）、`vm/reset.ps1` 若流程改變 | `docs/how-to-run.md` 第 0 節 |
| 發現新現象（例如斷網才有警告） | `docs/prompt-inventory.md` 的「條件發現」；`vm/baseline-snapshot.md` 的重要發現 | `DESIGN.md`（需同意） |
| 新增相關論文或改寫差異化論述 | `docs/related-work.md` | `DESIGN.md`（需同意） |
| 設計或範圍決定改變 | `DESIGN.md`（需使用者明說）、`docs/threat-model.md` | `docs/experiment-protocol.md` |
| 寫論文內容 | `paper/` | |

## 二、每次工作結束前的檢查
1. 新結果檔是否已分到根目錄／`exploratory/`／`invalid/`？
2. 文件裡的次數、比例、信賴區間是否與正式資料一致？
3. 日期、快照版本、build 號是否與實際一致？
4. 是否有「未驗證」的說法被寫成確定？（例如機制猜測）
5. `git status` 是否乾淨；若有改動就提交。

## 三、git 基本用法（本專案）
儲存庫在最上層資料夾（含 `DESIGN.md` 與 `who-pressed-allow/`）。論文 PDF 已被 `.gitignore` 排除。

```powershell
cd "C:\Users\s2720\Downloads\Who Pressed 'Allow' Measuring and Restoring Human-Presence Guarantees of Security-Critical UI in the Era of Computer-Use Agents"
git status
```
查看哪些檔案有改動。

```powershell
git add -A
git commit -m "一句話說明做了什麼"
```
把目前所有改動存成一個版本。訊息寫「做了什麼」，例如「加入防火牆實驗結果」。

```powershell
git log --oneline
```
看版本歷史。

```powershell
git diff
```
看尚未提交的改動內容。

```powershell
git restore <檔案路徑>
```
把某個檔案還原成上次提交的樣子（會丟掉該檔未提交的改動，使用前先確認）。

注意：
- 提交只存在這台電腦；要備份到 GitHub 需另外 `git push`（遠端為私人儲存庫 `curls0206/who-pressed-allow`）。改為公開前須先清理個人資訊（含提交歷史）。
- 不要提交密碼、API key、Get-Credential 輸入內容；API key 之後用環境變數。
- 提交的作者資料用 `git config user.name`／`user.email` 設定；早期幾筆提交是佔位值。
- 建議節奏：每完成「一批實驗＋文件更新」就提交一次。
