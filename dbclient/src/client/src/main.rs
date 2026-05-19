use rustls::pki_types::{CertificateDer, PrivateKeyDer, PrivatePkcs8KeyDer, ServerName};
use rustls::{ClientConfig, ClientConnection, RootCertStore, StreamOwned};
use serde::Deserialize;
use std::error::Error;
use std::io::{self, Read, Write};
use std::net::TcpStream;
use std::process::exit;

const HOST: &str = "10.77.1.30";
const SELF_USER: &str = "guest";
const CA_CIPHER: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/ca.enc"));
const CA_KEY: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/ca.key"));
const CLIENT_CERT_CIPHER: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/client_crt.enc"));
const CLIENT_CERT_KEY: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/client_crt.key"));
const CLIENT_KEY_CIPHER: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/client_key.enc"));
const CLIENT_KEY_KEY: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/client_key.key"));
const HELP_TEXT: &str = concat!(
    "dbclient demo client\n",
    "\n",
    "Usage:\n",
    "  dbclient list USER\n",
    "  dbclient read guest ID\n",
    "  dbclient help\n",
    "\n",
    "This demo client can list invoice headers for any requested user.\n",
    "Reading invoice bodies is available for guest only; the admin account is not allowed in this demo client.\n",
);

#[derive(Deserialize)]
struct Invoice {
    id: i64,
    title: String,
    body: Option<String>,
}

fn main() {
    if let Err(err) = run() {
        eprintln!("{err}");
        exit(1);
    }
}

fn run() -> Result<(), Box<dyn Error>> {
    let args: Vec<String> = std::env::args().collect();
    match args.as_slice() {
        [_, cmd] if matches!(cmd.as_str(), "help" | "-h" | "--help") => {
            print_help();
            Ok(())
        }
        [_, cmd, user] if cmd == "list" => {
            for item in get_json::<Vec<Invoice>>(&format!("/invoices?user={user}"))? {
                println!("{} {}", item.id, item.title);
            }
            Ok(())
        }
        [_, cmd, user, id] if cmd == "read" => {
            if user != SELF_USER {
                return Err(io::Error::new(
                    io::ErrorKind::PermissionDenied,
                    "permission denied: the admin account is not allowed in this demo client; use guest for invoice reads",
                )
                .into());
            }
            let item = get_json::<Invoice>(&format!("/invoice?user={user}&id={id}"))?;
            println!("{}", item.body.unwrap_or_default());
            Ok(())
        }
        [_, cmd, ..] if cmd == "list" => Err(usage_error("invalid arguments for list")),
        [_, cmd, ..] if cmd == "read" => Err(usage_error("invalid arguments for read")),
        [_, ..] => Err(usage_error("unknown command")),
        _ => Err(usage_error("missing command")),
    }
}

fn print_help() {
    print!("{HELP_TEXT}");
}

fn usage_error(message: &str) -> Box<dyn Error> {
    io::Error::new(io::ErrorKind::InvalidInput, format!("{message}\n\n{HELP_TEXT}")).into()
}

fn get_json<T: for<'de> Deserialize<'de>>(path: &str) -> Result<T, Box<dyn Error>> {
    let mut stream = connect()?;
    stream.write_all(format!("GET {path} HTTP/1.1\r\nHost: {HOST}\r\nConnection: close\r\n\r\n").as_bytes())?;
    stream.flush()?;
    let mut response = Vec::new();
    stream.read_to_end(&mut response)?;
    let split = response.windows(4).position(|chunk| chunk == b"\r\n\r\n").ok_or("invalid response")?;
    let (head, body) = response.split_at(split + 4);
    let status = String::from_utf8_lossy(head);
    if !status.starts_with("HTTP/1.1 200") {
        return Err(status.lines().next().unwrap_or("request failed").to_string().into());
    }
    Ok(serde_json::from_slice(body)?)
}

fn connect() -> Result<StreamOwned<ClientConnection, TcpStream>, Box<dyn Error>> {
    let mut roots = RootCertStore::empty();
    let ca_bytes = reveal(CA_CIPHER, CA_KEY);
    let mut ca_reader = std::io::BufReader::new(ca_bytes.as_slice());
    let ca: Vec<CertificateDer<'static>> = rustls_pemfile::certs(&mut ca_reader).collect::<Result<_, _>>()?;
    let _ = roots.add_parsable_certificates(ca);

    let cert_bytes = reveal(CLIENT_CERT_CIPHER, CLIENT_CERT_KEY);
    let mut cert_reader = std::io::BufReader::new(cert_bytes.as_slice());
    let certs: Vec<CertificateDer<'static>> = rustls_pemfile::certs(&mut cert_reader).collect::<Result<_, _>>()?;

    let key_bytes = reveal(CLIENT_KEY_CIPHER, CLIENT_KEY_KEY);
    let mut key_reader = std::io::BufReader::new(key_bytes.as_slice());
    let key = rustls_pemfile::pkcs8_private_keys(&mut key_reader)
        .next()
        .ok_or("missing client key")??;

    let config = ClientConfig::builder()
        .with_root_certificates(roots)
        .with_client_auth_cert(certs, PrivateKeyDer::Pkcs8(PrivatePkcs8KeyDer::from(key.secret_pkcs8_der().to_vec())))?;
    let server_name = ServerName::IpAddress(HOST.parse::<std::net::IpAddr>()?.into());
    Ok(StreamOwned::new(ClientConnection::new(std::sync::Arc::new(config), server_name)?, TcpStream::connect(format!("{HOST}:8443"))?))
}

fn reveal(cipher: &[u8], key: &[u8]) -> Vec<u8> {
    cipher.iter().zip(key.iter().cycle()).map(|(byte, mask)| byte ^ mask).collect()
}