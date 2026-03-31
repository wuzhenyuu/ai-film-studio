"""
视频生成服务 - 外部API / ComfyUI / 火山引擎 / Google
"""
import os, uuid, base64, traceback, time
from flask import request, jsonify
import requests as req

from logger import log_error, log_task_complete, log_task_error, log_operation


UPLOAD_DIR = None  # 由 app.py 注入


def _save_video(vid_bytes: bytes, ext='.mp4') -> str:
    fname = f"{uuid.uuid4().hex}{ext}"
    fpath = os.path.join(UPLOAD_DIR, fname)
    with open(fpath, 'wb') as f:
        f.write(vid_bytes)
    return f'/api/file/{fname}'


# ── 通用外部视频生成 API ──────────────────────────────────
def video_gen(project_state, persist_fn):
    """
    调用外部视频生成 API（图生视频 或 纯文本生视频）
    """
    data = request.json
    node_id = data.get('node_id')

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        project_state['nodes'][node_id]['progress'] = 50  # 提交即 50%
        persist_fn()

    try:
        headers = {
            'Authorization': f"Bearer {data.get('api_key', '')}",
            'Content-Type': 'application/json'
        }
        payload = {
            'model':  data.get('model', ''),
            'prompt': data.get('prompt', ''),
        }
        if data.get('mode') == 'img2vid' and data.get('image_url'):
            payload['image_url'] = data['image_url']

        resp = req.post(
            data['api_url'].rstrip('/') + '/video/generation/tasks',
            headers=headers, json=payload, timeout=300
        )
        resp.raise_for_status()
        resp_json = resp.json()

        video_url = None
        if 'data' in resp_json and resp_json['data']:
            video_url = resp_json['data'][0].get('url')
        elif 'url' in resp_json:
            video_url = resp_json['url']

        videos = []
        if video_url:
            vid_bytes = req.get(video_url, timeout=120).content
            videos.append(_save_video(vid_bytes))

        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id]['output_videos'] = videos
            project_state['nodes'][node_id]['status'] = 'done'
            project_state['nodes'][node_id]['progress'] = 100
            persist_fn()

        return jsonify({'ok': True, 'videos': videos})

    except Exception as e:
        err = traceback.format_exc()
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id]['status'] = 'error'
            project_state['nodes'][node_id]['error_log'] = err
            project_state['nodes'][node_id]['progress'] = 0
            persist_fn()
        return jsonify({'ok': False, 'error': str(e), 'log': err}), 500


# ── ComfyUI img2vid ────────────────────────────────────────
def comfyui_img2vid(project_state, persist_fn):
    """调用 ComfyUI 图生视频"""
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

        for i in range(600):
            time.sleep(1)
            # 视频生成轮询进度：10% → 90%
            cur_progress = 10 + int((i / 600) * 80)
            if node_id and node_id in project_state['nodes']:
                project_state['nodes'][node_id]['progress'] = cur_progress
                persist_fn()
            hist = req.get(f'{comfyui_url}/history/{pid}', timeout=10).json()
            if pid in hist:
                outputs = hist[pid].get('outputs', {})
                videos = []
                for node_out in outputs.values():
                    for vid in (node_out.get('gifs', []) + node_out.get('videos', []) +
                                node_out.get('images', [])):
                        vid_resp = req.get(
                            f"{comfyui_url}/view?filename={vid['filename']}&subfolder={vid.get('subfolder','')}&type={vid.get('type','output')}",
                            timeout=60
                        )
                        ext = os.path.splitext(vid['filename'])[1] or '.mp4'
                        videos.append(_save_video(vid_resp.content, ext))

                if node_id and node_id in project_state['nodes']:
                    project_state['nodes'][node_id]['output_videos'] = videos
                    project_state['nodes'][node_id]['status'] = 'done'
                    project_state['nodes'][node_id]['progress'] = 100
                    persist_fn()

                duration = (time.time() - start_time) * 1000
                log_task_complete('ComfyUI-img2vid', node_id, duration)
                return jsonify({'ok': True, 'videos': videos})

        raise TimeoutError('ComfyUI 视频生成超时')

    except Exception as e:
        err = traceback.format_exc()
        log_error('ComfyUI-img2vid', e, f"node_id={node_id}")
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id]['status'] = 'error'
            project_state['nodes'][node_id]['error_log'] = err
            project_state['nodes'][node_id]['progress'] = 0
            persist_fn()
        log_task_error('ComfyUI-img2vid', node_id, str(e))
        return jsonify({'ok': False, 'error': str(e), 'log': err}), 500


# ── 火山引擎视频生成 ───────────────────────────────────────
def video_gen_volcano(project_state, persist_fn):
    """火山引擎视频生成 API"""
    data = request.json
    node_id = data.get('node_id')
    start_time = time.time()

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        project_state['nodes'][node_id]['progress'] = 10  # 提交即 10%
        persist_fn(node_id)

    try:
        content = data['content']
        for item in content:
            if item.get('type') == 'image_url':
                img_url = item.get('image_url', {}).get('url', '')
                if img_url.startswith('/api/file/'):
                    filename = img_url.replace('/api/file/', '')
                    filepath = os.path.join(UPLOAD_DIR, filename)
                    if os.path.exists(filepath):
                        with open(filepath, 'rb') as f:
                            img_data = f.read()
                        ext = os.path.splitext(filename)[1].lower()
                        mime_map = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp', '.gif': 'gif'}
                        mime = mime_map.get(ext, 'png')
                        b64 = base64.b64encode(img_data).decode()
                        item['image_url']['url'] = f'data:image/{mime};base64,{b64}'
                        log_operation('视频参考图转Base64', filename, f'{len(img_data)//1024}KB')

        headers = {'Authorization': f"Bearer {data['api_key']}", 'Content-Type': 'application/json'}
        payload = {'model': data['model'], 'content': content}

        resp = req.post('https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks',
                        headers=headers, json=payload, timeout=60)
        if not resp.ok:
            raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")

        task_id = resp.json().get('id')
        log_operation('视频任务提交', task_id, f"model={data['model']}")

        for i in range(600):
            time.sleep(2)
            # 视频生成轮询进度：10% → 90%
            cur_progress = 10 + int((i / 600) * 80)
            if node_id and node_id in project_state['nodes']:
                project_state['nodes'][node_id]['progress'] = cur_progress
                persist_fn(node_id)
            try:
                r = req.get(f'https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/{task_id}',
                            headers=headers, timeout=30)
                r.raise_for_status()
            except Exception as poll_err:
                log_operation('视频轮询重试', task_id, str(poll_err)[:100])
                continue

            rj = r.json()
            status = rj.get('status')
            if status == 'succeeded':
                video_url = rj.get('content', {}).get('video_url') or \
                            (rj.get('content', {}).get('videos') or [{}])[0].get('url', '')
                videos = []
                if video_url:
                    vid_bytes = req.get(video_url, timeout=120).content
                    videos.append(_save_video(vid_bytes))

                if node_id and node_id in project_state['nodes']:
                    project_state['nodes'][node_id].update({'output_videos': videos, 'status': 'done', 'progress': 100})
                    persist_fn(node_id)

                duration = (time.time() - start_time) * 1000
                log_task_complete('Volcano-Video', node_id, duration)
                return jsonify({'ok': True, 'videos': videos})

            elif status in ('failed', 'cancelled'):
                raise RuntimeError(f"任务失败: {rj}")

        raise TimeoutError('火山引擎视频生成超时')

    except Exception as e:
        err = traceback.format_exc()
        log_error('Volcano-Video', e, f"node_id={node_id}")
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id].update({'status': 'error', 'error_log': err, 'progress': 0})
            persist_fn(node_id)
        log_task_error('Volcano-Video', node_id, str(e))
        return jsonify({'ok': False, 'error': str(e)}), 500


# ── Google 视频生成 ────────────────────────────────────────
def video_gen_google(project_state, persist_fn):
    """Google 视频生成 API"""
    data = request.json
    node_id = data.get('node_id')

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        project_state['nodes'][node_id]['progress'] = 10  # 提交即 10%
        persist_fn()

    try:
        api_key  = data['api_key']
        model    = data.get('model', 'veo-3.1-generate-preview')
        prompt   = data.get('prompt', '')
        vid_mode = data.get('vid_mode', 'text')
        params   = {k: v for k, v in data.get('parameters', {}).items() if v not in (None, '')}

        def url_to_b64(url):
            return base64.b64encode(req.get(url, timeout=30).content).decode()

        instance = {'prompt': prompt}
        if vid_mode in ('first_frame', 'first_last') and data.get('first_frame_url'):
            instance['image'] = {'mimeType': 'image/jpeg', 'bytesBase64Encoded': url_to_b64(data['first_frame_url'])}
        if vid_mode == 'first_last' and data.get('last_frame_url'):
            instance['lastFrame'] = {'mimeType': 'image/jpeg', 'bytesBase64Encoded': url_to_b64(data['last_frame_url'])}
        if vid_mode == 'ref_image' and data.get('ref_image_url'):
            instance['referenceImages'] = [{'referenceType': 'asset', 'image': {
                'mimeType': 'image/jpeg', 'bytesBase64Encoded': url_to_b64(data['ref_image_url'])
            }}]

        resp = req.post(
            f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateVideo?key={api_key}',
            json={'instances': [instance], 'parameters': params}, timeout=60)
        if not resp.ok:
            raise RuntimeError(f'HTTP {resp.status_code}: {resp.text}')

        op_name = resp.json().get('name', '')
        for i in range(120):
            time.sleep(10)
            # 视频生成轮询进度：10% → 90%
            cur_progress = 10 + int((i / 120) * 80)
            if node_id and node_id in project_state['nodes']:
                project_state['nodes'][node_id]['progress'] = cur_progress
                persist_fn()
            r = req.get(f'https://generativelanguage.googleapis.com/v1beta/{op_name}?key={api_key}', timeout=30)
            if not r.ok:
                continue
            rj = r.json()
            if rj.get('done'):
                if 'error' in rj:
                    raise RuntimeError(str(rj['error']))
                videos = []
                for vid in rj.get('response', {}).get('generatedSamples', []):
                    vid_uri = vid.get('video', {}).get('uri', '')
                    if vid_uri:
                        vid_bytes = req.get(f'{vid_uri}:download?alt=media&key={api_key}', timeout=120).content
                        videos.append(_save_video(vid_bytes))

                if node_id and node_id in project_state['nodes']:
                    project_state['nodes'][node_id].update({'output_videos': videos, 'status': 'done', 'progress': 100})
                    persist_fn()

                return jsonify({'ok': True, 'videos': videos})

        raise TimeoutError('Google 视频生成超时')

    except Exception as e:
        err = traceback.format_exc()
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id].update({'status': 'error', 'error_log': err, 'progress': 0})
            persist_fn()
        return jsonify({'ok': False, 'error': str(e)}), 500
