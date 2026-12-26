// Unicode code points. Keep the unedited transcript in memory only.
function editDistance(source, sent) {
  const a = Array.from(source), b = Array.from(sent);
  let start=0, i=a.length, j=b.length;
  while (start<i && start<j && a[start]===b[start]) start++;
  while (i>start && j>start && a[i-1]===b[j-1]) { i--; j--; }
  if (i===start || j===start) return i+j-start*2;
  const row = new Uint32Array(j-start+1);
  for (let k=0;k<row.length;k++) row[k]=k;
  for (let x=start;x<i;x++) {
    let diag=row[0]++;
    for (let y=start;y<j;y++) {
      const k=y-start+1, up=row[k];
      row[k]=Math.min(up+1,row[k-1]+1,diag+(a[x]===b[y]?0:1));
      diag=up;
    }
  }
  return row[j-start];
}
