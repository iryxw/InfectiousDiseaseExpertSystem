$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$docxPath = Join-Path $projectRoot 'Курсовая работа.docx'
$pdfPath = Join-Path $projectRoot 'Курсовая работа.pdf'
$logPath = Join-Path $PSScriptRoot 'word-export.txt'
$word = $null
$document = $null
try {
    'Starting Word export' | Set-Content -LiteralPath $logPath -Encoding UTF8
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $document = $word.Documents.Open($docxPath, $false, $false, $false)
    'Document opened' | Add-Content -LiteralPath $logPath -Encoding UTF8
    $document.TablesOfContents.Item(1).Update()
    'TOC updated' | Add-Content -LiteralPath $logPath -Encoding UTF8
    $document.Repaginate()
    'Repaginated' | Add-Content -LiteralPath $logPath -Encoding UTF8
    $document.TablesOfContents.Item(1).UpdatePageNumbers()
    $document.Repaginate()
    $document.Save()
    'DOCX saved' | Add-Content -LiteralPath $logPath -Encoding UTF8
    $report = [ordered]@{
        word_version = $word.Version
        pages = $document.ComputeStatistics(2)
        tables = $document.Tables.Count
        inline_images = $document.InlineShapes.Count
        contents = $document.TablesOfContents.Count
        fields = $document.Fields.Count
        docx = $docxPath
        pdf = $pdfPath
    }
    $document.SaveAs2([string]$pdfPath, 17)
    $report['method'] = 'Microsoft Word SaveAs2, format 17'
    $report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'word-export.json') -Encoding UTF8
    $report | ConvertTo-Json
    'Export completed' | Add-Content -LiteralPath $logPath -Encoding UTF8
} finally {
    if ($document) { $document.Close(0) }
    if ($word) { $word.Quit() }
}
