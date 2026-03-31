"""
图片生成服务 - OpenAI DALL-E / ComfyUI / 火山引擎 / Google(OpenRouter)
"""
import os, uuid, base64, traceback, time, io
from flask import request, jsonify
import requests as req
from openai import OpenAI
from PIL import Image

from logger import log_error, log_task_complete, log_task_error, log_operation


UPLOAD_DIR = None  # 由 app.py 注入


def _save_image(img_bytes: bytes, ext='.png') -> str:
    """保存图片并返回 URL 路径"""
    fname = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(UPLOAD_DIR, fname), 'wb') as f:
        f.write(img_bytes)
    return f'/api/file/{fname}'


def _compress_and_encode(filepath: str) -> tuple[str, str]:
    """压缩大图并返回 (data_uri, mime)"""
    with open(filepath, 'rb') as f:
        img_data = f.read()
    ext = os.path.splitext(filepath)[1].lower()
    mime_map = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp', '.gif': 'gif'}
    mime = mime_map.get(ext, 'png')
    if len(img_data) > 8 * 1024 * 1024:
        img = Image.open(io.BytesIO(img_data))
        max_size = 2048
        if max(img.size) > max_size:
            ratio = max_size / max(img.size)
            img = img.resize((int(img.size[0] * ratio), int(img.size[1] * ratio)), Image.LANCZOS)
        output = io.BytesIO()
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
        img.save(output, format='JPEG', quality=85)
        img_data = output.getvalue()
        mime = 'jpeg'
        log_operation('图片压缩', os.path.basename(filepath), f'{len(img_data)//1024}KB')
    b64 = base64.b64encode(img_data).decode()
    return f'data:image/{mime};base64,{b64}', mime


def _resolve_image_url(img_url: str) -> str:
    """将本地 /api/file/xxx URL 转换为 data URI 或直接返回原 URL"""
    if img_url.startswith('/api/file/'):
        filename = img_url.replace('/api/file/', '')
        filepath = os.path.join(UPLOAD_DIR, filename)
        if os.path.exists(filepath):
            return _compress_and_encode(filepath)[0]
        return img_url
    if img_url.startswith('data:') or img_url.startswith('http'):
        return img_url
    return img_url


def _append_images(node, images: list):
    """最多保留3张图片"""
    existing = node.get('output_images', [])
    node['output_images'] = (existing + images)[-3:]


# ── OpenAI DALL-E 风格图片生成 ─────────────────────────────
def image_gen(project_state, persist_fn):
    """调用图片生成模型（OpenAI DALL-E 或兼容接口）"""
    data = request.json
    node_id = data.get('node_id')

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        project_state['nodes'][node_id]['progress'] = 50  # 提交即 50%
        persist_fn()

    try:
        headers = {'Authorization': f"Bearer {data['api_key']}", 'Content-Type': 'application/json'}
        payload = {
            'model': data.get('model', 'dall-e-3'),
            'prompt': data.get('prompt', ''),
            'n': data.get('n', 1),
            'size': data.get('size', '1024x1024'),
            'response_format': 'b64_json',
        }
        resp = req.post(data['api_url'].rstrip('/') + '/images/generations',
                        headers=headers, json=payload, timeout=90)
        if not resp.ok:
            raise RuntimeError(f'HTTP {resp.status_code}: {resp.text}')
        rj = resp.json()
        if 'error' in rj:
            raise RuntimeError(str(rj['error']))

        images = []
        for item in rj.get('data', []):
            img_bytes = base64.b64decode(item['b64_json']) if item.get('b64_json') else req.get(item['url'], timeout=60).content
            images.append(_save_image(img_bytes))

        if node_id and node_id in project_state['nodes']:
            n = project_state['nodes'][node_id]
            _append_images(n, images)
            n['status'] = 'done'
            n['progress'] = 100
            persist_fn()

        return jsonify({'ok': True, 'images': images})

    except Exception as e:
        err = traceback.format_exc()
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id]['status'] = 'error'
            project_state['nodes'][node_id]['error_log'] = err
            project_state['nodes'][node_id]['progress'] = 0
            persist_fn()
        return jsonify({'ok': False, 'error': str(e), 'log': err}), 500


# ── 火山引擎图片生成 ───────────────────────────────────────
def image_gen_volcano(project_state, persist_fn):
    """火山引擎图片生成 API"""
    data = request.json
    node_id = data.get('node_id')
    start_time = time.time()

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        project_state['nodes'][node_id]['progress'] = 50  # 提交即 50%
        persist_fn(node_id)

    try:
        client = OpenAI(base_url='https://ark.cn-beijing.volces.com/api/v3', api_key=data['api_key'])
        body = data['body']
        extra = {k: v for k, v in body.items() if k not in ('model', 'prompt', 'size', 'n', 'response_format')}

        # 合并角色图片和环境图片
        all_ref_images = data.get('character_images', []) + data.get('env_images', [])
        if all_ref_images:
            base64_images = [_resolve_image_url(u) for u in all_ref_images if _resolve_image_url(u)]
            if base64_images:
                extra['image'] = base64_images if len(base64_images) > 1 else base64_images[0]

        resp = client.images.generate(
            model=body['model'], prompt=body['prompt'],
            size=body.get('size'), n=body.get('n', 1),
            response_format=body.get('response_format', 'url'),
            extra_body=extra or None,
        )

        images = []
        for item in resp.data:
            if item.b64_json:
                img_bytes = base64.b64decode(item.b64_json)
            else:
                img_bytes = req.get(item.url, timeout=60).content
            images.append(_save_image(img_bytes))

        if node_id and node_id in project_state['nodes']:
            n = project_state['nodes'][node_id]
            _append_images(n, images)
            n['status'] = 'done'
            n['progress'] = 100
            persist_fn(node_id)

        duration = (time.time() - start_time) * 1000
        log_task_complete('Volcano-Image', node_id, duration)
        return jsonify({'ok': True, 'images': images})

    except Exception as e:
        err = traceback.format_exc()
        log_error('Volcano-Image', e, f"node_id={node_id}")
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id].update({'status': 'error', 'error_log': err, 'progress': 0})
            persist_fn(node_id)
        log_task_error('Volcano-Image', node_id, str(e))
        return jsonify({'ok': False, 'error': str(e)}), 500


# ── Google 图片生成 (OpenRouter) ───────────────────────────
def image_gen_google(project_state, persist_fn):
    """Google 图片生成 API (通过 OpenRouter)"""
    data = request.json
    node_id = data.get('node_id')

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        project_state['nodes'][node_id]['progress'] = 50  # 提交即 50%
        persist_fn()

    try:
        api_key = data['api_key']
        model   = data.get('model', 'google/gemini-2.0-flash-exp:free')
        prompt  = data.get('prompt', '')
        ref_img_url = data.get('ref_image_url')

        client = OpenAI(base_url='https://openrouter.ai/api/v1', api_key=api_key)

        content = prompt
        if ref_img_url:
            img_bytes = req.get(ref_img_url, timeout=30).content
            b64_ref = base64.b64encode(img_bytes).decode()
            content = [
                {'type': 'text', 'text': prompt},
                {'type': 'image_url', 'image_url': {'url': f'data:image/jpeg;base64,{b64_ref}'}}
            ]

        resp = client.chat.completions.create(
            model=model,
            messages=[{'role': 'user', 'content': content}],
            extra_body={'modalities': ['image', 'text']}
        )

        images = []
        msg = resp.choices[0].message
        raw_images = getattr(msg, 'images', None) or []
        for img in raw_images:
            url_str = img.get('image_url', {}).get('url', '') if isinstance(img, dict) else ''
            if url_str.startswith('data:'):
                b64 = url_str.split(',', 1)[1]
                img_bytes = base64.b64decode(b64)
            elif url_str:
                img_bytes = req.get(url_str, timeout=60).content
            else:
                continue
            images.append(_save_image(img_bytes))

        if node_id and node_id in project_state['nodes']:
            n = project_state['nodes'][node_id]
            _append_images(n, images)
            n['status'] = 'done'
            n['progress'] = 100
            persist_fn()

        return jsonify({'ok': True, 'images': images})

    except Exception as e:
        err = traceback.format_exc()
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id].update({'status': 'error', 'error_log': err, 'progress': 0})
            persist_fn()
        return jsonify({'ok': False, 'error': str(e)}), 500


# ── ComfyUI txt2img ────────────────────────────────────────
def comfyui_txt2img(project_state, persist_fn):
    """调用 ComfyUI 文生图"""
    data = request.json
    node_id = data.get('node_id')
    comfyui_url = data.get('comfyui_url', 'http://127.0.0.1:8188')
    start_time = time.time()

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        project_state['nodes'][node_id]['progress'] = 10  # 提交即 10%
        persist_fn()

    try:
        prompt_id = str(uuid.uuid4())
        resp = req.post(f'{comfyui_url}/prompt', json={
            'prompt': data['workflow'],
            'client_id': prompt_id
        }, timeout=30)
        resp.raise_for_status()
        pid = resp.json().get('prompt_id')

        for i in range(300):
            time.sleep(1)
            # 图片生成轮询进度：10% → 90%
            cur_progress = 10 + int((i / 300) * 80)
            if node_id and node_id in project_state['nodes']:
                project_state['nodes'][node_id]['progress'] = cur_progress
                persist_fn()
            hist = req.get(f'{comfyui_url}/history/{pid}', timeout=10).json()
            if pid in hist:
                outputs = hist[pid].get('outputs', {})
                images = []
                for node_out in outputs.values():
                    for img in node_out.get('images', []):
                        img_resp = req.get(
                            f"{comfyui_url}/view?filename={img['filename']}&subfolder={img.get('subfolder','')}&type={img.get('type','output')}",
                            timeout=30
                        )
                        fname = f"{uuid.uuid4().hex}.png"
                        fpath = os.path.join(UPLOAD_DIR, fname)
                        with open(fpath, 'wb') as f:
                            f.write(img_resp.content)
                        images.append(f'/api/file/{fname}')

                if node_id and node_id in project_state['nodes']:
                    n = project_state['nodes'][node_id]
                    n['output_images'] = (n.get('output_images', []) + images)[-3:]
                    n['status'] = 'done'
                    n['progress'] = 100
                    persist_fn()

                duration = (time.time() - start_time) * 1000
                log_task_complete('ComfyUI-txt2img', node_id, duration)
                return jsonify({'ok': True, 'images': images})

        raise TimeoutError('ComfyUI 生成超时')

    except Exception as e:
        err = traceback.format_exc()
        log_error('ComfyUI-txt2img', e, f"node_id={node_id}")
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id]['status'] = 'error'
            project_state['nodes'][node_id]['progress'] = 0
            project_state['nodes'][node_id]['error_log'] = err
            persist_fn()
        log_task_error('ComfyUI-txt2img', node_id, str(e))
        return jsonify({'ok': False, 'error': str(e), 'log': err}), 500
