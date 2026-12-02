# Build the canonical arXiv manuscript and report errors + layout warnings.
# Usage: pwsh -File reports/latex_audit/scripts/build_paper.ps1
$ErrorActionPreference = 'Continue'
$miktex = "C:\Users\liq08\AppData\Local\Programs\MiKTeX\miktex\bin\x64"
$env:PATH = "$miktex;$env:PATH"

$paperDir = Join-Path $PSScriptRoot '..\..\..\papers\readkv_v2_arxiv' | Resolve-Path
Push-Location $paperDir
try {
    pdflatex -interaction=nonstopmode -halt-on-error main.tex *> build_pass1.txt
    $rc1 = $LASTEXITCODE
    if ($rc1 -ne 0) {
        Write-Host "PASS1 FAILED (rc=$rc1)"
        Select-String -Path main.log -Pattern '^!|^l\.[0-9]+' | Select-Object -First 25 | ForEach-Object { $_.Line }
        return
    }
    if (Test-Path main.aux) { bibtex main *> build_bibtex.txt }
    pdflatex -interaction=nonstopmode -halt-on-error main.tex *> build_pass2.txt
    pdflatex -interaction=nonstopmode -halt-on-error main.tex *> build_pass3.txt
    Write-Host ("PASS3 rc=" + $LASTEXITCODE)

    $log = Get-Content main.log
    $over = $log | Select-String -Pattern 'Overfull \\hbox'
    $underV = $log | Select-String -Pattern 'Underfull \\vbox'
    $pages = ($log | Select-String -Pattern 'Output written on .*\((\d+) pages').Matches.Groups[1].Value
    Write-Host ("pages=" + $pages + "  overfull_hbox=" + $over.Count + "  underfull_vbox=" + $underV.Count)
    if ($over.Count -gt 0) {
        Write-Host "--- overfull boxes (worst first) ---"
        $over | ForEach-Object { $_.Line } | Select-Object -First 40
    }
    $warn = $log | Select-String -Pattern 'LaTeX Warning: Reference|Citation .* undefined|Package .* Warning'
    if ($warn) { Write-Host "--- warnings ---"; $warn | Select-Object -First 15 | ForEach-Object { $_.Line } }
    Get-Item main.pdf | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize
}
finally { Pop-Location }
