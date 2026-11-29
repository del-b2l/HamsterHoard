$engine = ".\engine\build\Release\hamsterhoard.exe"
$csv = ".\results\big\big_benchmark_raw_new.csv"
New-Item -ItemType Directory -Force .\results\big | Out-Null
$cities = 1500; $totalPop = 1000; $gens = 1500
$configs = @(@(1,1),@(1,2),@(1,4),@(2,1),@(2,2),@(4,1))

foreach ($seed in 42..49) {
  foreach ($c in $configs) {
    $r = $c[0]; $t = $c[1]
    mpiexec -n $r $engine --cities $cities --population ($totalPop / $r) `
      --generations $gens --threads $t --seed $seed --csv $csv
    Start-Sleep -Seconds 20
  }
}