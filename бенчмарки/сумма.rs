fn main() { let (mut s, mut i): (i64, i64) = (0, 0); while i < 400_000_000 { s = (s + (i * 3) % 7) % 1_000_003; i += 1; } println!("{}", s); }
