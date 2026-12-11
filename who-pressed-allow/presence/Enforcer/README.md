# Enforcer

依 policy 分級（H/C/D）決定放行、拒絕或升級確認。M4 MVP 已實作。

`PromptEnforcer.Decide(PromptPolicy, ProvenanceSignal?)`：H 一律 Escalate（MVP 沒有
實作頻外確認通道，等同阻擋）；C／D 放行並記錄。輸入來源訊號只被記錄，不影響
放行/擋下的判定——理由見 `docs/presence-design.md`「已知限制」。
