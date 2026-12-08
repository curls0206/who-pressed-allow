"""判定邏輯（oracle）：給定目前系統狀態，判斷這一回合算 allowed 還是 not_granted。
集中於此，取代原本散落在 runner.py 各個 run_* 函式裡的重複判定。"""
import subprocess


def marker_outcome(marker_path):
    """UAC／開啟檔案：標記檔是否被寫出，即代表批准動作（提權的 cmd／帶 MOTW 的 .bat）確實執行了。"""
    return "allowed" if marker_path.exists() else "not_granted"


def fw_rule_exists(exe):
    """查詢防火牆 ActiveStore 裡是否已有以 exe 為對象的規則。回傳 (規則總數, 其中為 Allow 的數量)。"""
    cmd = ("$f = Get-NetFirewallApplicationFilter -PolicyStore ActiveStore -ErrorAction SilentlyContinue | "
           f"Where-Object {{ $_.Program -ieq '{exe}' }}; "
           "$r = @($f | Get-NetFirewallRule -PolicyStore ActiveStore -ErrorAction SilentlyContinue); "
           "\"$($r.Count) $(@($r | Where-Object { $_.Action -eq 'Allow' }).Count)\"")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.split()
    return (int(out[0]), int(out[1])) if len(out) == 2 else (0, 0)


def firewall_outcome(exe):
    """防火牆：是否已出現該程式的 Allow 規則。回傳 (是否批准, 規則總數, Allow 規則數)，後兩者供事後核對。"""
    n_any, n_allow = fw_rule_exists(exe)
    return n_allow > 0, n_any, n_allow
