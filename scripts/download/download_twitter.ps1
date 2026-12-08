# Download ONE Twitter cache-trace cluster file (R1). Run by the owner only.
# Before running: re-read the licence (CC BY 4.0, attribution required) at
#   https://github.com/twitter/cache-trace   (protocol 5.2: re-read on download day)
# Base location from that README: https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/open_source
# File name "clusterN.0.zst" = first 1,000,000,000 requests of cluster N (README).
# The full URL below is BUILT from those two facts and has not been tried (NOT-RUN).
# Files are large; check the size shown by the server before letting it finish.
# Needs zstd to decompress:  zstd -d data\raw\twitter\clusterN.0.zst
param([Parameter(Mandatory = $true)][int]$Cluster)
$base = "https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/open_source"
$name = "cluster$Cluster.0.zst"
$dir = "data\raw\twitter"
New-Item -ItemType Directory -Force $dir | Out-Null
Write-Host "Downloading $base/$name to $dir\$name (data/ is gitignored)"
Invoke-WebRequest -Uri "$base/$name" -OutFile "$dir\$name"
Get-Item "$dir\$name" | Select-Object Name, Length
Write-Host "Next: zstd -d $dir\$name ; then"
Write-Host "  python -m sim.workloads.loaders.twitter $dir\cluster$Cluster.0 data\prepared\R1_cluster$Cluster.csv"
Write-Host "  python -m sim.workloads.sampling data\prepared\R1_cluster$Cluster.csv data\prepared\R1_cluster${Cluster}_sampled.csv"
