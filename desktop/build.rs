//! Embed the same icon and file identity as the installer. A Windows build uses
//! the Windows SDK's resource compiler, cross-target cargo check needs no SDK.
fn main() {
    println!("cargo:rerun-if-changed=../assets/vicecitysaves.ico");
    println!("cargo:rerun-if-changed=app.manifest");
    println!("cargo:rerun-if-changed=../VICECITYSAVES.json");
    #[cfg(windows)]
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("windows") {
        winresource::WindowsResource::new()
            .set_icon("../assets/vicecitysaves.ico")
            .set_manifest_file("app.manifest")
            .set_language(0x0409)
            .set("CompanyName", "ViceCitySaves contributors")
            .set("ProductName", "ViceCitySaves")
            .set("FileDescription", "ViceCitySaves (Rust desktop)")
            .set("OriginalFilename", "ViceCitySaves.exe")
            .set("InternalName", "ViceCitySaves")
            .set(
                "LegalCopyright",
                "GPL-3.0; see LICENSE, NOTICE and CREDITS.md",
            )
            .compile()
            .expect("could not compile the Windows desktop resources");
    }
}
