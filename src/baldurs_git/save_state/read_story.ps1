#Requires -Version 7.4
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)]
    [string]$Path,

    [string]$Database,

    [switch]$AllFacts,

    [string]$LslibPath = (Join-Path $PSScriptRoot '../../../.tools/lslib/1.20.4/Packed/Tools/LSLib.dll')
)

$ErrorActionPreference = 'Stop'
$source = Get-Item -LiteralPath $Path
$library = (Resolve-Path -LiteralPath $LslibPath).Path
Add-Type -LiteralPath $library

switch ($source.Extension) {
    '.lsv' {
        $package = [LSLib.LS.Save.SavegameHelpers]::new($source.FullName)
        try { $story = $package.LoadStory() }
        finally { $package.Dispose() }
    }
    '.bin' {
        $stream = [IO.File]::OpenRead($source.FullName)
        try { $story = [LSLib.LS.Story.StoryReader]::new().Read($stream) }
        finally { $stream.Dispose() }
    }
    default { throw 'Pass a BG3 .lsv save or an extracted StorySave.bin.' }
}

if ($Database -and $AllFacts) { throw 'Choose either -Database or -AllFacts.' }

if ($AllFacts) {
    $tables = $story.Databases.Values
} elseif ($Database) {
    $tables = @($story.Databases.Values | Where-Object { $_.OwnerNode.Name -ceq $Database })
    if ($tables.Count -eq 0) { throw "No Osiris database named '$Database'." }
} else {
    $tables = $story.Databases.Values | Where-Object { $_.OwnerNode.Name -and $_.Facts.Count -gt 0 }
}

if ($AllFacts) {
    [ordered]@{
        osiris_version = "$($story.MajorVersion).$($story.MinorVersion)"
        database_count = $story.Databases.Count
    } | ConvertTo-Json -Compress
}

$result = foreach ($table in ($tables | Sort-Object { $_.OwnerNode.Name }, Index)) {
    $entry = [ordered]@{
        name = $table.OwnerNode.Name
        index = $table.Index
        fact_count = $table.Facts.Count
    }
    if ($Database -or $AllFacts) {
        $entry.facts = @(
            foreach ($fact in $table.Facts) {
                $columns = @(
                    foreach ($value in $fact.Columns) {
                        [ordered]@{
                            type_id = $value.TypeId
                            is_valid = $value.IsValid
                            text = $value.StringValue
                            int32 = $value.IntValue
                            int64 = $value.Int64Value
                            float = $value.FloatValue
                        }
                    }
                )
                @{ columns = $columns }
            }
        )
    }
    if ($AllFacts) {
        $entry | ConvertTo-Json -Depth 8 -Compress
    } else {
        $entry
    }
}

if ($AllFacts) {
    $result
    return
}

[ordered]@{
    source = $source.Name
    osiris_version = "$($story.MajorVersion).$($story.MinorVersion)"
    database_count = $story.Databases.Count
    databases = @($result | Where-Object { $null -ne $_ })
} | ConvertTo-Json -Depth 8
