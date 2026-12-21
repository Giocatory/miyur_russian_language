fn main() { let n: usize = 20_000_000; let mut f = vec![1i64; n + 1]; f[0] = 0; f[1] = 0; let mut p = 2;
 while p * p <= n { if f[p] == 1 { let mut m = p * p; while m <= n { f[m] = 0; m += p; } } p += 1; }
 println!("{}", f.iter().filter(|&&x| x == 1).count()); }
