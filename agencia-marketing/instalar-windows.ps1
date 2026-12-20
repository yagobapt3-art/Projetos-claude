# Instalador da agência de marketing no Windows 10/11
# Uso (PowerShell, dentro da pasta agencia-marketing):
#   powershell -ExecutionPolicy Bypass -File .\instalar-windows.ps1
# Só instala ferramentas gratuitas. Não pede nem lê chaves. Pode rodar de novo sem problema.

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Raiz
$Falhas = @()

function Passo($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Ok($t) { Write-Host "  OK  $t" -ForegroundColor Green }
function Aviso($t) { Write-Host "  !!  $t" -ForegroundColor Yellow; $script:Falhas += $t }

function Atualizar-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

function Tem($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

function Winget-Instalar($id, $cmd, $nome) {
    if ($cmd -and (Tem $cmd)) { Ok "$nome já instalado"; return }
    Write-Host "  ... instalando $nome ($id)"
    winget install --id $id -e --accept-source-agreements --accept-package-agreements --silent | Out-Host
    Atualizar-Path
    if ($cmd -and -not (Tem $cmd)) { Aviso "$nome instalado, mas '$cmd' ainda não está no PATH. Feche e abra o PowerShell e rode este script de novo." }
    else { Ok "$nome" }
}

Passo "1. Conferindo o winget"
if (-not (Tem "winget")) {
    Write-Host "O winget não existe neste Windows. Instale o 'Instalador de Aplicativo' pela Microsoft Store e rode de novo." -ForegroundColor Red
    exit 1
}
Ok "winget"

Passo "2. Programas do sistema"
# Python: o "python" da pasta WindowsApps é só um atalho da Microsoft Store, não serve.
function Achar-Python312 {
    if (Tem "py") {
        try { $p = (& py -3.12 -c "import sys; print(sys.executable)" 2>$null); if ($LASTEXITCODE -eq 0 -and $p) { return $p.Trim() } } catch { }
    }
    foreach ($c in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "$env:ProgramFiles\Python312\python.exe")) {
        if (Test-Path $c) { return $c }
    }
    return $null
}
$Python312 = Achar-Python312
if (-not $Python312) {
    Write-Host "  ... instalando Python 3.12 (Python.Python.3.12)"
    winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements --silent | Out-Host
    Atualizar-Path
    $Python312 = Achar-Python312
}
if ($Python312) { Ok "Python 3.12 em $Python312" }
else { Write-Host "Python 3.12 não foi encontrado depois da instalação. Feche e abra o PowerShell e rode de novo." -ForegroundColor Red; exit 1 }

# Node: precisa da versão 22 ou mais nova (HyperFrames e Claude Code).
$NodeMaior = 0
if (Tem "node") { $NodeMaior = [int]((node --version).TrimStart("v").Split(".")[0]) }
if ($NodeMaior -ge 22) { Ok "Node.js $(node --version) já instalado" }
else {
    Write-Host "  ... instalando/atualizando Node.js LTS (havia: v$NodeMaior)"
    winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements --silent | Out-Host
    if ($LASTEXITCODE -ne 0) { winget upgrade --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements --silent | Out-Host }
    Atualizar-Path
    if ((Tem "node") -and ([int]((node --version).TrimStart("v").Split(".")[0]) -ge 22)) { Ok "Node.js $(node --version)" }
    else { Aviso "Node.js continua abaixo da versão 22. Desinstale o Node antigo em Configurações > Aplicativos e rode de novo." }
}
Winget-Instalar "Git.Git" "git" "Git"
Winget-Instalar "Gyan.FFmpeg" "ffmpeg" "FFmpeg"
Winget-Instalar "UB-Mannheim.TesseractOCR" $null "Tesseract OCR"

# Tesseract: o instalador não põe no PATH nem traz o português.
$TessDir = Join-Path $env:ProgramFiles "Tesseract-OCR"
if (Test-Path (Join-Path $TessDir "tesseract.exe")) {
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -notlike "*Tesseract-OCR*") {
        [Environment]::SetEnvironmentVariable("Path", "$userPath;$TessDir", "User")
        Atualizar-Path
    }
    $TessData = Join-Path $TessDir "tessdata"
    foreach ($lang in @("por", "spa")) {
        $dest = Join-Path $TessData "$lang.traineddata"
        if (Test-Path $dest) { continue }
        $url = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/$lang.traineddata"
        try { Invoke-WebRequest $url -OutFile $dest -UseBasicParsing; Ok "idioma $lang do Tesseract" }
        catch {
            # Sem permissão em Arquivos de Programas: usa uma cópia do tessdata na pasta do usuário.
            $Local = Join-Path $env:LOCALAPPDATA "tessdata"
            if (-not (Test-Path $Local)) { Copy-Item $TessData $Local -Recurse }
            Invoke-WebRequest $url -OutFile (Join-Path $Local "$lang.traineddata") -UseBasicParsing
            [Environment]::SetEnvironmentVariable("TESSDATA_PREFIX", $Local, "User")
            $env:TESSDATA_PREFIX = $Local
            Ok "idioma $lang do Tesseract (em $Local)"
        }
    }
} else { Aviso "Tesseract não encontrado em $TessDir" }

Passo "3. Claude Code e HyperFrames (npm)"
if (-not (Tem "claude")) { npm install -g @anthropic-ai/claude-code | Out-Host; Atualizar-Path }
if (Tem "claude") { Ok ("Claude Code " + (claude --version)) } else { Aviso "Claude Code não instalou" }
npm install -g hyperframes@0.10.57 | Out-Host
Atualizar-Path
if (Tem "hyperframes") {
    hyperframes browser ensure | Out-Host
    Ok "HyperFrames"
} else { Aviso "HyperFrames não instalou" }

Passo "4. Ambiente Python da agência (.venv)"
if (-not (Test-Path ".venv\Scripts\python.exe")) { & $Python312 -m venv .venv }
$Py = Join-Path $Raiz ".venv\Scripts\python.exe"
& $Py -m pip install --upgrade pip | Out-Host
& $Py -m pip install -r requirements.txt | Out-Host
if ($LASTEXITCODE -ne 0) { Aviso "pip install falhou" } else { Ok "dependências Python" }

Passo "5. Modelo do Whisper (small, ~500 MB, uma vez só)"
& $Py -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8'); print('modelo pronto')"
if ($LASTEXITCODE -ne 0) { Aviso "download do modelo do Whisper falhou (tente de novo com internet estável)" }

Passo "6. Arquivo de chaves"
if (-not (Test-Path ".env")) {
    Copy-Item "config\.env.example" ".env"
    Ok ".env criado a partir do modelo. Preencha só as chaves dos serviços que for usar (abra com o Bloco de Notas)."
} else { Ok ".env já existe (não mexi)" }

if (-not (Test-Path ".operacao-ativa")) { & $Py scripts\operacao.py ativar lumi-studio }

Passo "7. Testes"
& $Py tests\validar_estrutura.py
& $Py scripts\checar_ambiente.py
& $Py tests\testar_tudo.py --rapido
if ($LASTEXITCODE -ne 0) { Aviso "algum teste falhou: veja acima" }

Passo "Resumo"
if ($Falhas.Count -eq 0) { Write-Host "Tudo instalado e testado." -ForegroundColor Green }
else { Write-Host "Pendências:" -ForegroundColor Yellow; $Falhas | ForEach-Object { Write-Host " - $_" } }
Write-Host @"

Próximos passos:
 1. Nesta pasta, rode:  claude
    Faça login e ACEITE a pergunta 'Do you trust the files in this folder?' (sem isso as permissões da agência não valem).
 2. Dentro do Claude Code: /mcp  ->  meta-ads  ->  Authenticate  (login com o Facebook).
 3. Teste: /status
"@
