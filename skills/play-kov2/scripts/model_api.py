"""Small stateless JSON client. No SDK, .env, tools, redirect, retries or prompt logs."""
import getpass
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings


# Fixed provider credentials may only be sent to their own endpoints.
PROVIDERS = {
    "deepseek": ("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY"),
    "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY"),
    "claude": ("https://api.anthropic.com/v1/messages", "ANTHROPIC_API_KEY"),
    "compatible": ("", "KOV2_API_KEY"),
    "local": ("", ""),
}
MAX_RESPONSE = 512 * 1024


class ModelError(ValueError):
    """A diagnostic safe for the console. Never include response bodies or headers."""


def add_provider(parser):
    parser.add_argument("--provider", choices=PROVIDERS, default="deepseek")
    parser.add_argument("--model", help="服务商的 API 模型编号。DeepSeek 默认 deepseek-flash")
    parser.add_argument("--endpoint", help="仅 compatible 或 local 使用，填完整的 Chat Completions 接口")
    parser.add_argument("--send", action="store_true", help="允许向所选模型发送请求，可能计费")
    parser.add_argument("--timeout", type=int, default=60, metavar="SECONDS")
    parser.add_argument("--max-tokens", type=int, default=1024, help="单次生成上限，含模型可能使用的思考预算")


def settings(args):
    target, variable = PROVIDERS[args.provider]
    model = args.model if args.model is not None else ("deepseek-flash" if args.provider == "deepseek" else "")
    if not model or len(model) > 180 or not all(33 <= ord(c) < 127 for c in model):
        raise ModelError("请用 --model 填写你有权限调用的 API 模型编号")
    if not 1 <= args.timeout <= 300 or not 64 <= args.max_tokens <= 8192:
        raise ModelError("--timeout 须为 1 到 300 秒，--max-tokens 须为 64 到 8192")
    if target:
        if args.endpoint is not None:
            raise ModelError("官方服务商不可改 --endpoint。第三方网关请选 compatible 并单独设置 KOV2_API_KEY")
    else:
        target = args.endpoint or ""
        if not target.isascii() or any(ord(c) <= 32 or ord(c) == 127 or c == "\\" for c in target):
            raise ModelError("接口地址包含非法字符")
        try:
            u = urllib.parse.urlsplit(target)
            port = u.port
        except ValueError:
            raise ModelError("接口地址无效") from None
        if (not u.hostname or u.username is not None or u.password is not None or port == 0
                or "?" in target or "#" in target or not u.path.endswith("/chat/completions")):
            raise ModelError("请填完整地址，结尾为 /chat/completions，不要在地址中放密钥或查询参数")
        if args.provider == "local":
            if u.scheme != "http" or u.hostname not in ("127.0.0.1", "::1"):
                raise ModelError("local 只接受本机 HTTP 回环地址 127.0.0.1 或 [::1]，不附加密钥")
        elif u.scheme != "https":
            raise ModelError("第三方接口必须使用 HTTPS")
    return target, variable, model


def _secret(variable):
    if not variable:
        return ""
    key = os.environ.get(variable, "").strip()
    if not key:
        if not sys.stdin.isatty():
            raise ModelError("请先设置环境变量 " + variable + "，或在交互终端运行")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                key = getpass.getpass(variable + "（仅本次使用，不回显） ").strip()
            except (EOFError, OSError, getpass.GetPassWarning):
                raise ModelError("无法隐藏输入。请改用环境变量 " + variable) from None
    if not key or not all(33 <= ord(c) < 127 for c in key):
        raise ModelError("请检查 " + variable + " 是否有效")
    return key


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ModelError("模型回复含重复字段，已停止")
    return obj


def parse_object(raw):
    try:
        result = json.loads(raw, object_pairs_hook=_object)
    except (ValueError, UnicodeError, TypeError, RecursionError):
        raise ModelError("需要完整 JSON 对象，已停止。检查模型的 JSON 支持和输出上限") from None
    if type(result) is not dict:
        raise ModelError("模型结果必须为 JSON 对象")
    return result


def _decode(provider, raw):
    reply = parse_object(raw)
    try:
        if provider == "claude":
            if reply.get("stop_reason") != "end_turn":
                raise ModelError("模型未正常结束，请检查输出上限")
            parts = reply["content"]
            if len(parts) != 1 or parts[0]["type"] != "text":
                raise ModelError("只接受一段 JSON 文本")
            text = parts[0]["text"]
        else:
            choice, = reply["choices"]
            if choice.get("finish_reason") != "stop":
                raise ModelError("模型未正常结束，请检查输出上限或内容限制")
            message = choice["message"]
            if message.get("tool_calls") or message.get("function_call"):
                raise ModelError("不接受远程工具调用")
            text = message["content"]
        if not isinstance(text, str):
            raise ModelError("找不到文本结果")
    except (KeyError, IndexError, AttributeError, TypeError, ValueError) as exc:
        if isinstance(exc, ModelError):
            raise
        raise ModelError("模型返回的格式与所选接口不匹配") from None
    usage = reply.get("usage")
    if not isinstance(usage, dict):
        usage = {}
    counts = {}
    for field, names in (("input", ("prompt_tokens", "input_tokens")),
                         ("output", ("completion_tokens", "output_tokens")),
                         ("cache_hit", ("prompt_cache_hit_tokens",))):
        for name in names:
            v = usage.get(name)
            if type(v) is int and v >= 0:
                counts[field] = v
                break
    return parse_object(text), counts


def chat(args):
    """Create a client only after an explicit --send. A call sends exactly one POST."""
    if not args.send:
        raise ModelError("未指定 --send")
    target, variable, model = settings(args)
    provider = args.provider
    key = _secret(variable)
    handlers = [_NoRedirect()]
    if provider == "local":
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)

    def answer(prompt):
        data = {"model": model, "messages": [{"role": "user", "content": prompt}]}
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if provider == "claude":
            headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
        elif key:
            headers["Authorization"] = "Bearer " + key
        if provider == "openai":
            data.update(max_completion_tokens=args.max_tokens, store=False)
        else:
            data["max_tokens"] = args.max_tokens
        if provider == "deepseek":
            data.update(thinking={"type": "disabled"}, response_format={"type": "json_object"})
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(target, body, headers=headers, method="POST")
        start = time.monotonic()
        try:
            with opener.open(req, timeout=args.timeout) as response:
                raw = response.read(MAX_RESPONSE + 1)
        except urllib.error.HTTPError as exc:
            exc.close()
            hint = {401: "核对本机密钥", 402: "核对余额", 403: "核对权限",
                    404: "核对接口与模型名", 429: "检查额度或请求频率"}.get(exc.code, "检查接口配置")
            raise ModelError(f"HTTP {exc.code}，{hint}。未跳转或重试") from None
        except (OSError, ValueError, http.client.HTTPException):
            raise ModelError("连接失败或读取超时，未重试。请核对网络和服务状态") from None
        if len(raw) > MAX_RESPONSE:
            raise ModelError("模型响应过大")
        obj, usage = _decode(provider, raw)
        usage["elapsed_ms"] = round(1000 * (time.monotonic() - start))
        return obj, usage
    return answer
