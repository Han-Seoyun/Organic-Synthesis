$ErrorActionPreference='Stop'
foreach ($name in 'GEMINI_API_KEY','UPSTAGE_API_KEY') {
    $secret=Read-Host "Enter $name (blank to keep current value)" -AsSecureString
    try {
        $value=[System.Net.NetworkCredential]::new('', $secret).Password.Trim()
        if ($value) {
            [Environment]::SetEnvironmentVariable($name,$value,'User')
            [Environment]::SetEnvironmentVariable($name,$value,'Process')
        }
        Write-Output "$name saved: $([bool][Environment]::GetEnvironmentVariable($name,'User'))"
    } finally {
        $secret.Dispose()
        Remove-Variable value -ErrorAction SilentlyContinue
    }
}
