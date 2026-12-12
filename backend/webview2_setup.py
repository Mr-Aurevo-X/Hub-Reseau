"""WebView2 environment of the hub, set through the WebView2 API only.

An elevated host ignores the WEBVIEW2_* environment variables (Microsoft Learn, "WebView2
security"), so the data folder and the browser arguments must go through the API.

pywebview 5.4 builds the environment for ``storage_path`` without any options: private mode,
--allow-file-access-from-files and the debug port are lost, and the page stays blank. This
module replaces ``EdgeChrome.setup_webview2_environment`` with one that passes:

- the data folder (``storage_path``);
- pywebview's own browser arguments, plus --do-not-de-elevate: when the host is elevated,
  WebView2 otherwise restarts its browser process de-elevated, which then cannot read or
  write the data folder that only administrators can change;
- private mode, through CoreWebView2ControllerOptions.
"""

from __future__ import annotations

DO_NOT_DE_ELEVATE = "--do-not-de-elevate"


def browser_arguments(base: str | None) -> str:
    """pywebview's browser arguments with --do-not-de-elevate added once."""
    args = (base or "").split()
    if DO_NOT_DE_ELEVATE not in args:
        args.append(DO_NOT_DE_ELEVATE)
    return " ".join(args)


def install_webview2_environment() -> None:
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
        arguments = browser_arguments(self.webview.CreationProperties.AdditionalBrowserArguments)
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
