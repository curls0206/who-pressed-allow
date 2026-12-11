# AuditLog

結構化 JSONL 稽核日誌（誰按的、依據、判定）。M4 MVP 已實作。

`JsonlAuditLogger.Record(AuditEvent)`：每筆判定寫一行 JSON，欄位 schema 見
`docs/presence-design.md`「AuditLog：JSONL 格式」一節。
