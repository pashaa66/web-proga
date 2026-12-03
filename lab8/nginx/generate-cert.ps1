$certDir = Join-Path $PSScriptRoot 'certs'
New-Item -ItemType Directory -Force $certDir | Out-Null
if (Get-Command openssl -ErrorAction SilentlyContinue) {
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 `
      -keyout (Join-Path $certDir 'server.key') `
      -out (Join-Path $certDir 'server.crt') `
      -subj '/CN=localhost'
} else {
    docker run --rm -v "${certDir}:/certs" alpine:3.20 sh -c "apk add --no-cache openssl >/dev/null && openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout /certs/server.key -out /certs/server.crt -subj /CN=localhost"
}
