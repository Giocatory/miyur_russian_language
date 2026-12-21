fn main() { let parts: Vec<String> = (0..1_000_000).map(|i| format!("п{}", i)).collect(); let all = parts.join(",");
 let c = all.bytes().filter(|&b| b == b',').count(); println!("{}\n{}", all.len(), c); }
