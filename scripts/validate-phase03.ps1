param([ValidateSet('host','core','filevault','wifi','desktop','desktop-wifi','usb','backup')][string]$Stage='host')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Push-Location $root
try {
    $python=Join-Path $root '.venv/Scripts/python.exe'
    if ($Stage -eq 'host') { & $python -m pytest tests -q --junitxml=data/phase03/host-tests.xml }
    elseif ($Stage -eq 'core') { & $python tools/regress_core03.py --cycles 30 --soak 180 }
    else {
        $targets=@{filevault='validate_filevault.py';wifi='validate_vault_wifi.py';desktop='validate_vault_desktop.py';'desktop-wifi'='validate_desktop_wireless.py';usb='validate_vault_final.py';backup='validate_final_backup.py'}
        & $python (Join-Path 'tools' $targets[$Stage])
    }
    if ($LASTEXITCODE) { throw "Phase 0.3 $Stage validation failed; inspect data/phase03" }
}
finally { Pop-Location }
