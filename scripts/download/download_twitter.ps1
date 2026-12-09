# Download ONE Twitter cache-trace cluster file (R1). Run by the owner only.
# Before running: re-read the licence (CC BY 4.0, attribution required) at
#   https://github.com/twitter/cache-trace   (protocol 5.2: re-read on download day)
# Base location from that README: https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/open_source
# The README says files are named "clusterN.0.zst", but the CMU directory listing
# (read 2026-12-09) shows "clusterN.sort.zst" (one file per cluster); this script
# uses the listing's name (D-083).
# Files are large; check the size shown by the server before letting it finish.
# Needs zstd to decompress:  zstd -d data\raw\twitter\clusterN.0.zst
param([Parameter(Mandatory = $true)][int]$Cluster)
$base = "https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/open_source"
$name = "cluster$Cluster.sort.zst"
$dir = "data\raw\twitter"
New-Item -ItemType Directory -Force $dir | Out-Null
Write-Host "Downloading $base/$name to $dir\$name (data/ is gitignored)"
Invoke-WebRequest -Uri "$base/$name" -OutFile "$dir\$name"
Get-Item "$dir\$name" | Select-Object Name, Length
Write-Host "Next: zstd -d $dir\$name ; then"
Write-Host "  python -m sim.workloads.loaders.twitter $dir\cluster$Cluster.sort data\prepared\R1_cluster$Cluster.csv"
Write-Host "  python -m sim.workloads.sampling data\prepared\R1_cluster$Cluster.csv data\prepared\R1_cluster${Cluster}_sampled.csv"
