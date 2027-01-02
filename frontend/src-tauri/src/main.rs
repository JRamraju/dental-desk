// Local desktop shell: the original Nuxt SSR application remains the UI.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::{
    menu::{Menu, MenuItem, Submenu},
    webview::{DownloadEvent, NewWindowResponse},
    Manager, Url, WebviewUrl, WebviewWindowBuilder,
};

const APP_ORIGIN: &str = "http://127.0.0.1:3000";

fn is_app_navigation(url: &Url) -> bool {
    url.scheme() == "http"
        && url.host_str() == Some("127.0.0.1")
        && url.port_or_known_default() == Some(3000)
        && url.username().is_empty()
        && url.password().is_none()
}

fn is_app_download(url: &Url) -> bool {
    is_app_navigation(url)
        || (url.scheme() == "blob" && url.origin().ascii_serialization() == APP_ORIGIN)
}

// Only known documentation destinations; do not forward arbitrary remote
// URLs, local bearer links, patient data or custom schemes to the OS.
fn is_external_help(url: &Url) -> bool {
    url.scheme() == "https"
        && url.host_str() == Some("docs.dentalpin.com")
        && url.port_or_known_default() == Some(443)
        && url.username().is_empty()
        && url.password().is_none()
        && url.query().is_none()
        && url.fragment().is_none()
}

#[cfg(all(windows, feature = "installed-runtime"))]
mod installed_launcher;

fn main() {
    #[cfg(all(windows, feature = "installed-runtime"))]
    if !installed_launcher::is_managed_shell() {
        std::process::exit(installed_launcher::launch());
    }
    tauri::Builder::default()
        .setup(|app| {
            let private = std::env::var("DENTAL_DESK_WEBVIEW_PROFILE").as_deref() == Ok("private");
            let print = MenuItem::with_id(app, "print_page", "Print page...", true, None::<&str>)?;
            let refresh = MenuItem::with_id(app, "refresh_page", "Refresh", true, None::<&str>)?;
            let close = MenuItem::with_id(app, "close_window", "Close", true, None::<&str>)?;
            let file = Submenu::with_items(app, "File", true, &[&print, &refresh, &close])?;
            let menu = Menu::with_items(app, &[&file])?;
            let url = Url::parse(APP_ORIGIN)?;
            let mut builder = WebviewWindowBuilder::new(app, "main", WebviewUrl::External(url))
                .title(if private { "Dental Desk — Private" } else { "Dental Desk" })
                .inner_size(1280.0, 800.0)
                .min_inner_size(800.0, 600.0)
                .resizable(true)
                .maximized(true)
                .menu(menu)
                .browser_accelerator_keys(true)
                .zoom_hotkeys_enabled(true)
                .browser_extensions_enabled(false)
                .initialization_script(
                    "if (location.origin === 'http://127.0.0.1:3000') { Object.defineProperty(window, '__DENTAL_DESK_DESKTOP__', { value: true }); }",
                )
                .on_navigation(is_app_navigation)
                .on_new_window(|url, _| {
                    if is_external_help(&url) {
                        if tauri_plugin_opener::open_url(url.as_str(), None::<&str>).is_err() {
                            eprintln!("Could not open external documentation.");
                        }
                    }
                    // No arbitrary popup and no unrestricted external browser bridge.
                    NewWindowResponse::Deny
                })
                .on_download(|_, event| {
                    match event {
                        DownloadEvent::Requested { url, .. } => is_app_download(&url),
                        DownloadEvent::Finished { success, .. } => {
                            // Never log filenames or URLs (may contain clinical data).
                            if !success {
                                eprintln!("Desktop download did not complete.");
                            }
                            true
                        }
                        _ => false,
                    }
                })
                .on_menu_event(|window, event| {
    let result = match event.id().as_ref() {
        "print_page" => window
            .get_webview_window(window.label())
            .ok_or(tauri::Error::WebviewNotFound)
            .and_then(|webview| {
                webview.eval("window.print()")
            }),

        "refresh_page" => window
            .get_webview_window(window.label())
            .ok_or(tauri::Error::WebviewNotFound)
            .and_then(|webview| {
                webview.eval("window.location.reload()")
            }),

        "close_window" => window.close(),

        _ => return,
    };

    if let Err(error) = result {
        eprintln!("Desktop menu action failed: {error}");
    }
});
            if private {
                let directory = app.path().app_local_data_dir()?.join("private-webview");
                std::fs::create_dir_all(&directory)?;
                builder = builder.data_directory(directory);
            }
            builder.build()?;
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
            "blob:http://127.0.0.1:3000/example",
        ] {
            assert!(!is_app_navigation(&Url::parse(value).unwrap()), "{value}");
        }
    }

    #[test]
    fn downloads_only_from_app_origin() {
        for value in [
            "http://127.0.0.1:3000/api/v1/billing/invoices/example/pdf",
            "blob:http://127.0.0.1:3000/example",
        ] {
            assert!(is_app_download(&Url::parse(value).unwrap()), "{value}");
        }
        for value in [
            "blob:https://example.com/example",
            "blob:null/example",
            "https://example.com/file.pdf",
            "file:///C:/example.pdf",
            "data:application/pdf,example",
            "http://127.0.0.1:8000/example",
        ] {
            assert!(!is_app_download(&Url::parse(value).unwrap()), "{value}");
        }
    }

    #[test]
    fn external_help_is_strictly_scoped() {
        assert!(is_external_help(
            &Url::parse("https://docs.dentalpin.com/en/").unwrap()
        ));
        for value in [
            "http://docs.dentalpin.com/",
            "https://docs.dentalpin.com.example.com/",
            "https://docs.dentalpin.com:8443/",
            "https://user@docs.dentalpin.com/",
            "https://docs.dentalpin.com/?token=example",
            "https://docs.dentalpin.com/#secret",
            "https://wa.me/123",
            "http://127.0.0.1:3000/p/booking/example",
            "file:///C:/example.pdf",
        ] {
            assert!(!is_external_help(&Url::parse(value).unwrap()), "{value}");
        }
    }
}
