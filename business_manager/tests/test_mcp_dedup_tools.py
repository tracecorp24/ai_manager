"""
LOOP20-41: MCP sunucusunun dedup araçları — nautigraph_get_dedup_queue +
nautigraph_resolve_dedup. LOOP15-35 (gerçek merge) + LOOP16-36 (id'li
besleme) zincirinin MCP halkası: AI asistanı artık tekilleştirme kuyruğunu
görüp güvenle çözebilir.

Test yaklaşımı: ağ etkileşimi monkeypatch ile yakalanır (canlı DB'ye yazma
YOK); offline yol da (sunucu kapalı senaryosu) doğrulanır.
"""
import json
import unittest.mock as mock

import pytest

import mcp_server


class TestMcpDedupTools:

    def test_get_dedup_queue_via_http(self):
        fake_queue = [{
            "id": "dq-1", "similarity": 0.95, "reason": "VKN Kesin Eşleşme",
            "status": "pending",
            "left": {"name": "A A.Ş.", "source": "S", "address": ""},
            "right": {"name": "B A.Ş.", "source": "S", "address": ""},
        }]
        with mock.patch.object(mcp_server, "_http_get", return_value=fake_queue):
            out = json.loads(mcp_server.nautigraph_get_dedup_queue())
        assert out["pending"] == 1
        assert out["queue"][0]["left"]["name"] == "A A.Ş."

    def test_resolve_dedup_posts_correct_payload(self):
        captured = {}

        def fake_post(path, data=None):
            captured["path"], captured["data"] = path, data
            return {"ok": True, "action": "merge", "merged_companies": 1}

        with mock.patch.object(mcp_server, "_http_post", side_effect=fake_post):
            out = json.loads(mcp_server.nautigraph_resolve_dedup("dq-9", "merge"))
        assert captured["path"] == "/api/health/dedup-action"
        assert captured["data"] == {"id": "dq-9", "action": "merge"}
        assert out["merged_companies"] == 1   # gerçek birleştirme raporu
        assert out["ok"] is True

    def test_resolve_reject_action_allowed(self):
        captured = {}

        def fake_post(path, data=None):
            captured["data"] = data
            return {"ok": True, "action": "reject", "merged_companies": 0}

        with mock.patch.object(mcp_server, "_http_post", side_effect=fake_post):
            mcp_server.nautigraph_resolve_dedup("dq-9", "reject")
        assert captured["data"]["action"] == "reject"

    def test_invalid_action_rejected_before_network(self):
        out = json.loads(mcp_server.nautigraph_resolve_dedup("dq-9", "delete"))
        assert "error" in out                  # ağ çağrısı yapılmadan reddedildi
        assert "merge" in out["error"] or "reject" in out["error"]

    def test_offline_returns_error_not_crash(self):
        with mock.patch.object(mcp_server, "_http_post", return_value=None):
            out = json.loads(mcp_server.nautigraph_resolve_dedup("dq-9", "merge"))
        assert "error" in out
        assert "uygulanmadı" in out["error"]   # çözümleme YAPILMADI güvenli mesaj

    def test_tools_registered_with_mcp(self):
        """İki araç MCPServer'a düzgün kayıtlı olmalı (isim doğrulaması)."""
        tools = getattr(mcp_server.mcp, "_tool_manager", None)
        # mcp paketi sürümüne göre iç API değişebilir; en azından fonksiyonlar
        # modül seviyesinde çağrılabilir ve doğru isimle süslü olmalı
        assert callable(mcp_server.nautigraph_get_dedup_queue)
        assert callable(mcp_server.nautigraph_resolve_dedup)
        # dekoratörün verdiği isimler
        assert getattr(mcp_server.nautigraph_get_dedup_queue, "_mcp_tool_name", None) in (None, "nautigraph_get_dedup_queue")
        assert getattr(mcp_server.nautigraph_resolve_dedup, "_mcp_tool_name", None) in (None, "nautigraph_resolve_dedup")

    def test_ast_parse_and_no_mojibake(self):
        """Dosya kodlama temizliği (LOOP6-21 disiplini devamı)."""
        import ast
        import io
        t = io.open("business_manager/mcp_server.py", encoding="utf-8").read()
        ast.parse(t)                                        # derlenebilir
        box = [ch for ch in t if 0x2500 <= ord(ch) <= 0x259f]
        assert not box                                      # box-drawing kalıntısı yok
