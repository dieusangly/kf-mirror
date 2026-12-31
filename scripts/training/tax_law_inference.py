"""Run the pinned Qwen chat format with a local llama.cpp model and adapter."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

from scripts.training.export_tax_law_dataset import CHAT_END, load_qwen


CONTEXT = 16_384
MAX_NEW = 768
SEED = 3407
CHAT_STOP = "<|im_end|>"


def tokenize_prompts(prompts, qwen_files, max_new_tokens=MAX_NEW):
    if max_new_tokens < 1:
        raise ValueError("The answer cap must be positive")
    template, tokenizer = load_qwen(qwen_files)
    if tokenizer.token_to_id(CHAT_STOP) != CHAT_END:
        raise ValueError("Unexpected Qwen chat stop token")
    result = {}
    for case, content in prompts.items():
        rendered = template.render(
            messages=[{"role": "user", "content": content}],
            add_generation_prompt=True,
            enable_thinking=False,
        )
        ids = tokenizer.encode(rendered, add_special_tokens=False).ids
        if ids.count(CHAT_END) != 1:
            raise ValueError(f"{case}: invalid chat prefix")
        if len(ids) + max_new_tokens >= CONTEXT:
            raise ValueError(f"{case}: {len(ids)} prompt tokens leave at most "
                             f"{CONTEXT - len(ids) - 1} answer tokens")
        result[case] = ids
    return result


@contextmanager
def local_server(binary, model, lora, threads, log_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    opener = build_opener(ProxyHandler({}))
    api_key = secrets.token_urlsafe(32)

    def request(endpoint, body=None, timeout=1_800):
        data = None if body is None else json.dumps(body).encode()
        req = Request(
            f"http://127.0.0.1:{port}/{endpoint}", data=data,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        )
        with opener.open(req, timeout=timeout) as response:
            return json.load(response)

    argv = [
        str(binary), "--model", str(model), "--lora", str(lora),
        "--lora-init-without-apply", "--host", "127.0.0.1", "--port", str(port),
        "--ctx-size", str(CONTEXT), "--parallel", "1",
        "--threads", str(threads), "--threads-batch", str(threads), "--n-gpu-layers", "0",
        "--no-ui", "--no-context-shift", "--cache-ram", "0",
    ]
    env = os.environ | {"LLAMA_API_KEY": api_key}
    with log_path.open("ab") as log, subprocess.Popen(argv, stdout=log, stderr=log, env=env) as process:
        try:
            deadline = time.monotonic() + 180
            while process.poll() is None and time.monotonic() < deadline:
                try:
                    if request("health", timeout=2)["status"] == "ok":
                        break
                except (URLError, TimeoutError):
                    pass
                time.sleep(1)
            else:
                raise RuntimeError(f"Local model failed to start. See {log_path}")
            adapters = request("lora-adapters")
            if len(adapters) != 1 or Path(adapters[0]["path"]).resolve() != lora:
                raise RuntimeError("The server did not load the requested adapter")
            yield request, adapters[0]["id"]
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()


def generate_answer(request, ids, adapter, scale, max_new_tokens=MAX_NEW):
    lora = [{"id": adapter, "scale": scale}]
    reply = request("completion", {
        "prompt": ids, "n_predict": max_new_tokens, "temperature": 0.0, "seed": SEED,
        "stop": [CHAT_STOP], "cache_prompt": False, "return_tokens": True,
        "lora": lora,
    })
    stop = reply["stop_type"]
    if reply["truncated"] or reply["tokens_evaluated"] != len(ids):
        raise RuntimeError("Inference did not use the complete prompt")
    if reply["generation_settings"]["lora"] != lora:
        raise RuntimeError("Inference did not use the requested LoRA scale")
    if stop not in {"eos", "word", "limit"}:
        raise RuntimeError("Unexpected generation stop")
    return {
        "answer": reply["content"], "stop": stop, "tokens": reply["tokens"],
        "timings": reply["timings"],
    }
