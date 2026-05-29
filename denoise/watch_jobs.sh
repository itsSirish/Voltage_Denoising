#!/bin/bash
JOBS="9814105 9814106 9814107"
for i in $(seq 1 40); do
  sleep 20; done_count=0
  for j in $JOBS; do
    st=$(squeue -h -j $j -o "%T %M" 2>/dev/null)
    if [ -z "$st" ]; then
      fin=$(sacct -X -n -j $j -o State 2>/dev/null | head -1 | tr -d ' '); echo "job $j FINISHED: $fin"; done_count=$((done_count+1))
    else
      set -- $st; tsec=$(echo $2 | awk -F: '{n=NF; s=$NF; if(n>=2)s+=$(NF-1)*60; if(n>=3)s+=$(NF-2)*3600; print s}')
      if [ "${tsec:-0}" -ge 150 ]; then echo "job $j RUNNING ${2} (past crash window)"; done_count=$((done_count+1)); fi
    fi
  done
  [ "$done_count" -ge 3 ] && { echo "ALL RESOLVED"; break; }
done
echo "=== final states ==="; sacct -X -j 9814105,9814106,9814107 -o JobID,JobName%10,State,Elapsed 2>/dev/null
