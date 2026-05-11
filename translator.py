import hashlib
import random
import requests


class BaiduTranslator:
    def __init__(self, app_id: str, secret_key: str):
        self.app_id = app_id
        self.secret_key = secret_key
        self.api_url = "https://fanyi-api.baidu.com/api/trans/vip/translate"

    def translate(self, text: str, source_lang: str) -> str:
        salt = str(random.randint(32768, 65536))
        sign_str = f"{self.app_id}{text}{salt}{self.secret_key}"
        sign = hashlib.md5(sign_str.encode()).hexdigest()

        lang_map = {
            "en": "en", "ja": "jp", "ko": "kor",
            "fr": "fra", "de": "de", "es": "spa",
            "ru": "ru", "pt": "pt", "it": "it",
        }
        from_lang = lang_map.get(source_lang, source_lang)

        params = {
            "q": text,
            "from": from_lang,
            "to": "zh",
            "appid": self.app_id,
            "salt": salt,
            "sign": sign,
        }

        resp = requests.post(self.api_url, data=params)
        result = resp.json()

        if "error_code" in result:
            raise RuntimeError(f"翻译失败: {result.get('error_msg', result['error_code'])}")

        return "\n".join(r["dst"] for r in result["trans_result"])


def translate_text(
    text: str,
    source_lang: str,
    app_id: str = "",
    secret_key: str = "",
) -> str:
    """翻译文本到中文。中文源文本直接返回，其他语言调用翻译 API。"""
    if source_lang == "zh":
        return text

    if not app_id or not secret_key:
        raise ValueError("缺少翻译 API 配置（app_id 或 secret_key）")

    translator = BaiduTranslator(app_id, secret_key)
    return translator.translate(text, source_lang)
