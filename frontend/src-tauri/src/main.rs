// Native development shell only: the original application stays on Nuxt SSR.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::{webview::NewWindowResponse, Url, WebviewUrl, WebviewWindowBuilder};

const APP_ORIGIN: &str = "http://127.0.0.1:3000";

fn is_app_navigation(url: &Url) -> bool {
    url.scheme() == "http"
        && url.host_str() == Some("127.0.0.1")
        && url.port_or_known_default() == Some(3000)
        && url.username().is_empty()
        && url.password().is_none()
}

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            let url = Url::parse(APP_ORIGIN)?;
            WebviewWindowBuilder::new(app, "main", WebviewUrl::External(url))
                .title("Dental Desk")
                .inner_size(1280.0, 800.0)
                .min_inner_size(800.0, 600.0)
                .resizable(true)
                .maximized(true)
                .on_navigation(is_app_navigation)
                // Do not open unmanaged webviews or external sites in this
                // development shell. PDF popups and external links will be
                // explicitly handled during desktop compatibility work.
                .on_new_window(|_, _| NewWindowResponse::Deny)
                .build()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("Dental Desk desktop startup failed");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn allows_original_application_routes() {
        for value in [
            "http://127.0.0.1:3000/",
            "http://127.0.0.1:3000/login",
            "http://127.0.0.1:3000/patients?tab=all",
        ] {
            assert!(is_app_navigation(&Url::parse(value).unwrap()), "{value}");
        }
    }

    #[test]
    fn rejects_non_application_origins() {
        for value in [
            "http://localhost:3000/",
            "http://127.0.0.1:8000/",
            "http://127.0.0.1:3001/",
            "https://127.0.0.1:3000/",
            "http://127.0.0.1.example.com:3000/",
            "http://user:pass@127.0.0.1:3000/",
            "https://example.com/",
            "file:///C:/Windows/",
            "data:text/html,test",
        ] {
            assert!(!is_app_navigation(&Url::parse(value).unwrap()), "{value}");
        }
    }
}
