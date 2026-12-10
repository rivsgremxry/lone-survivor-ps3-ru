param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$textureRoot = Join-Path $ProjectRoot 'NPEB01424/USRDIR/data/textures'
$previewRoot = Join-Path $ProjectRoot 'localization/atlas_preview'
$pairs = @(
    @{ Preview = 'map_atlas_ru-0.png'; Texture = 'map_atlas_eng-0.tex' },
    @{ Preview = 'splash2_atlas_ru_ps3-0.png'; Texture = 'splash2_atlas_eng_ps3-0.tex' },
    @{ Preview = 'postlighting_atlas_ru_ps3-0.png'; Texture = 'postlighting_atlas_eng_ps3-0.tex' },
    @{ Preview = 'splash_atlas_ru_ps3-0.jpeg'; Texture = 'splash_atlas_eng_ps3-0.tex' }
)

foreach ($pair in $pairs) {
    $previewPath = Join-Path $previewRoot $pair.Preview
    $texturePath = Join-Path $textureRoot $pair.Texture
    if (-not (Test-Path -LiteralPath $previewPath)) { throw "Missing preview: $previewPath" }
    if (-not (Test-Path -LiteralPath $texturePath)) { throw "Missing game texture: $texturePath" }

    $bytes = [System.IO.File]::ReadAllBytes($texturePath)
    if ($bytes.Length -lt 47 -or
        [System.Text.Encoding]::ASCII.GetString($bytes, 0, 4) -ne '0GMI' -or
        [System.Text.Encoding]::ASCII.GetString($bytes, $bytes.Length - 35, 4) -ne 'RXET') {
        throw "Unsupported texture container: $texturePath"
    }

    $footer = $bytes.Length - 23
    $width = [System.Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($bytes, $footer))
    $height = [System.Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($bytes, $footer + 4))
    if ($bytes.Length -ne (12 + $width * $height * 4 + 35)) {
        throw "Unexpected pixel data size: $texturePath"
    }

    $source = [System.Drawing.Image]::FromFile($previewPath)
    $scaled = New-Object System.Drawing.Bitmap($width, $height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    try {
        $scaleX = $source.Width / $width
        $scaleY = $source.Height / $height
        if ([Math]::Abs($scaleX - $scaleY) -gt 0.001 -or $scaleX -lt 1.0) {
            throw "Preview scale is not a consistent downscale for $($pair.Preview): $($source.Width)x$($source.Height) to ${width}x${height}"
        }
        $graphics = [System.Drawing.Graphics]::FromImage($scaled)
        try {
            $graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
            $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
            $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
            $graphics.DrawImage($source, [System.Drawing.Rectangle]::new(0, 0, $width, $height))
        }
        finally { $graphics.Dispose() }

        $backupPath = "$texturePath.before_atlas_preview"
        if (-not (Test-Path -LiteralPath $backupPath)) {
            [System.IO.File]::Copy($texturePath, $backupPath)
        }

        $offset = 12
        for ($y = 0; $y -lt $height; $y++) {
            for ($x = 0; $x -lt $width; $x++) {
                $pixel = $scaled.GetPixel($x, $y)
                $bytes[$offset] = $pixel.R
                $bytes[$offset + 1] = $pixel.G
                $bytes[$offset + 2] = $pixel.B
                $bytes[$offset + 3] = $pixel.A
                $offset += 4
            }
        }
        [System.IO.File]::WriteAllBytes($texturePath, $bytes)
        Write-Host "$($pair.Preview) -> $($pair.Texture) (${width}x${height}); backup: $([System.IO.Path]::GetFileName($backupPath))"
    }
    finally {
        $source.Dispose()
        $scaled.Dispose()
    }
}
