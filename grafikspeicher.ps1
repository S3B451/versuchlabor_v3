# Vor dem Messlauf im zweiten Terminal starten, zum Beispiel mit .\grafikspeicher.ps1 vergleich01
param(
    [Parameter(Mandatory)]
    # Der Planname ist ein einzelner Ordnername.
    [ValidatePattern('^[\w-][\w .-]*$')]
    [string]$Plan
)

# 1. Der Laufordner liegt neben diesem Skript, auch beim Start aus einem anderen Ordner.
$ordner = Join-Path $PSScriptRoot "laeufe/$Plan"
New-Item -ItemType Directory -Path $ordner -Force -ErrorAction Stop | Out-Null
$start = Get-Date -Format "yyyyMMdd_HHmmss_fff"
$datei = Join-Path $ordner "gpu_$start.csv"

# 2. nvidia-smi liefert Ortszeit, belegten Speicher und Gesamtspeicher in MiB als CSV.
Write-Host "GPU 0 | Intervall 100 ms | Beenden mit Strg+C"
Write-Host "Speicherwerte werden in $datei gespeichert."
# Mit --filename blieben kurze Aufnahmen leer. -NoClobber verhindert das Ueberschreiben.
nvidia-smi --id=0 --query-gpu=timestamp,memory.used,memory.total --format=csv,noheader,nounits --loop-ms=100 |
    Out-File -LiteralPath $datei -Encoding ascii -NoClobber -ErrorAction Stop
