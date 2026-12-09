# ENVIRONMENT (fill in during Unit 0; update when it changes)
CPU model / cores: AMD Ryzen 7 7840HS w/ Radeon 780M Graphics; 8 physical cores, 16 logical processors
RAM: 15.3 GiB installed, as reported by Windows (TotalPhysicalMemory divided by 1GB in PowerShell)
OS: Microsoft Windows 11 Home Single Language, version 10.0.26300, build 26300 (the cmd banner showed 10.0.26300.9550)
Go version: go1.27.2 windows/amd64; C compiler used for cgo and the race detector: MSYS2 UCRT64 gcc 16.2.0 (Rev5), selected with go env -w CC
Python version: 3.13.7 (project venv in .venv); pip 25.2; pandas 3.0.6; matplotlib 3.11.2; numpy 2.5.4
Docker version / limits: Docker 28.3.3 (build 980b856), Docker Desktop; engine VM reports 16 CPUs and MemTotal 7946301440 bytes (about 7.4 GiB)
Other load on machine while benchmarking: refreshed 2026-12-09 17:09 just before the Unit 5B after-fix run (the 16:58 record covered the before run: AC power, Balanced, CPU load 1%, 2.4 GB free; Memory Compression 1664 MB, claude 613, vmmemWSL 359, brave 348, chrome 279, Code 271). 17:09: on AC power (battery 100%), power plan Balanced, CPU load 4%, 2.5 GB RAM free; largest processes by memory: Memory Compression 1889 MB, claude 623 MB, vmmemWSL 332 MB, brave 326 MB, explorer 241 MB, claude 233 MB. 17:11 (before the interleaved A/B run): AC power, battery 100%, CPU load 0%, 2.3 GB RAM free; Memory Compression 1847 MB, claude 607 MB, vmmemWSL 354 MB, brave 346 MB, Code 268 MB, claude 258 MB. 17:22 (before the 64 vs 256 shards A/B run): AC power, battery 100%, CPU load 3%, 2.1 GB RAM free; Memory Compression 1965 MB, claude 696 MB, brave 337 MB, vmmemWSL 332 MB, chrome 287 MB, chrome 270 MB. Benchmarks run by Claude on this machine in a Claude Code session (A9 c). Rule: re-check and re-record this field before every benchmark run (amendment A6).
Date: 2026-12-09 (last updated; fields first filled 2026-10-18)
## Notes (added in Unit 0)
- Git 2.45.2.windows.1; core.autocrlf is true.
- Shell used in the VS Code terminal: PowerShell.
- Power plan: Balanced (powercfg). Plugged in or on battery: not recorded in Unit 0.
- Docker Desktop observation: twice (Unit 0 increments 1 and 9) the first docker command failed with "cannot find the file specified" for the engine pipe and the next attempt worked. Cause not confirmed; hypothesis: the engine was not ready yet.
- Docker limits describe the Linux VM that Docker Desktop uses, not the whole laptop.
- Performance numbers (latency, throughput, CPU, memory) count only if the builder ran the commands and pasted the output, with at least 5 repetitions for system runs and this file current (amendment A6).
- Race detector (decision-log D-017, D-023, D-024): needs the 64-bit MSYS2 gcc, chosen with go env -w CC (stored outside the repo). Go's cgo build fails with cgo.exe exit status 2 when C:\Program Files\Git\mingw64\bin comes before C:\msys64\ucrt64\bin on the PATH. Fix in use: VS Code user setting terminal.integrated.env.windows with PATH = C:\\msys64\\ucrt64\\bin;${env:PATH}. Race tests must be run from a VS Code terminal; plain cmd still fails. Mechanism not proven.
- Other machines need their own 64-bit gcc and the same PATH order.
- VS Code terminals run Set-ExecutionPolicy -Scope Process RemoteSigned and the .venv Activate.ps1 when they open (likely the Python extension; not confirmed), so python in those terminals is the venv Python.