use std::os::unix::process::CommandExt;
use std::process::Command;

fn main() -> std::io::Result<()> {
    println!("Rust");
    Err(Command::new("mixed/deep/cc").exec())
}
