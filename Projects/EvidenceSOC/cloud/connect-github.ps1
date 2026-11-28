# Run in the owner's PowerShell to connect the existing Hobby project and test a Git Preview.
$ErrorActionPreference = 'Stop'
$team = 'liorma6s-projects'
$projectName = 'evidencesoc'
$repoUrl = 'https://github.com/liorma6/CyberAi.git'
$branch = 'feature/evidencesoc-cloud'
$source = Split-Path -Parent $PSScriptRoot

function Invoke-Vercel {
    & npx.cmd --yes vercel --scope $team @args
    if ($LASTEXITCODE -ne 0) { throw 'Vercel command failed. See the message above.' }
}

function Get-Project {
    (Invoke-Vercel api "/v9/projects/$projectName" --raw | Out-String) | ConvertFrom-Json
}

function Assert-Repository($project) {
    if ($project.name -ne $projectName -or !$project.id) { throw 'Unexpected Vercel project.' }
    if ($project.link -and ($project.link.type -ne 'github' -or
        $project.link.org -ne 'liorma6' -or $project.link.repo -ne 'CyberAi')) {
        throw 'This Vercel project is linked to a different repository.'
    }
}

Push-Location -LiteralPath $source
try {
    if ((git remote get-url origin) -ne $repoUrl -or (git branch --show-current) -ne $branch) {
        throw "Run this from the CyberAi checkout on $branch."
    }
    $sha = (git rev-parse HEAD).Trim()
    & git push -u origin $branch
    if ($LASTEXITCODE -ne 0) { throw 'Git push failed.' }

    $project = Get-Project
    Assert-Repository $project
    Invoke-Vercel project update $projectName --root-directory Projects/EvidenceSOC --framework other --fluid-compute --yes
    Invoke-Vercel env add VERCEL_SUPPORT_LARGE_FUNCTIONS --project $projectName --environment 'preview,production' --value 1 --force --yes
    if (!$project.link) { Invoke-Vercel git connect $repoUrl --project $projectName --yes }
    Invoke-Vercel project update $projectName --git-branch main --yes
    $project = Get-Project
    Assert-Repository $project
    if (!$project.link.repoId -or $project.rootDirectory -ne 'Projects/EvidenceSOC' -or
        $project.link.productionBranch -ne 'main') { throw 'Git project settings could not be verified.' }

    # Reuse a Preview already triggered by the branch push, including an in-progress build.
    $query = "/v6/deployments?projectId=$($project.id)&meta-githubCommitSha=$sha&limit=20"
    $recent = (Invoke-Vercel api $query --raw | Out-String) | ConvertFrom-Json
    $preview = $recent.deployments | Where-Object {
        $_.target -in @($null, 'preview') -and $_.meta.githubCommitSha -eq $sha -and
        $_.meta.githubCommitRef -eq $branch -and $_.state -in @('READY','INITIALIZING','QUEUED','BUILDING')
    } | Select-Object -First 1
    if (!$preview) {
        # Omitting target creates a Preview. Vercel fetches this commit from GitHub.
        $request = @{name=$projectName; project=$project.id;
            gitSource=@{type='github'; repoId=[string]$project.link.repoId; ref=$branch; sha=$sha}}
        $result = $request | ConvertTo-Json -Compress | & npx.cmd --yes vercel api /v13/deployments --method POST --input - --raw --scope $team
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the Git Preview.' }
        $preview = ($result | Out-String) | ConvertFrom-Json
    }
    $url = "https://$($preview.url)"
    Write-Host "Git Preview for $sha at $url"
    $inspect = (Invoke-Vercel inspect $url --wait --timeout 15m --json | Out-String) | ConvertFrom-Json
    if ($inspect.readyState -ne 'READY' -or $inspect.target -eq 'production') { throw 'Preview is not ready.' }
    $built = (Invoke-Vercel api "/v13/deployments/$($inspect.id)" --raw | Out-String) | ConvertFrom-Json
    if ($built.projectId -ne $project.id -or ($built.gitSource.sha -ne $sha -and $built.meta.githubCommitSha -ne $sha)) {
        throw 'The Preview does not match this project and commit.'
    }
    Invoke-Vercel link --project $projectName --yes
    $page = Invoke-Vercel curl / --deployment $url '--' --fail --silent --show-error | Out-String
    if ($page -notmatch 'EvidenceSOC') { throw 'Preview homepage check failed.' }
    $index = (Invoke-Vercel curl /api/cases --deployment $url '--' --fail --silent --show-error | Out-String) | ConvertFrom-Json
    if ($index.cases.Count -ne 192 -or $index.trigger_count -ne 261) { throw 'Preview case index check failed.' }
    $key = $index.cases[0].case_id
    $record = (Invoke-Vercel curl "/api/cases/$key" --deployment $url '--' --fail --silent --show-error | Out-String) | ConvertFrom-Json
    if ($record.case.case_id -ne $key -or $record.baseline.source -ne 'template') { throw 'Preview case briefing check failed.' }
    Write-Host "Preview passed: homepage, 192 cases, 261 triggers and case $key."
    Write-Host "Open the pull request for this branch: https://github.com/liorma6/CyberAi/compare/main...feature/evidencesoc-cloud?expand=1"
} finally {
    Pop-Location
}
