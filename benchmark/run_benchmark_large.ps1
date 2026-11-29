$engine = ".\engine\build\Release\hamsterhoard.exe"
$csv = ".\results\large\large_raw.csv"
New-Item -ItemType Directory -Force .\results\large | Out-Null
$cities = 5000; $totalPop = 2000; $gens = 1000
$configs = @(@(1,1),@(1,2),@(1,4),@(2,1),@(2,2),@(4,1))

foreach ($seed in 42..44) {
  foreach ($c in $configs) {
    $r = $c[0]; $t = $c[1]
    mpiexec -n $r $engine --cities $cities --population ($totalPop / $r) `
      --generations $gens --threads $t --seed $seed --csv $csv
    Start-Sleep -Seconds 20
  }
}