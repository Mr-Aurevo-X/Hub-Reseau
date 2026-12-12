# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""WebView2 environment of the hub, set through the WebView2 API only.

An elevated host ignores the WEBVIEW2_* environment variables (Microsoft Learn, "WebView2
security"), so the data folder must go through the API.

pywebview 5.4 builds the environment for ``storage_path`` without any options: private mode,
--allow-file-access-from-files and the debug port are lost, and the page stays blank. This
module replaces ``EdgeChrome.setup_webview2_environment`` with one that passes:

- the data folder (``storage_path``, chosen by admin_folders);
- pywebview's own browser arguments, through CoreWebView2EnvironmentOptions;
- private mode, through CoreWebView2ControllerOptions.

Elevated, pywebview's cleanup on close (shutil.rmtree of the profile in private mode) is
turned off: the profile folder is writable by the user (WebView2 de-elevates its own
processes), and an admin delete there could follow a junction swapped in during the walk.
WebView2 runs InPrivate: cookies, cache and site storage are not kept in that folder.
"""

from __future__ import annotations


def _no_profile_cleanup(self) -> None:
    return None


def install_webview2_environment(elevated: bool) -> None:
    """Replace pywebview's environment setup. Call before webview.start(storage_path=...).

    Call it after install_bridge_guard(): edgechromium copies js_bridge_call when imported.
    """
    from webview import _state
    from webview.platforms import edgechromium  # loads the WebView2 assemblies

    from Microsoft.Web.WebView2.Core import CoreWebView2Environment, CoreWebView2EnvironmentOptions
    from System import Action
    from System.Threading.Tasks import Task

    def setup_webview2_environment(self) -> None:
        data_dir = _state["storage_path"]
        if not data_dir:
            raise RuntimeError("WebView2 data folder missing")
        arguments = self.webview.CreationProperties.AdditionalBrowserArguments or ""
        options = CoreWebView2EnvironmentOptions(arguments, None, None, False, None)

        def _callback(task) -> None:
            environment = task.Result
            controller = environment.CreateCoreWebView2ControllerOptions()
            controller.IsInPrivateModeEnabled = bool(_state["private_mode"])
            self.webview.EnsureCoreWebView2Async(environment, controller)

        CoreWebView2Environment.CreateAsync(None, str(data_dir), options).ContinueWith(
            Action[Task[CoreWebView2Environment]](_callback),
            self.syncContextTaskScheduler,
        )

    setup_webview2_environment.hub_webview2 = True
    edgechromium.EdgeChrome.setup_webview2_environment = setup_webview2_environment
    if elevated:
        edgechromium.EdgeChrome.clear_user_data = _no_profile_cleanup
