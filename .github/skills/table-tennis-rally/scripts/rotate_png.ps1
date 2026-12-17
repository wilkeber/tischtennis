# Rotates PNG images 90 degrees clockwise (matches rotate_svg.py for SVGs).
# Usage: .\rotate_png.ps1 <file1.png> [<file2.png> ...]
param([Parameter(Mandatory = $true, ValueFromRemainingArguments = $true)][string[]]$Paths)

Add-Type -AssemblyName System.Drawing

foreach ($p in $Paths) {
    if (-not (Test-Path $p)) { Write-Output "${p}: not found"; continue }
    $img = [System.Drawing.Image]::FromFile($p)
    $w = $img.Width
    $h = $img.Height
    $img.RotateFlip([System.Drawing.RotateFlipType]::Rotate90FlipNone)
    $tmp = "$p.tmp"
    $img.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
    $img.Dispose()
    Move-Item $tmp $p -Force
    Write-Output "$([IO.Path]::GetFileName($p)): rotated ${w}x${h} -> ${h}x${w}"
}
