$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path "fonts" | Out-Null

Get-ChildItem -Directory "sources\BCSans-*.ufo" | Sort-Object Name | ForEach-Object {
    $name = $_.Name -replace '\.ufo$', ''
    Write-Host "Building fonts\$name.ttf from $($_.FullName)..."
    fontmake -u $_.FullName -o ttf --output-path "fonts\$name.ttf" --keep-overlaps --keep-direction
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

python scripts/06_fix_composite_flags.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Done. Built fonts:"
Get-ChildItem "fonts\*.ttf" | Select-Object Name, Length
