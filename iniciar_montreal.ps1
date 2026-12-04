$ErrorActionPreference = 'Stop'
$montrealRaiz = $PSScriptRoot
# Ejecutar con MySQL de XAMPP encendido. No modifica la base de datos.
& (Join-Path $montrealRaiz 'venv\Scripts\python.exe') (Join-Path $montrealRaiz 'Backend\manage.py') shell -c "from django.db import connection; connection.ensure_connection(); print('Base de datos disponible')"
if ($LASTEXITCODE -ne 0) { throw 'No se pudo conectar con MySQL. Enciende MySQL en XAMPP y vuelve a ejecutar este archivo.' }

function Test-CatalogoMontreal {
    try {
        $respuesta = Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8000/api/cursos-completos/' -TimeoutSec 5
        $datos = ConvertFrom-Json $respuesta.Content
        return ($respuesta.StatusCode -eq 200 -and $respuesta.Content.TrimStart().StartsWith('[') -and @($datos | Where-Object { $null -eq $_.id_curso }).Count -eq 0)
    } catch { return $false }
}
if (-not (Test-CatalogoMontreal)) {
    Start-Process -FilePath (Join-Path $montrealRaiz 'venv\Scripts\python.exe') -ArgumentList 'manage.py runserver 127.0.0.1:8000 --noreload' -WorkingDirectory (Join-Path $montrealRaiz 'Backend') -WindowStyle Hidden
    for ($intento = 0; $intento -lt 15; $intento++) {
        Start-Sleep -Seconds 1
        if (Test-CatalogoMontreal) { break }
    }
    if (-not (Test-CatalogoMontreal)) { throw 'La API no responde en el puerto 8000. Revisa iniciar_backend.ps1 y que el puerto no pertenezca a otro servicio.' }
}
try { $null = Invoke-WebRequest -UseBasicParsing 'http://localhost:3000' -TimeoutSec 3; $frontendActivo = $true } catch { $frontendActivo = $false }
if (-not $frontendActivo) {
    $env:BROWSER = 'none'
    Start-Process -FilePath 'cmd.exe' -ArgumentList '/c npm start' -WorkingDirectory (Join-Path $montrealRaiz 'Backend\frontend') -WindowStyle Hidden
}
Write-Host 'Montreal: http://localhost:3000/cursos. Espera a que termine de iniciar la interfaz. Cerrar el navegador no detiene estos servicios; al reiniciar Windows vuelve a ejecutar este archivo.'
