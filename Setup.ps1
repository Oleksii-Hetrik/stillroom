param([Parameter(Mandatory=$true)][string]$Portable, [switch]$Download, [switch]$InstallBridge)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$portablePath = (Resolve-Path -LiteralPath $Portable).Path
if (!(Test-Path "$portablePath\ComfyUI\main.py") -or !(Test-Path "$portablePath\python_embeded\python.exe")) { throw 'Select the Windows portable root containing ComfyUI and python_embeded.' }
$uv = '.\.tools\bin\uv.exe'
if (!(Test-Path $uv)) {
    py -m pip install --target .tools uv==0.13.14
    if ($LASTEXITCODE) {throw 'uv installation failed'}
}
function Invoke-ReaderCommand {
    param([string]$Program, [string[]]$Parameters)
    & $Program @Parameters
    if ($LASTEXITCODE) { throw "Failed running $Program $Parameters" }
}
@{portable=$portablePath} | ConvertTo-Json | Set-Content -Encoding utf8 local.json
foreach ($envDir in @('.venv','.expressive')) {
    if (!(Test-Path "$envDir\Scripts\python.exe")) {
        Invoke-ReaderCommand $uv @('venv','--python','3.12',$envDir)
    }
}
$readerPython = '.\.venv\Scripts\python.exe'
$designPython = '.\.expressive\Scripts\python.exe'
Invoke-ReaderCommand $uv @('pip','install','--python',$readerPython,'-r','requirements.lock')
Invoke-ReaderCommand $uv @('pip','install','--python',$designPython,'torch==2.8.0+cu128','torchaudio==2.8.0+cu128','--index-url','https://download.pytorch.org/whl/cu128')
Invoke-ReaderCommand $uv @('pip','install','--python',$designPython,'-r','expressive.lock')
Invoke-ReaderCommand "$portablePath\python_embeded\python.exe" @('-s','-c','import torch, torchvision; from transformers import AutoProcessor, Qwen3VLForConditionalGeneration; assert torch.cuda.is_available()')
$modelArgs = @('-m','tools.models')
if ($Download) { $modelArgs += '--download' }
Invoke-ReaderCommand $readerPython $modelArgs
if ($InstallBridge) { Invoke-ReaderCommand $readerPython @('-m','tools.workflows','--install') }
