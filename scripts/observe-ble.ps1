param([int]$Seconds = 20)
$ErrorActionPreference = 'Stop'
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $framework = 'C:\Program Files (x86)\Reference Assemblies\Microsoft\Framework\.NETFramework\v4.8'
    $references = @(
        "$env:windir\System32\WinMetadata\Windows.Devices.winmd",
        "$env:windir\System32\WinMetadata\Windows.Foundation.winmd",
        "$env:windir\System32\WinMetadata\Windows.Storage.winmd",
        "$framework\Facades\System.Runtime.dll",
        "$framework\Facades\System.Runtime.InteropServices.WindowsRuntime.dll"
    )
    # CodeDOM passes WinMD references directly to the C# compiler. Add-Type
    # attempts Assembly.LoadFrom on WinMD metadata and cannot load it that way.
    $provider = New-Object Microsoft.CSharp.CSharpCodeProvider
    $parameters = New-Object System.CodeDom.Compiler.CompilerParameters
    $parameters.GenerateInMemory = $true
    $parameters.CompilerOptions = '/nostdlib+'
    $references += @("$framework\mscorlib.dll", "$framework\System.dll", "$framework\System.Core.dll")
    foreach ($reference in $references) { $parameters.ReferencedAssemblies.Add($reference) | Out-Null }
    $compiled = $provider.CompileAssemblyFromSource($parameters, (Get-Content (Join-Path $PSScriptRoot 'observe_ble.cs') -Raw))
    if ($compiled.Errors.HasErrors) { throw (($compiled.Errors | ForEach-Object { $_.ToString() }) -join '; ') }
    $assembly = $compiled.CompiledAssembly
    [ESPBLEObserver]::Start()
    $deadline = [DateTime]::UtcNow.AddSeconds($Seconds)
    $found = $false
    while ([DateTime]::UtcNow -lt $deadline) {
        if ([ESPBLEObserver]::Result) { $found = $true; break }
        if ([ESPBLEObserver]::Aborted()) { throw 'Windows BLE watcher aborted; adapter/radio or permissions unavailable' }
        Start-Sleep -Milliseconds 100
    }
    if ($found) { [ESPBLEObserver]::Result }
    else { @{status='blocked';name='external_ble_reception';detail='No matching advertisement received within the finite observation window'} | ConvertTo-Json -Compress }
} catch {
    @{status='blocked';name='external_ble_reception';detail=$_.Exception.Message} | ConvertTo-Json -Compress
} finally {
    if ('ESPBLEObserver' -as [type]) { [ESPBLEObserver]::Stop() }
}
