# policy

提示分級規則與委託授權格式 (H/C/D)，見 DESIGN.md §5.2。M4 MVP 已實作。

`PolicyCatalog.Classify(DialogKind)`：UAC 同意＝H、開啟檔案安全性警告（MOTW）＝H、
防火牆允許＝C；清單外一律預設 H。分級理由寫在 `PromptPolicy.cs` 註解，完整說明見
`docs/presence-design.md`。
