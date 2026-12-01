$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$work = Join-Path $root 'artifacts/release-2026-12-01'
$output = Join-Path $root 'docs/milestones/ms4/application-design/ms4-application-design-v3.pptx'
$renders = Join-Path $work 'deck-renders'
New-Item -ItemType Directory -Path $renders -Force | Out-Null
$content = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'v3-slides.json') -Raw -Encoding UTF8 | ConvertFrom-Json
function Rgb($r, $g, $b) { return [int]($r + 256*$g + 65536*$b) }
$dark = Rgb 18 51 42
$green = Rgb 21 127 78
$muted = Rgb 94 114 105
$pale = Rgb 238 245 241
$white = Rgb 255 255 255
$checks = [System.Collections.Generic.List[object]]::new()
function Text($slide, $value, $x, $y, $w, $h, $size, $color, $bold=$false, $font='Calibri') {
  $box = $slide.Shapes.AddTextbox(1, $x, $y, $w, $h)
  $box.TextFrame.WordWrap = -1
  $box.TextFrame.MarginLeft = 0; $box.TextFrame.MarginRight = 0
  $box.TextFrame.MarginTop = 0; $box.TextFrame.MarginBottom = 0
  $range = $box.TextFrame.TextRange
  $range.Text = $value
  $range.Font.Name = $font; $range.Font.Size = $size
  $range.Font.Color.RGB = $color; $range.Font.Bold = [int](-[int][bool]$bold)
  $range.ParagraphFormat.SpaceAfter = 10
  $box.TextFrame2.AutoSize = 0
  $checks.Add([pscustomobject]@{slide=$slide.SlideIndex;shape=$box.Name;height=$h;text=$value})
  return $box
}
function Box($slide, $x, $y, $w, $h, $fill) {
  $shape = $slide.Shapes.AddShape(1,$x,$y,$w,$h)
  $shape.Fill.ForeColor.RGB = $fill; $shape.Line.Visible = 0
}
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Add(0)
try {
  $deck.PageSetup.SlideWidth = 960; $deck.PageSetup.SlideHeight = 540
  foreach ($item in $content) {
    $slide = $deck.Slides.Add($deck.Slides.Count+1,12)
    $slide.FollowMasterBackground = 0; $slide.Background.Fill.ForeColor.RGB = $white
    Box $slide 0 0 960 8 $green
    [void](Text $slide $item.subtitle.ToUpper() 44 28 872 24 13 $green $true)
    if ($item.kind -eq 'cover') {
      [void](Text $slide $item.title 44 83 870 85 52 $dark $true 'Cambria')
      [void](Text $slide $item.body 46 185 820 100 29 $dark)
      $y=334; $h=112; $headSize=22; $bodySize=18
    } else {
      [void](Text $slide $item.title 44 65 872 76 34 $dark $true 'Cambria')
      $y=166; $h=280; $headSize=23; $bodySize=21
    }
    $count=$item.cards.Count
    $gap=18; $w=(872-($count-1)*$gap)/$count
    if ($item.kind -eq 'flow') { $headSize=20; $bodySize=19 }
    for ($i=0; $i -lt $count; $i++) {
      $x=44+$i*($w+$gap)
      Box $slide $x $y $w $h $pale
      Box $slide $x $y 4 $h $green
      [void](Text $slide $item.cards[$i][0] ($x+18) ($y+18) ($w-34) 67 $headSize $green $true)
      $by=$y+89; $bh=$h-102
      if ($item.kind -eq 'cover') { $by=$y+55; $bh=55 }
      [void](Text $slide $item.cards[$i][1] ($x+18) $by ($w-34) $bh $bodySize $dark)
    }
    if ($item.footer) { [void](Text $slide $item.footer 44 459 872 42 16 $muted) }
    [void](Text $slide 'THE ANTAGONIST  /  AC215  /  DECEMBER 2026' 44 516 700 17 10 $muted $true)
    [void](Text $slide ('{0:00}' -f $slide.SlideIndex) 874 513 42 20 13 $green $true)
    $slide.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = $item.notes
  }
  $deck.SaveAs($output,24)
  $deck.Export($renders,'PNG',1280,720)
  $overflow=@()
  foreach ($check in $checks) {
    $shape=$deck.Slides.Item($check.slide).Shapes.Item($check.shape)
    if ($shape.TextFrame2.TextRange.BoundHeight -gt $check.height+2) {
      $overflow += [pscustomobject]@{slide=$check.slide;text=$check.text;available=$check.height;actual=$shape.TextFrame2.TextRange.BoundHeight}
    }
  }
  ConvertTo-Json -InputObject @($overflow) -Depth 3 | Set-Content -LiteralPath (Join-Path $work 'deck-overflow.json') -Encoding UTF8
  Write-Output ('Created {0} slides; {1} text overflows' -f $deck.Slides.Count,$overflow.Count)
  if ($overflow.Count) { throw 'Fix text overflow before publishing this deck.' }
} finally {
  $deck.Close()
  [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck)
  [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
