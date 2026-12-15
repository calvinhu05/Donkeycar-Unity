# root: drop WSL page cache every 5 min while a colmap/ns-train process exists (stops itself 10 min after none)
idle=0
while [ $idle -lt 2 ]; do
  sync; echo 1 > /proc/sys/vm/drop_caches
  if pgrep -f "colmap |ns_train|ns-train" >/dev/null; then idle=0; else idle=$((idle+1)); fi
  sleep 300
done
