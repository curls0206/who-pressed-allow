using System.Text.Json;

namespace Presence.Audit;

/// <summary>
/// 把 <see cref="AuditEvent"/> 以一行一筆 JSON（JSONL）附加寫入檔案。
/// 多個呼叫端可能同時寫入（DialogWatcher 主迴圈＋背景的 UAC 輪詢），用鎖保證單筆寫入不交錯。
/// </summary>
public sealed class JsonlAuditLogger : IDisposable
{
    private static readonly JsonSerializerOptions SerializerOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
    };

    private readonly object _writeLock = new();
    private readonly StreamWriter _writer;

    public string Path { get; }

    public JsonlAuditLogger(string path)
    {
        Path = path;
        var dir = System.IO.Path.GetDirectoryName(path);
        if (!string.IsNullOrEmpty(dir))
        {
            Directory.CreateDirectory(dir);
        }

        _writer = new StreamWriter(new FileStream(path, FileMode.Append, FileAccess.Write, FileShare.Read))
        {
            AutoFlush = true,
        };
    }

    public void Record(AuditEvent evt)
    {
        var line = JsonSerializer.Serialize(evt, SerializerOptions);
        lock (_writeLock)
        {
            _writer.WriteLine(line);
        }
    }

    public void Dispose() => _writer.Dispose();
}
