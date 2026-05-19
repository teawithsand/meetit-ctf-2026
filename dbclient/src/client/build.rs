use std::env;
use std::fs;
use std::path::PathBuf;

fn main() {
    let manifest_dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").expect("manifest dir"));
    let out_dir = PathBuf::from(env::var("OUT_DIR").expect("out dir"));
    let cert_dir = resolve_cert_dir(&manifest_dir);
    for (input, output) in [("ca.crt", "ca"), ("client.crt", "client_crt"), ("client.key", "client_key")] {
        let plain = fs::read(cert_dir.join(input)).expect("read cert asset");
        let key = derive_key(input.as_bytes(), plain.len());
        let cipher: Vec<u8> = plain.iter().zip(key.iter().cycle()).map(|(byte, mask)| byte ^ mask).collect();
        fs::write(out_dir.join(format!("{output}.enc")), cipher).expect("write cipher");
        fs::write(out_dir.join(format!("{output}.key")), key).expect("write key");
    }
}

fn resolve_cert_dir(manifest_dir: &PathBuf) -> PathBuf {
    let direct = manifest_dir.join("certs");
    if direct.is_dir() {
        return direct;
    }
    let repo = manifest_dir.join("..").join("..").join("certs");
    if repo.is_dir() {
        return repo;
    }
    panic!("cert directory not found")
}

fn derive_key(label: &[u8], len: usize) -> Vec<u8> {
    let mut state = 0x9e37_79b9_7f4a_7c15u64;
    for byte in label {
        state ^= u64::from(*byte);
        state = state.rotate_left(7).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    }
    let mut key = Vec::with_capacity(len.max(32));
    while key.len() < len.max(32) {
        state ^= state >> 30;
        state = state.wrapping_mul(0xbf58_476d_1ce4_e5b9);
        state ^= state >> 27;
        state = state.wrapping_mul(0x94d0_49bb_1331_11eb);
        state ^= state >> 31;
        key.extend_from_slice(&state.to_le_bytes());
    }
    key.truncate(len.max(32));
    key
}