import pytest
from unittest.mock import patch, MagicMock
from translator import translate_text, BaiduTranslator


def test_baidu_translator_translate():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "trans_result": [{"dst": "你好世界"}]
    }
    mock_response.status_code = 200

    with patch("translator.requests.post", return_value=mock_response):
        translator = BaiduTranslator("test_app_id", "test_secret_key")
        result = translator.translate("Hello World", "en")

    assert result == "你好世界"


def test_translate_text_with_chinese_source():
    result = translate_text("你好世界", "zh")
    assert result == "你好世界"


def test_translate_text_with_english_source():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "trans_result": [{"dst": "你好"}]
    }
    mock_response.status_code = 200

    with patch("translator.requests.post", return_value=mock_response):
        result = translate_text("Hello", "en", app_id="id", secret_key="key")

    assert result == "你好"


def test_translate_text_no_credentials():
    with pytest.raises(ValueError, match="缺少翻译 API"):
        translate_text("Hello", "en")


def test_baidu_translator_api_error():
    mock_response = MagicMock()
    mock_response.json.return_value = {"error_code": "54001", "error_msg": "Invalid Sign"}
    mock_response.status_code = 200

    with patch("translator.requests.post", return_value=mock_response):
        translator = BaiduTranslator("bad_id", "bad_key")
        with pytest.raises(RuntimeError, match="翻译失败"):
            translator.translate("Hello", "en")
