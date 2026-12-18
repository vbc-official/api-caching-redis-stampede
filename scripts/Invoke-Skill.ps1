<#
.SYNOPSIS
PowerShell runner for standalone skill repository api-caching-redis-stampede.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/api-caching-redis-stampede'
)

$ErrorActionPreference = 'Stop'
$SkillId = '036'
$SkillSlug = 'api-caching-redis-stampede'
$RepoUrl = 'https://github.com/vbc-official/api-caching-redis-stampede.git'

$RequiredInputs = @(
    @{ Field = 'Workload Profile'; Detail = 'Read/write ratio, acceptable staleness window, and hot-key distribution.' },
    @{ Field = 'Payload Characteristics'; Detail = 'Average serialized size, compression needs, and whether negative caching (404/empty) is needed.' },
    @{ Field = 'Redis Setup'; Detail = 'Maxmemory eviction policy (for example, allkeys-lru or volatile-lru) and cluster sharding.' },
    @{ Field = 'Invalidation Triggers'; Detail = 'Events or mutations that must evict or update cached entries.' }
)
$Checklist = @(
    'Versioned cache client wrapper with TTL jitter, negative caching, and circuit-breaker fallback.',
    'Singleflight/coalescing loader preventing concurrent miss storms.',
    'Post-commit cache invalidation hooks on mutating endpoints.',
    'Hit/miss/error metrics and load test confirming stampede suppression.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Redis Caching Strategies, TTL Jitter, and Stampede Prevention'
            Category = 'Backend & API Architecture'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
