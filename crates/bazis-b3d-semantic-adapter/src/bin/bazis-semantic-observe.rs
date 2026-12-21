use forgecore_bazis_b3d_semantic_adapter::observe;
use forgecore_bazis_native_reader::parse_file;
use std::path::PathBuf;

fn main() {
    let mut args = std::env::args_os().skip(1);
    let Some(source_arg) = args.next() else {
        eprintln!("usage: bazis-semantic-observe <source.b3d>");
        std::process::exit(2);
    };
    if args.next().is_some() {
        eprintln!("expected exactly one source path");
        std::process::exit(2);
    }
    let source = PathBuf::from(source_arg);
    let report = match parse_file(&source) {
        Ok(value) => value,
        Err(error) => {
            eprintln!("BAZIS BZ85 decode rejected: {error}");
            std::process::exit(2);
        }
    };
    let output = observe(&report);
    println!("{}", serde_json::to_string_pretty(&output).expect("JSON serialization failed"));
}
