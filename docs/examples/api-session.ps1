param([string]$BaseUrl = 'http://127.0.0.1:5000')
$ErrorActionPreference = 'Stop'
if (([Uri]$BaseUrl).Host -notin @('localhost', '127.0.0.1')) {
    throw 'Пример предназначен только для локального синтетического сервиса.'
}
$requestDirectory = Join-Path $PSScriptRoot 'requests'
function Send-Example([string]$Method, [string]$Path, [string]$FileName) {
    $body = [IO.File]::ReadAllText((Join-Path $requestDirectory $FileName), [Text.Encoding]::UTF8)
    Invoke-RestMethod -Uri ($BaseUrl + $Path) -Method $Method -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
}
# Создаёт учебную карточку и завершённое обследование; не удаляет записи автоматически.
$patient = Send-Example 'POST' '/api/patients' 'patient-create.json'
$patient = Send-Example 'PATCH' ('/api/patients/' + $patient.id) 'patient-patch.json'
$encounter = Send-Example 'POST' ('/api/patients/' + $patient.id + '/encounters') 'encounter-create.json'
$encounter = Send-Example 'PATCH' ('/api/encounters/' + $encounter.id) 'encounter-patch.json'
$encounter = Send-Example 'POST' ('/api/encounters/' + $encounter.id + '/diagnose') 'encounter-complete.json'
Invoke-RestMethod ($BaseUrl + '/api/encounters/' + $encounter.id + '/result')
Invoke-RestMethod ($BaseUrl + '/api/encounters/' + $encounter.id + '/explanation')
Invoke-RestMethod ($BaseUrl + '/api/encounters/' + $encounter.id + '/hybrid')
Write-Output ('Синтетическое обследование: ' + $encounter.id)
