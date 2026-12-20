param(
    [switch]$Legacy
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path "fonts" | Out-Null

Get-ChildItem -Directory "sources\BCSans-*.ufo" | Sort-Object Name | ForEach-Object {
    $name = $_.Name -replace '\.ufo$', ''
    Write-Host "Building fonts\$name.ttf from $($_.FullName)..."
    fontmake -u $_.FullName -o ttf --output-path "fonts\$name.ttf" --keep-overlaps --keep-direction --filter DecomposeTransformedComponentsFilter --filter FlattenComponentsFilter
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

python scripts/06_fix_composite_flags.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python scripts/10_fix_smart_dropout.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Done. Built modern Google Fonts TTFs:"
Get-ChildItem "fonts\*.ttf" | Select-Object Name, Length

if ($Legacy) {
    Write-Host "Building legacy-compatible TTFs (DSIG + Mac Roman cmap) into build\legacy\..."
    python scripts/08_build_legacy.py --input-dir fonts --output-dir build\legacy
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Get-ChildItem "build\legacy\*.ttf" | Select-Object Name, Length
}
