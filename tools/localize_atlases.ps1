param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$textureRoot = Join-Path $ProjectRoot 'NPEB01424/USRDIR/data/textures'

function Read-GameTexture([string]$Path) {
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    if ([System.Text.Encoding]::ASCII.GetString($bytes, 0, 4) -ne '0GMI' -or
        [System.Text.Encoding]::ASCII.GetString($bytes, $bytes.Length - 35, 4) -ne 'RXET') {
        throw "Unsupported texture container: $Path"
    }
    $footer = $bytes.Length - 23
    $width = [System.Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($bytes, $footer))
    $height = [System.Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($bytes, $footer + 4))
    $pixelLength = $width * $height * 4
    if ($bytes.Length -ne (12 + $pixelLength + 35)) {
        throw "Unexpected pixel data size: $Path"
    }
    $bitmap = New-Object System.Drawing.Bitmap($width, $height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $offset = 12
    for ($y = 0; $y -lt $height; $y++) {
        for ($x = 0; $x -lt $width; $x++) {
            $r = $bytes[$offset]; $g = $bytes[$offset + 1]; $b = $bytes[$offset + 2]; $a = $bytes[$offset + 3]
            $bitmap.SetPixel($x, $y, [System.Drawing.Color]::FromArgb($a, $r, $g, $b))
            $offset += 4
        }
    }
    return @{ Bitmap = $bitmap; Bytes = $bytes; Width = $width; Height = $height }
}

function Write-GameTexture($Texture, [string]$Path) {
    $bytes = $Texture.Bytes
    $offset = 12
    for ($y = 0; $y -lt $Texture.Height; $y++) {
        for ($x = 0; $x -lt $Texture.Width; $x++) {
            $pixel = $Texture.Bitmap.GetPixel($x, $y)
            $bytes[$offset] = $pixel.R; $bytes[$offset + 1] = $pixel.G
            $bytes[$offset + 2] = $pixel.B; $bytes[$offset + 3] = $pixel.A
            $offset += 4
        }
    }
    [System.IO.File]::WriteAllBytes($Path, $bytes)
    $Texture.Bitmap.Dispose()
}

function New-TextBrush([System.Drawing.Color]$Color) {
    return New-Object System.Drawing.SolidBrush($Color)
}

function Draw-Panel($Graphics, [int]$X, [int]$Y, [int]$Width, [int]$Height, [string[]]$Lines,
                    [float]$FontSize = 7, [string]$Color = '#F2F0E8', [float]$LineHeight = 1.15,
                    [string]$BackgroundColor = '#0C0E11') {
    $panel = [System.Drawing.Rectangle]::new($X, $Y, $Width, $Height)
    $background = New-Object System.Drawing.SolidBrush([System.Drawing.ColorTranslator]::FromHtml($BackgroundColor))
    $Graphics.FillRectangle($background, $panel)
    $background.Dispose()
    $fontStyle = [System.Drawing.FontStyle]::Italic -bor [System.Drawing.FontStyle]::Bold
    $font = New-Object System.Drawing.Font('Arial', $FontSize, $fontStyle, [System.Drawing.GraphicsUnit]::Pixel)
    $brush = New-TextBrush([System.Drawing.ColorTranslator]::FromHtml($Color))
    $format = New-Object System.Drawing.StringFormat
    $format.Alignment = [System.Drawing.StringAlignment]::Center
    $format.LineAlignment = [System.Drawing.StringAlignment]::Center
    $format.Trimming = [System.Drawing.StringTrimming]::EllipsisCharacter
    $lineSize = $FontSize * $LineHeight
    $blockHeight = $lineSize * $Lines.Count
    $top = $Y + [Math]::Max(0, ($Height - $blockHeight) / 2)
    for ($i = 0; $i -lt $Lines.Count; $i++) {
        $rect = [System.Drawing.RectangleF]::new([single]$X, [single]($top + $i * $lineSize), [single]$Width, [single]($lineSize + 1))
        $Graphics.DrawString($Lines[$i], $font, $brush, $rect, $format)
    }
    $format.Dispose(); $brush.Dispose(); $font.Dispose()
}

function Start-Graphics($Texture) {
    $graphics = [System.Drawing.Graphics]::FromImage($Texture.Bitmap)
    $graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::SingleBitPerPixelGridFit
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::None
    return $graphics
}

function Backup-Original([string]$Path) {
    $backup = "$Path.original"
    if (-not (Test-Path -LiteralPath $backup)) {
        Copy-Item -LiteralPath $Path -Destination $backup
    }
}

function Draw-SoftXIcon($Bitmap, [int]$X, [int]$Y) {
    $shadow = [System.Drawing.Color]::FromArgb(255, 4, 6, 8)
    $well = [System.Drawing.Color]::FromArgb(255, 20, 24, 27)
    $ring = [System.Drawing.Color]::FromArgb(255, 112, 121, 126)
    $cross = [System.Drawing.Color]::FromArgb(255, 158, 166, 170)
    for ($dy = -5; $dy -le 5; $dy++) {
        for ($dx = -5; $dx -le 5; $dx++) {
            $distance = $dx * $dx + $dy * $dy
            if (($dx - 1) * ($dx - 1) + ($dy - 1) * ($dy - 1) -le 36) {
                $Bitmap.SetPixel($X + $dx + 1, $Y + $dy + 1, $shadow)
            }
            if ($distance -gt 25) { continue }
            $color = $well
            if ($distance -ge 16) { $color = $ring }
            if ($distance -le 16 -and [Math]::Abs($dx) -eq [Math]::Abs($dy)) { $color = $cross }
            $Bitmap.SetPixel($X + $dx, $Y + $dy, $color)
        }
    }
}

# Map message sprite (0,0)-(160,90). Preserve the paper and replace the English lettering.
$mapPath = Join-Path $textureRoot 'map_atlas_eng-0.tex'
Backup-Original $mapPath
$map = Read-GameTexture "$mapPath.original"
$mapFrench = Read-GameTexture (Join-Path $textureRoot 'map_atlas_fre-0.tex')
$mapGerman = Read-GameTexture (Join-Path $textureRoot 'map_atlas_ger-0.tex')
for ($y = 0; $y -lt $map.Height; $y++) {
    for ($x = 0; $x -lt $map.Width; $x++) {
        $colors = @($map.Bitmap.GetPixel($x,$y), $mapFrench.Bitmap.GetPixel($x,$y), $mapGerman.Bitmap.GetPixel($x,$y))
        $channels = @('R','G','B','A'); $values = @{}
        foreach ($channel in $channels) {
            $v = @([int]$colors[0].$channel, [int]$colors[1].$channel, [int]$colors[2].$channel)
            [Array]::Sort($v)
            $values[$channel] = $v[1]
        }
        $map.Bitmap.SetPixel($x, $y, [System.Drawing.Color]::FromArgb($values.A, $values.R, $values.G, $values.B))
    }
}
$mapFrench.Bitmap.Dispose(); $mapGerman.Bitmap.Dispose()
$g = Start-Graphics $map
Draw-Panel $g 24 34 112 26 @('НЕТ КАРТЫ', 'ЭТОГО РАЙОНА') 9 '#A51F32' 1.0 '#B19C8F'
Draw-Panel $g 166 27 48 36 @('ДВОРЦОВОЕ', 'КРЫЛО', '2-Й ЭТАЖ') 6.5 '#38332D' 1.05 '#B19C8F'
Draw-Panel $g 443 27 43 36 @('ДВОРЦОВОЕ', 'КРЫЛО', '1-Й ЭТАЖ') 5.4 '#38332D' 1.05 '#B19C8F'
Draw-Panel $g 167 119 48 35 @('КАРТА', 'ГОРОДА') 7.5 '#38332D' 1.05 '#B19C8F'
$g.Dispose()
Write-GameTexture $map $mapPath

# Six tutorial cards are six 160x90 sprites in the same atlas. Keep their original frames.
$tutorialPath = Join-Path $textureRoot 'splash2_atlas_eng_ps3-0.tex'
Backup-Original $tutorialPath
$tutorial = Read-GameTexture "$tutorialPath.original"
$g = Start-Graphics $tutorial
$cards = @(
    @{ X=6;   Y=5;   W=148; H=78; F=9.0; L=@('ПЕРЕД НАЧАЛОМ…', '«РИТУАЛ»', 'РЕКОМЕНДУЕТСЯ') },
    @{ X=166; Y=5;   W=148; H=78; F=8.0; L=@('СНАЧАЛА', 'ДЛЯ ПОЛНОГО ПОГРУЖЕНИЯ', 'ИГРАЙТЕ В ТЁМНОЙ', 'ТИХОЙ КОМНАТЕ') },
    @{ X=326; Y=5;   W=148; H=78; F=9.0; L=@('ЗАТЕМ', 'ЗВУК ВАЖЕН ДЛЯ ИГРЫ', 'ИСПОЛЬЗУЙТЕ НАУШНИКИ') },
    @{ X=6;   Y=95;  W=148; H=78; F=7.4; L=@('ПОТОМ', 'ОТКЛЮЧИТЕ УВЕДОМЛЕНИЯ', 'О ТРОФЕЯХ В НАСТРОЙКАХ', 'ПЕРЕД ПЕРВЫМ ЗАПУСКОМ') },
    @{ X=166; Y=95;  W=148; H=78; F=7.2; L=@('НАКОНЕЦ', 'ПОСМОТРИТЕ, ЧТО ВАС ЖДЁТ', 'ВЫБЕРИТЕ «НАЧАТЬ»', 'НАСЛАЖДАЙТЕСЬ ИГРОЙ', '— ЯСПЕР') }
)
foreach ($card in $cards) { Draw-Panel $g $card.X $card.Y $card.W $card.H $card.L $card.F '#F1F0E9' 1.13 }
$g.Dispose()
foreach ($cellX in @(0,160,320)) {
    foreach ($cellY in @(0,90)) {
        Draw-SoftXIcon $tutorial.Bitmap ($cellX + 147) ($cellY + 82)
    }
}
Write-GameTexture $tutorial $tutorialPath

# Replace the three control cards and four network notices while retaining the sprite borders.
$uiPath = Join-Path $textureRoot 'postlighting_atlas_eng_ps3-0.tex'
Backup-Original $uiPath
$ui = Read-GameTexture "$uiPath.original"
$g = Start-Graphics $ui
$uiCards = @(
    @{ X=7;   Y=7;   W=148; H=78; F=7.1; L=@('ДВИЖЕНИЕ: ЛЕВЫЙ СТИК', 'ИНВЕНТАРЬ  ·  △', 'ФОНАРЬ  ·  □  КАРТА  ·  ○', 'ДЕЙСТВИЕ  ·  ✕') },
    @{ X=168; Y=7;   W=148; H=78; F=7.6; L=@('СОХРАНИТЬ  ·  START', 'ПАУЗА  ·  START', 'МЕНЮ  ·  КРЕСТОВИНА') },
    @{ X=329; Y=7;   W=148; H=78; F=6.7; L=@('БЫСТРЫЙ ПРЕДМЕТ  ·  L1', 'ПРИЦЕЛ  ·  R1', 'ФАКЕЛ  ·  L2  /  ПРИЦЕЛ  ·  R2', 'ОГОНЬ  ·  ✕  /  ПЕРЕЗАРЯДКА  ·  □') },
    @{ X=7;   Y=98;  W=148; H=78; F=7.4; L=@('СЕАНС PSN ЗАВЕРШЁН', 'СОХРАНЕНИЕ В ОБЛАКЕ', 'НЕДОСТУПНО') },
    @{ X=168; Y=98;  W=148; H=78; F=7.4; L=@('СОХРАНЕНИЕ В ОБЛАКЕ', 'УСПЕШНО ЗАГРУЖЕНО') },
    @{ X=329; Y=98;  W=148; H=78; F=7.4; L=@('СОХРАНЕНИЕ В ОБЛАКЕ', 'НЕ НАЙДЕНО') },
    @{ X=7;   Y=189; W=148; H=78; F=6.5; L=@('ИЗ-ЗА ВОЗРАСТНЫХ', 'ОГРАНИЧЕНИЙ ФУНКЦИИ', 'PLAYSTATION NETWORK', 'В ЭТОМ ПРИЛОЖЕНИИ', 'НЕДОСТУПНЫ') }
)
foreach ($card in $uiCards) { Draw-Panel $g $card.X $card.Y $card.W $card.H $card.L $card.F '#F1F0E9' 1.12 }
Draw-Panel $g 26 0 110 8 @('УПРАВЛЕНИЕ') 7 '#F1F0E9' 1.0
Draw-Panel $g 187 0 110 8 @('ПРОЧИЕ КНОПКИ') 7 '#F1F0E9' 1.0
Draw-Panel $g 348 0 110 8 @('ДОП. УПРАВЛЕНИЕ') 7 '#F1F0E9' 1.0
Draw-Panel $g 164 260 96 7 @('ИГРА СОХРАНЕНА') 6.2 '#F1F0E9' 1.0
$g.Dispose()
Write-GameTexture $ui $uiPath

# Game-over and skip labels in the PS3 splash atlas.
$splashPath = Join-Path $textureRoot 'splash_atlas_eng_ps3-0.tex'
Backup-Original $splashPath
$splash = Read-GameTexture $splashPath
$g = Start-Graphics $splash
Draw-Panel $g 872 715 144 47 @('ИГРА', 'ОКОНЧЕНА') 13 '#BFEFFF' 0.96
Draw-Panel $g 483 974 140 10 @('ПРОПУСТИТЬ') 6 '#FFFFFF' 1.0
$g.Dispose()
Write-GameTexture $splash $splashPath

Write-Host 'Localized atlas textures in place; original files are saved as *.original.'
