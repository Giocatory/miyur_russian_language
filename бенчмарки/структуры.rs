struct P { x: i64, y: i64 }
fn main() { let mut v: Vec<Box<P>> = Vec::new(); for i in 0..3_000_000i64 { v.push(Box::new(P { x: i, y: i * 2 })); }
 let mut s: i64 = 0; for p in &v { s = (s + p.x + p.y) % 1_000_003; } println!("{}", s); }
