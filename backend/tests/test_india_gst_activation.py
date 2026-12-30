"""Optional GST discovery must not activate its billing hook."""

from app.modules.billing.hooks import BillingHookRegistry
from app.modules.india_gst import IndiaGstModule
from app.modules.india_gst.hook import IndiaGstHook


def test_india_gst_hook_activates_only_when_mounted(monkeypatch):
    monkeypatch.setattr(BillingHookRegistry, "_hooks", {})
    module = IndiaGstModule()
    assert module.get_manifest().auto_install is False
    assert BillingHookRegistry.get("IN") is None
    module.on_activate()
    assert isinstance(BillingHookRegistry.get("IN"), IndiaGstHook)
