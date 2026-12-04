"""Unit tests for WhatsApp preprocessing (ADM-AI-03 / D-09..D-12).

Pure unit tests (no DB, no network). Validates the conservative
original+normalized contract used before LLM extraction.
"""

from app.services.extraction.preprocessing import preprocess_whatsapp_text


def test_preprocess_preserves_original_and_normalizes_copy():
    raw = (
        "12/03/2024 19:22 - Maria: Mensagem encaminhada\n"
        "[12:34, 01/02/2026] Joao: Vaga: Auxiliar de Producao\n"
        "Salario: R$ 2.000\n"
        "Contato: (11) 91234-5678\n"
        "Email: RH@Empresa.COM\n"
        "Site: https://EXAMPLE.com/vaga/?id=1 \n"
    )
    result = preprocess_whatsapp_text(raw)
    assert result.original_text == raw
    assert "Mensagem encaminhada" not in result.normalized_text
    assert "12/03/2024 19:22 - Maria:" not in result.normalized_text
    assert "Vaga: Auxiliar de Producao" in result.normalized_text
    assert "+5511912345678" in result.normalized_text
    assert "rh@empresa.com" in result.normalized_text
    assert "https://example.com/vaga/?id=1" in result.normalized_text
    assert "(11) 91234-5678" in result.original_text
    assert "RH@Empresa.COM" in result.original_text


def test_preprocess_dedupes_obvious_repeated_blocks_only():
    raw = "Vaga A\nContato: 11999990000\n\nVaga A\nContato: 11999990000\n\nVaga B\nContato: 11888880000\n"
    result = preprocess_whatsapp_text(raw)
    assert result.normalized_text.count("Vaga A") == 1
    assert result.normalized_text.count("Vaga B") == 1
    assert result.deduped_blocks >= 1


def test_preprocess_keeps_emojis_and_meaningful_text():
    raw = "Vaga: Atendente 😀\nBeneficios: VR + VT\nLocal: Americana\n"
    result = preprocess_whatsapp_text(raw)
    assert "😀" in result.normalized_text
    assert "Beneficios: VR + VT" in result.normalized_text


def test_preprocess_normalizes_basic_whatsapp_markdown_markers_in_copy_only():
    raw = "*Vaga:* _Auxiliar de Produção_ ~urgente~\nContato: (11) 91234-5678\nSite: https://EXAMPLE.com/vaga/?a=1_b\n"
    result = preprocess_whatsapp_text(raw)
    assert result.original_text == raw
    assert "*Vaga:*" not in result.normalized_text
    assert "_Auxiliar de Produção_" not in result.normalized_text
    assert "~urgente~" not in result.normalized_text
    assert "Vaga:" in result.normalized_text
    assert "Auxiliar de Produção" in result.normalized_text
    assert "urgente" in result.normalized_text
    assert "+5511912345678" in result.normalized_text
    assert "https://example.com/vaga/?a=1_b" in result.normalized_text
